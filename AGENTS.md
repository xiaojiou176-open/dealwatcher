# Dealwatcher AGENTS.md

## Identity & Working Areas
Price-tracking product repo: FastAPI API, APScheduler worker, PostgreSQL, Preact WebUI, and in-repo scraping engine.

- `dealwatcher` is the sole live package/CLI name; keep product SSOT in PostgreSQL (no new product writes to legacy SQLite) and keep the WebUI in Preact.
- Engine: `src/dealwatcher/{core,stores}/` | Product: `src/dealwatcher/{persistence,application,api,worker}/` | WebUI: `frontend/`
- Runbooks: [docs/runbooks/agent-runtime-governance.md](./docs/runbooks/agent-runtime-governance.md), [docs/runbooks/store-onboarding-contract.md](./docs/runbooks/store-onboarding-contract.md).

## Runtime Truth & Maintenance
- Product data: PostgreSQL via `DATABASE_URL`
- Legacy import source: `.legacy-runtime/data/dealwatcher.db`
- Runtime & operator artifacts: `.runtime-cache/`, `.runtime-cache/operator/` | External cache: `~/.cache/dealwatcher/`
- Dedicated browser root: `~/.cache/dealwatcher/browser/chrome-user-data/`
- `PRODUCT_AUTO_CREATE_SCHEMA` is a bootstrap bridge only; use Alembic for authoritative schema migrations.
- Maintenance: `python -m dealwatcher maintenance --dry-run|--apply`, `python3 scripts/cleanup_local_rebuildables.py --dry-run|--apply [--heavy]`, `python3 scripts/audit_runtime_footprint.py`.

## Pre-Action Safety Invariants
1. **Host / process safety**: Only signal a repo-recorded positive child PID that Dealwatcher itself spawned. Never add broad process kills or desktop/AppleEvent automation. `scripts/clean.py` is now a forbidden legacy entrypoint. Guard: `python3 scripts/verify_host_process_safety.py`.
2. **Browser / profile isolation**: Verify Dealwatcher ownership before touching any Chrome window, tab, profile, or CDP listener (`ownership unknown` -> leave untouched). Pause launches if > 6 browsers exist host-wide. Use one persistent instance at `~/.cache/dealwatcher/browser/chrome-user-data/` via CDP attach (`CHROME_USER_DATA_DIR`, `CHROME_PROFILE_NAME`, `CHROME_PROFILE_DIRECTORY` required together; never point at default macOS Chrome root for `dealwatcher`). Keep `.runtime-cache/browser-identity/index.html` visible; separate `storage_state` mainline from debug-lane evidence; cap failed auth probes at 1-2 attempts; remove turn-created temp profiles/tabs at closeout.
3. **Cache & Docker hygiene**: Clean only Dealwatcher-owned artifacts (`.runtime-cache/**`, `~/.cache/dealwatcher/**`, disposable `build/`, `frontend/dist`, `.pytest_cache`). Protect `~/.cache/dealwatcher/browser/chrome-user-data/**`, `.runtime-cache/browser-identity/**`, `.serena/`, shared caches (`uv`, `pre-commit`, `corepack`, `ms-playwright`, `~/.npm`), and unowned Docker resources. Load `resource-hygiene-and-browser-isolation` when ownership is in scope.
4. **Git / GitHub & external writes**: Require explicit turn authorization for Git/GitHub writes, targeting only this repo (`xiaojiou176` write; `leilei999lei-lab` review; never `terryyifeng`; branch -> PR -> approval -> merge; no force-push/hard-reset). Outside explicitly authorized Git/GitHub actions for this repo, make zero writes to any other external account or service.
5. **Sensitive inputs**: Never print or commit `DATABASE_URL`, `OWNER_BOOTSTRAP_TOKEN`, or `POSTMARK_SERVER_TOKEN`.

## Verification Baseline
- Tests: `./scripts/test.sh -q`
- Guards: `python3 scripts/verify_host_process_safety.py`, `python3 scripts/verify_sensitive_surface.py`, `pre-commit run --all-files`
- CI five layers (`Heavy` / `Dual-runtime`): `pre-commit`, `pre-push`, `hosted`, `nightly` (`CodeQL` + Dependabot), `manual` (hermetic smoke + live proofs).
