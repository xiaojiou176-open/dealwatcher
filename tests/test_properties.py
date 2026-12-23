"""Property tests for price parsing and alert decisions (stdlib random, fixed seeds, exhaustive over cents)."""

from __future__ import annotations

import random
from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import select

from dealwatcher.application import services as services_module
from dealwatcher.application.runtime_notifications import should_notify_group, should_notify_task
from dealwatcher.application.runtime_watch_groups import collect_watch_group_member_results, pick_watch_group_winner
from dealwatcher.core.models import SkipReason
from dealwatcher.jobs.maintenance import MaintenanceJob
from dealwatcher.persistence.models import TaskRun
from dealwatcher.providers.cashback.base import CashbackQuotePayload
from dealwatcher.providers.cashback.cashback_monitor import CashbackMonitorProvider
from dealwatcher.stores.base_adapter import SkipParse
from dealwatcher.stores.ranch99.parser import Ranch99Parser
from dealwatcher.stores.target.parser import TargetParser
from dealwatcher.stores.weee.parser import WeeeParser
from test_product_service import _FakeEmailProvider, _cheap_offer, _service_with_due_tasks


def _exact_drops():
    """(previous, current, percent) in dollars where the drop is exactly that whole percent."""
    for percent in range(1, 91):
        for cents in range(1, 3001):
            if cents * (100 - percent) % 100 == 0:
                yield cents / 100, cents * (100 - percent) // 100 / 100, percent


def test_a_drop_of_exactly_the_threshold_alerts_task_and_group():
    missed = []
    for previous, current, percent in _exact_drops():
        task = SimpleNamespace(threshold_type="price_drop_percent", threshold_value=float(percent))
        group = SimpleNamespace(notifications_enabled=True, **vars(task))
        winner = {"listed_price": current, "effective_price": current}
        if not should_notify_task(task, SimpleNamespace(listed_price=previous), SimpleNamespace(listed_price=current), current):
            missed.append(("task", previous, current, percent))
        if not should_notify_group(group, SimpleNamespace(winner_effective_price=previous), winner):
            missed.append(("group", previous, current, percent))
    assert not missed, (len(missed), missed[:5])


def test_one_cent_short_of_the_threshold_stays_quiet():
    for previous, current, percent in _exact_drops():
        task = SimpleNamespace(threshold_type="price_drop_percent", threshold_value=float(percent))
        assert not should_notify_task(
            task, SimpleNamespace(listed_price=previous), SimpleNamespace(listed_price=round(current + 0.01, 2)), current
        )


def test_prices_with_thousands_separators_are_read_whole():
    """A truncated '$1,299.99' -> 1.0 would satisfy every 'price below' alert."""
    rng = random.Random(1)
    for _ in range(3000):
        cents = rng.randrange(1, 100_000_000)
        value, shown = cents / 100, f"${cents / 100:,.2f}"
        assert TargetParser._extract_dom_price(f"Title {shown} Add to cart") == value
        assert TargetParser._extract_price(f'"formatted_current_price":"{shown}"') == value
        assert WeeeParser._parse_price(shown) == value


@pytest.mark.parametrize("seed", range(3))
def test_ranch99_never_reports_a_non_positive_price(seed):
    """947425c: salePrice 0 means no sale."""
    rng = random.Random(seed)
    values = [None, "", 0, "0", -1, 0.01, "4.99", 12]
    for _ in range(2000):
        price = Ranch99Parser._extract_price({key: rng.choice(values) for key in ("salePrice", "price", "retailPrice")})
        assert price is None or price > 0


@pytest.mark.asyncio
@pytest.mark.parametrize("seed", range(4))
async def test_cashback_quotes_never_change_alert_or_ranking_prices(seed):
    """c02bb53: unverified cashback is shown, never subtracted."""
    rng = random.Random(seed)
    listed = [round(rng.uniform(0.01, 500), 2) for _ in range(rng.randrange(1, 6))]

    class _Session:
        async def get(self, _model, key):
            return SimpleNamespace(id=key, store_key=f"s{key}", product_url=str(key))

    async def _fetch(url, _store, _zip):
        return replace(_cheap_offer(), price=listed[int(url)])

    async def _quote(*_args):
        return {"rate_type": rng.choice(["percent", "flat"]), "rate_value": rng.uniform(0, 10_000)}

    async def _enabled(*_args):
        return True

    results = await collect_watch_group_member_results(
        _Session(),
        group=SimpleNamespace(zip_code="98004"),
        members=[SimpleNamespace(id=i, watch_target_id=i, title_snapshot="t", candidate_key="c") for i in range(len(listed))],
        fetch_offer=_fetch,
        fetch_cashback_quote_for_target=_quote,
        is_store_binding_enabled=_enabled,
        normalize_runtime_error=None,
        logger=None,
    )
    assert [item["effective_price"] for item in results] == listed
    assert pick_watch_group_winner(results)[1]["effective_price"] == min(listed)


