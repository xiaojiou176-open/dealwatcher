<p align="center">
  <img src="https://em-content.zobj.net/source/apple/391/shopping-bags_1f6cd-fe0f.png" width="120" alt="shopping bags" />
</p>

<h1 align="center">dealwatcher</h1>
<!-- mcp-name: io.github.xiaojiou176-open/dealwatcher -->

<p align="center">
  <strong>let prices fight, you sit and watch</strong>
</p>

<p align="center">
  <a href="https://github.com/xiaojiou176-open/dealwatcher/stargazers"><img src="https://img.shields.io/github/stars/xiaojiou176-open/dealwatcher?style=flat&color=yellow" alt="Stars"></a>
  <a href="https://github.com/xiaojiou176-open/dealwatcher/commits/main"><img src="https://img.shields.io/github/last-commit/xiaojiou176-open/dealwatcher?style=flat" alt="Last Commit"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/xiaojiou176-open/dealwatcher?style=flat" alt="License"></a>
</p>

<p align="center">
  <a href="#what-you-get">What You Get</a> •
  <a href="#install">Install</a> •
  <a href="#how-it-work">How It Work</a> •
  <a href="#ecosystem">Ecosystem</a>
</p>

---

dealwatcher watches the products you care about across vendors, replays history, and tells you when to pull the trigger. Browser extension and dashboard included.

```
┌──────────────────────────────────────┐
│  LOCAL-FIRST          ████████ 100%  │
│  SOURCE-TRACEABLE     ████████ 100%  │
│  TYPING REQUIRED      ░░░░░░░░   0%  │
│  VIBES                ████████ ZERO  │
│                                FILLER│
└──────────────────────────────────────┘
```

> Track prices across vendors. Get the receipt before you check out.

## Start Here

Choose the first door that matches your real goal:

