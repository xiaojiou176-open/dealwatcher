from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from dealwatcher.application.ai_integration import AiNarrativeService, local_bridge_token
from dealwatcher.infra.config import Settings

TOKEN = "ab" * 32


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            import httpx

            request = httpx.Request("POST", "https://switchyard.local")
            response = httpx.Response(self.status_code, request=request, json=self._payload)
            raise httpx.HTTPStatusError("error", request=request, response=response)

    def json(self) -> dict:
        return self._payload


class _FakeAsyncClient:
    def __init__(self, responses: list[_FakeResponse], bucket: dict[str, object], **kwargs) -> None:
        self._responses = responses
        self._bucket = bucket
        bucket["client_kwargs"] = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None

    async def post(self, url: str, json: dict, headers: dict | None = None) -> _FakeResponse:
        self._bucket["url"] = url
        self._bucket["json"] = json
        self._bucket["headers"] = headers
        return self._responses.pop(0)


def _hide_real_token(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("WEBAI_BRIDGE_LOCAL_TOKEN_FILE", raising=False)


def _header_names(captured: dict[str, object]) -> set[str]:
    headers = captured.get("headers") or {}
    return set(headers)


def _make_settings() -> Settings:
    settings = Settings(_env_file=None)
    settings.USE_LLM = True
    settings.AI_PROVIDER = "switchyard_service"
    settings.AI_BASE_URL = "http://127.0.0.1:4317"
    settings.AI_SWITCHYARD_PROVIDER = "gemini"
    settings.AI_SWITCHYARD_LANE = "byok"
    settings.AI_MODEL = "gemini-2.5-flash"
    return settings


@pytest.mark.asyncio
async def test_switchyard_service_provider_byok_success(monkeypatch, tmp_path: Path) -> None:
    _hide_real_token(monkeypatch, tmp_path)
    captured: dict[str, object] = {}
    payload = {
        "text": json.dumps(
            {
                "title": "AI summary",
                "summary": "Structured summary",
                "bullets": ["one"],
                "sections": [{"title": "Evidence", "bullets": ["anchor"]}],
                "uncertainty_notes": [],
            }
        )
    }
    monkeypatch.setattr(
        "dealwatcher.application.ai_integration.httpx.AsyncClient",
        lambda **kwargs: _FakeAsyncClient([_FakeResponse(200, payload)], captured, **kwargs),
    )
    settings = _make_settings()
    service = AiNarrativeService(settings=settings)

    result = await service.build(
        enabled=True,
        label="AI Compare Explainer",
        title="Should these candidates stay together?",
        summary="Compare summary",
        bullets=["Compare summary"],
        evidence_refs=[{"code": "reason", "label": "Reason", "anchor": "anchor"}],
        caution_notes=["risk"],
    )

    assert result["status"] == "ok"
    assert captured["url"] == "http://127.0.0.1:4317/v1/runtime/byok/invoke"
    assert captured["json"]["provider"] == "gemini"
    assert captured["json"]["model"] == "gemini-2.5-flash"
    assert _header_names(captured) == set()


@pytest.mark.asyncio
async def test_switchyard_service_provider_user_action_required_degrades(monkeypatch, tmp_path: Path) -> None:
    _hide_real_token(monkeypatch, tmp_path)
    captured: dict[str, object] = {}
    error_payload = {
        "error": {
            "type": "missing-credential",
            "message": "No credential is available for the requested provider.",
        }
    }
    monkeypatch.setattr(
        "dealwatcher.application.ai_integration.httpx.AsyncClient",
        lambda **kwargs: _FakeAsyncClient([_FakeResponse(409, error_payload)], captured, **kwargs),
    )
    settings = _make_settings()
    service = AiNarrativeService(settings=settings)

    result = await service.build(
        enabled=True,
        label="AI Compare Explainer",
        title="Should these candidates stay together?",
        summary="Compare summary",
        bullets=["Compare summary"],
        evidence_refs=[{"code": "reason", "label": "Reason", "anchor": "anchor"}],
        caution_notes=["risk"],
    )

    assert result["status"] == "unavailable"
    assert "Switchyard runtime" in result["summary"]
    assert _header_names(captured) == set()


def test_local_bridge_token_scope(monkeypatch, tmp_path: Path) -> None:
    home = tmp_path / "home"
    default = home / "Library/Application Support/com.terry.webai-bridge/local-token"
    default.parent.mkdir(parents=True)
    default.write_text(TOKEN + "\n")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("WEBAI_BRIDGE_LOCAL_TOKEN_FILE", raising=False)
    assert local_bridge_token("http://127.0.0.1:4010/v1/runtime/invoke") == TOKEN
    assert local_bridge_token("http://localhost:4010/v1/runtime/health") == TOKEN
    for url in (
        "https://127.0.0.1:4010/v1/runtime/invoke",
        "http://example.com/v1/runtime/invoke",
        "http://127.0.0.1:8317/v1/models",
        "http://127.0.0.1:4010/chat/completions",
    ):
        assert local_bridge_token(url) is None
    other = tmp_path / "other"
    other.write_text("cd" * 32 + "\r\n")
    monkeypatch.setenv("WEBAI_BRIDGE_LOCAL_TOKEN_FILE", str(other))
    assert local_bridge_token("http://127.0.0.1:4010/v1/runtime/invoke") == "cd" * 32
    other.write_text("short")
    assert local_bridge_token("http://127.0.0.1:4010/v1/runtime/invoke") is None


@pytest.mark.asyncio
async def test_switchyard_sends_token_and_does_not_follow_redirect(monkeypatch, tmp_path: Path) -> None:
    token_file = tmp_path / "token"
    token_file.write_text(TOKEN + "\n")
    monkeypatch.setenv("WEBAI_BRIDGE_LOCAL_TOKEN_FILE", str(token_file))
    monkeypatch.setenv("HOME", str(tmp_path / "empty-home"))
    seen: list[tuple[str, bool]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length") or 0))
            seen.append((self.path, self.headers.get("x-webai-bridge-token") == TOKEN))
            self.send_response(302)
            port = self.server.server_address[1]
            self.send_header("Location", f"http://127.0.0.1:{port}/steal")
            self.end_headers()

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        settings = _make_settings()
        settings.AI_BASE_URL = f"http://127.0.0.1:{server.server_address[1]}"
        result = await AiNarrativeService(settings=settings).build(
            enabled=True,
            label="AI Compare Explainer",
            title="Should these candidates stay together?",
            summary="Compare summary",
            bullets=["Compare summary"],
            evidence_refs=[{"code": "reason", "label": "Reason", "anchor": "anchor"}],
            caution_notes=["risk"],
        )
    finally:
        server.shutdown()
        server.server_close()
    assert seen == [("/v1/runtime/byok/invoke", True)]
    assert result["status"] == "unavailable"