@pytest.mark.asyncio
@pytest.mark.parametrize("seed", range(6))
async def test_random_send_and_fetch_failures_keep_alerting(seed, tmp_path, monkeypatch):
    """947425c: no run stays RUNNING, failed sends start no cooldown, exactly one mail gets through."""
    rng = random.Random(seed)
    state = {"mail_down": True, "fetch": "ok"}

    class _Email(_FakeEmailProvider):
        delivered = 0

        async def send(self, payload):
            if state["mail_down"]:
                raise RuntimeError("smtp_down")
            type(self).delivered += 1
            return await super().send(payload)

    service, session_factory, (task_id,) = await _service_with_due_tasks(tmp_path, email_provider=_Email())

    async def _offer(*_args, **_kwargs):
        kind = state["fetch"]
        if kind == "none":
            return None
        if kind == "skip":
            raise SkipParse(rng.choice(list(SkipReason)))
        if kind == "error":
            raise rng.choice([RuntimeError, ValueError, TimeoutError, KeyError])("boom")
        return _cheap_offer()

    monkeypatch.setattr(service, "_fetch_offer", _offer)
    good_sends = 0
    for step in range(9):
        state["mail_down"] = step < 7 and rng.random() < 0.6
        state["fetch"] = rng.choice(["ok", "ok", "none", "skip", "error"]) if step < 7 else "ok"
        good_sends += not state["mail_down"] and state["fetch"] == "ok"
        async with session_factory() as session:
            await service.run_watch_task(session, task_id, triggered_by="manual")
            await session.commit()
    async with session_factory() as session:
        assert not (await session.scalars(select(TaskRun).where(TaskRun.status == "running"))).all()
    assert good_sends and _Email.delivered == 1


@pytest.mark.asyncio
async def test_any_non_positive_price_is_unparsed(tmp_path, monkeypatch):
    """947425c, through the real _fetch_offer."""
    service, _, _ = await _service_with_due_tasks(tmp_path)
    current = {}

    class _Client:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

    class _Adapter:
        def __init__(self, *_args):
            pass

        async def parse_product(self, _url):
            return replace(_cheap_offer(), price=current["price"])

    monkeypatch.setattr(services_module, "PlaywrightClient", _Client)
    monkeypatch.setitem(services_module.STORE_REGISTRY, "weee", _Adapter)
    rng = random.Random(5)
    for price in [0.0, -0.0, float("nan"), float("-inf"), *(-rng.uniform(0, 100) for _ in range(20))]:
        current["price"] = price
        assert await service._fetch_offer("u", "weee", zip_code="98004") is None, price


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", list(SkipReason))
async def test_every_skip_reason_becomes_a_compare_row(reason, tmp_path, monkeypatch):
    """8b41818: one unavailable item never fails the whole preview."""
    service, _, _ = await _service_with_due_tasks(tmp_path)

    async def _skip(*_args, **_kwargs):
        raise SkipParse(reason)

    monkeypatch.setattr(service, "_fetch_offer", _skip)
    url = "https://www.sayweee.com/zh/product/Pears/5869"
    result = await service.compare_product_urls(submitted_urls=[url, url + "1"], zip_code="98004")
    assert [row["error_code"] for row in result["comparisons"]] == [reason.value] * 2


@pytest.mark.asyncio
async def test_no_cashback_network_error_fails_the_watch(monkeypatch):
    """947425c: a third-party outage yields no quote, never an exception."""

    def _subclasses(cls):
        for sub in cls.__subclasses__():
            yield sub
            yield from _subclasses(sub)

    errors = [cls for cls in _subclasses(httpx.HTTPError) if cls is not httpx.HTTPStatusError]
    for error in errors:

        async def _get(*_args, _error=error, **_kwargs):
            raise _error("down")

        monkeypatch.setattr(httpx.AsyncClient, "get", _get)
        payload = CashbackQuotePayload(merchant_key="weee", product_url="u")
        assert await CashbackMonitorProvider().fetch_quote(payload) is None, error
    assert len(errors) > 10


@pytest.mark.parametrize("depth", range(1, 6))
def test_cache_cleanup_never_offers_the_configured_chrome_profile(depth, tmp_path):
    """947425c: the profile is protected wherever it sits under the browser cache."""
    cache = tmp_path / ".external-cache"
    profile = cache.joinpath("browser", *[f"d{i}" for i in range(depth)])
    profile.mkdir(parents=True)
    (cache / "browser" / "disposable").mkdir()
    job = MaintenanceJob(
        repo=None,
        runs_dir=tmp_path / "runs",
        logs_dir=tmp_path / "logs",
        operator_dir=tmp_path / "operator",
        external_cache_dir=cache,
        chrome_user_data_dir=str(profile),
    )
    candidates = [path.resolve() for path in job._external_cache_budget_candidates()]
    assert (cache / "browser" / "disposable").resolve() in candidates
    assert not [c for c in candidates if c == profile.resolve() or c in profile.resolve().parents]