- [`Compare Preview`](https://xiaojiou176.codes/compare-preview.html#sample-compare-demo) is the fastest truthful product tour before installing anything.
- [`Quick Start`](https://xiaojiou176.codes/quick-start.html) takes you from the sample into the local runtime.
- [`Builders`](https://xiaojiou176.codes/builders.html) is the specialist route for the read-only MCP/API surface. Specialist route: [Builder Route](https://xiaojiou176.codes/builders.html)
- [`Compare Preview`](https://xiaojiou176.codes/compare-preview.html) has the full walkthrough; [`Proof`](https://xiaojiou176.codes/proof.html) maps claims to evidence.

The public builder route is also available in [`./site/builders.html`](./site/builders.html). Then read the machine-readable mirrors in the same order: [`./site/llms.txt`](./site/llms.txt), [`./site/data/builder-client-catalog.json`](./site/data/builder-client-catalog.json), [`./site/data/builder-client-starters.json`](./site/data/builder-client-starters.json), [`./site/data/builder-starter-pack.json`](./site/data/builder-starter-pack.json), and [`./site/data/builder-client-configs.json`](./site/data/builder-client-configs.json).

Current GitHub public entry: [dealwatcher](https://github.com/xiaojiou176-open/dealwatcher). For the latest release, use the [latest release page](https://github.com/xiaojiou176-open/dealwatcher/releases/latest).

## What You Get

| Surface | What |
|---|---|
| `dealwatcher core` | Price-monitoring engine. Crawl, normalize, score, alert. |
| `dealwatcher frontend` | Compare-first dashboard. See the deal, not the noise. |
| `browser extension` | Right-click any product. dealwatcher does the rest. |
| `dealwatcher worker` | Scheduled checks, alembic-backed history. |
| `public skills` | Drop into Claude/Codex/OpenClaw and let the agent shop. |

> [!IMPORTANT]
> Local-first by default. No silent telemetry. No cloud round-trip. Your data stays on your machine until you explicitly ship it somewhere.

## Install

```bash
git clone https://github.com/xiaojiou176-open/dealwatcher.git
cd dealwatcher
# follow the per-stack quickstart in INSTALL.md or docs/
```

Three commands. No `curl | sh`. No login. Read what you run.

Install break? Open your favorite agent and say *"Read AGENTS.md and bootstrap dealwatcher for me."* Agent fix own brain. Long version: [`docs/`](./docs/).

## Run It

The product runtime is local. For the quickest setup, run `./scripts/quickstart_stack.sh`; for a manual setup, `./scripts/bootstrap.sh` and then start the server and worker in separate terminals:

```bash
cp .env.example .env
PYTHONPATH=src uv run python -m dealwatcher maintenance --dry-run
PYTHONPATH=src uv run python -m dealwatcher server
PYTHONPATH=src uv run python -m dealwatcher worker
```

The supported owner bootstrap command is `python -m dealwatcher bootstrap-owner`. The product also supports `python -m dealwatcher server` and `python -m dealwatcher worker`. Product data is stored in PostgreSQL.

## How It Work

The repo is seven layers — exactly the seven commits in `git log`. New work goes in as small named PRs. No 50-file mystery commits.

| Layer | What |
|---|---|
| `chore: scaffold` | License, governance, hygiene gates, CI scaffolding. |
| `feat(core)` | The primary engine. The reason dealwatcher exists. |
| `feat(modules)` | Packages, adapters, services, plugins. The second floor. |
| `feat(contracts)` | Schemas, configs, public boundaries. Other code talks here. |
| `test:` | Receipts. Everything in this layer must run. |
| `feat(ops)` | Scripts, infra, CI helpers, build glue. |
| `docs:` | Public docs surface. The pretty face. |

`git log` reads like a building floor plan. Look once, know the whole shape.

## Boundaries

Product source of truth is PostgreSQL via `DATABASE_URL`; SQLite remains a one-way import bridge from `.legacy-runtime/data/dealwatcher.db`. The public Compare Preview is a read-only sample, while the local runtime handles watch tasks and compare-aware watch groups.

The builder route is read-only first. Dealwatcher is not a hosted multi-tenant builder platform, and it does **not** ship a formal SDK or promise write-side MCP.

English is the canonical collaboration language for tracked docs, CI diagnostics, contributions, and repository governance. Product-facing bilingual work belongs in the shared i18n system rather than scattered literals. Secret scanning is enforced in CI.

## Verification Lanes

Run `./scripts/test.sh -q` for the backend baseline and `./scripts/smoke_product_hermetic.sh` for hermetic product smoke. `python3 scripts/verify_host_process_safety.py` checks the host-process boundary; `pnpm -C frontend build` builds the WebUI.

- `pre-commit` covers fast local hygiene, including `pre-commit run --all-files`.
- `pre-push` runs repository checks before a branch leaves your machine.
- `hosted` GitHub Actions runs governance, tests, frontend, product smoke, secret hygiene, and Trivy checks.
- `nightly` covers scheduled CodeQL and dependency-maintenance intake.
- `manual` is for hermetic smoke and live proofs when a task needs them.

## Contributing

Keep changes surgical and run the relevant verification lane. Read [`CONTRIBUTING.md`](./CONTRIBUTING.md) for the full contribution workflow and checks.

## Security

Security reports must stay private. Use [`SECURITY.md`](./SECURITY.md) and GitHub private vulnerability reporting rather than public issues.

## Support

Product usage questions and reproducible defects belong in [`SUPPORT.md`](./SUPPORT.md).

## Ecosystem

dealwatcher lives in the **yard family**: seven yards. one philosophy: structured input, structured output, structured proof.

| Repo | What |
|---|---|
| [**switchyard**](https://github.com/xiaojiou176-open/switchyard) | model & agent runtime switch board |
| [**browserclickyard**](https://github.com/xiaojiou176-open/browserclickyard) | your AI clicks, your browser obeys |
| [**noteyard**](https://github.com/xiaojiou176-open/noteyard) | your Apple Notes never really die |
| [**dealwatcher**](https://github.com/xiaojiou176-open/dealwatcher) *(you here)* | let prices fight, you sit and watch |
| [**docyard**](https://github.com/xiaojiou176-open/docyard) | docs site in, markdown out, no scraping by hand |
| [**fileyard**](https://github.com/xiaojiou176-open/fileyard) | messy folders in, organized library out |
| [**proofyard**](https://github.com/xiaojiou176-open/proofyard) | every claim ships with its receipt |

Cross-family taste:
[**BeamMe**](https://github.com/xiaojiou176-open/BeamMe) ·
[**BrewMe**](https://github.com/xiaojiou176-open/BrewMe) ·
[**OpenVibeCoding**](https://github.com/xiaojiou176-open/OpenVibeCoding) ·
[**proofyard**](https://github.com/xiaojiou176-open/proofyard).

## Star This Repo

If dealwatcher saves you a click, an hour, or a headache — star costs zero. Fair trade. ⭐

[![Star History Chart](https://api.star-history.com/svg?repos=xiaojiou176-open/dealwatcher&type=Date)](https://star-history.com/#xiaojiou176-open/dealwatcher&Date)

## Also by xiaojiou176

- **[switchyard](https://github.com/xiaojiou176-open/switchyard)** — model & agent runtime switch board
- **[browserclickyard](https://github.com/xiaojiou176-open/browserclickyard)** — your AI clicks, your browser obeys
- **[BeamMe](https://github.com/xiaojiou176-open/BeamMe)** — beam your agent config to any planet
- **[BrewMe](https://github.com/xiaojiou176-open/BrewMe)** — wake up, news already brewed
- **[OpenVibeCoding](https://github.com/xiaojiou176-open/OpenVibeCoding)** — AI codes overnight, you ship in the morning

## License

MIT — small print, big freedom.
