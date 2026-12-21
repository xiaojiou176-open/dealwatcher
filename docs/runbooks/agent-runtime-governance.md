# Dealwatcher Agent Runtime Governance & Operations

On-demand runbook archiving detailed CI layering, browser/profile isolation procedures, resource hygiene budgets, and closeout rules referenced from [`AGENTS.md`](../../AGENTS.md).

## 1. CI Five-Layer Verification Contract

- Repository profile: tier `Heavy`, stack `Dual-runtime`, browser `yes`, external-proof `yes`.
- Required five verification layers (no separate `weekly` lane; fold historical weekly checks into `nightly` or `manual`):
  1. `pre-commit`: fast local hygiene via `pre-commit run --all-files` (host safety, sensitive surface, staged `gitleaks`).
  2. `pre-push`: managed hook (`git diff --check`, `actionlint`, host/sensitive/artifact/root allowlist guards).
  3. `hosted`: required GitHub Actions checks on `main` (governance, backend tests, package & extension builds, secret hygiene, frontend build, PostgreSQL product smoke).
  4. `nightly`: scheduled `CodeQL` analysis and nightly Dependabot maintenance intake.
  5. `manual`: hermetic smoke (`./scripts/smoke_product_hermetic.sh`), credentialed remote verification, browser debug lane, and other live/platform proofs.

## 2. Host & Process Safety Protocol

- Dealwatcher runs on a shared multi-repo workstation; never mass-match processes, issue broad forced signals, or drive desktop GUI / force-quit / AppleEvent automation to recover repo state.
- Only signal a repo-recorded positive child PID that Dealwatcher itself spawned.
- `scripts/clean.py` is a forbidden legacy entrypoint; keep maintenance and cleanup on canonical entrypoints:
  - `./scripts/launch_dealwatcher_chrome.sh`
  - `python3 scripts/open_dealwatcher_account_pages.py`
  - `python3 scripts/cleanup_local_rebuildables.py --dry-run|--apply [--heavy]`
  - `python3 scripts/audit_runtime_footprint.py`
  - `python -m dealwatcher maintenance --dry-run|--apply`
- Automated guard: `python3 scripts/verify_host_process_safety.py` (enforced in both pre-commit and CI).
- If ownership of any process, browser instance, profile, or Docker artifact is ambiguous, refuse destructive actions and report it as `ownership unknown`.

## 3. Browser & Profile Isolation Protocol

- Inspect live machine state before browser work. Verify Dealwatcher ownership via a repo-owned `CHROME_USER_DATA_DIR`, explicit Dealwatcher profile contract, or a throwaway debug lane created in the current turn. Treat unowned windows, tabs, profiles, or reachable debug listeners as another repo's active workspace.
- Machine-wide ceiling: If more than **6** browser instances are already running on the host, pause new launches and complete non-browser work first or wait for active owners to recover resources.
- Dedicated browser root: `~/.cache/dealwatcher/browser/chrome-user-data/` (single long-lived instance + CDP attach; human operators and automation attach to the same instance without second-launching).
- Real profile contract requires all three variables together:
  - `CHROME_USER_DATA_DIR` (must point to the dedicated Dealwatcher root, never the default macOS Google Chrome root when `CHROME_PROFILE_NAME=dealwatcher`)
  - `CHROME_PROFILE_NAME`
  - `CHROME_PROFILE_DIRECTORY`
- One-time profile migration: Fully quit any Google Chrome process using the default macOS Chrome user-data root before migrating into the dedicated Dealwatcher root.
- Human-facing identity anchor: `.runtime-cache/browser-identity/index.html`. Keep the identity tab visible when practical; manual one-time pinning is fine, and avoid automating Chrome private avatar/theme internals or Dock hacks.
- Evidence separation: Keep the `storage_state` mainline and browser debug lane distinct—repo-owned debug bootstrap success is not authenticated-profile proof, and clone/debug evidence is not raw profile truth.
- Attempt cap & cleanup: Limit real authenticated profile/listener checks to **1-2 fresh attempts** before logging an external blocker. Minimize focus stealing, and close/delete any turn-created temporary `CHROME_USER_DATA_DIR`, cloned profile data, throwaway debug tabs, or repo-owned browser instances before closeout.
- When browser, Docker, or cache ownership is part of the task, load the repo-local skill `resource-hygiene-and-browser-isolation` (and maintainer runbook `.agents/Docs/runbooks/browser-debug-lane.md` when present locally).

## 4. Resource Hygiene & Cache Boundaries

- Repo-owned cache budget targets `.runtime-cache/**` plus `~/.cache/dealwatcher/**`.
- Protected exclusions (never auto-cleaned by TTL or rebuildable cleanup):
  - `~/.cache/dealwatcher/browser/chrome-user-data/**` (persistent dedicated browser workspace)
  - `.runtime-cache/browser-identity/**` (browser lane identity anchor, keep unless intentionally rotating the lane)
  - `.serena/` (local MCP/tool cache namespace; keep ignored and excluded from Dealwatcher cache ledgers)
  - Shared-layer caches (audit-only): `~/.cache/uv`, `~/.cache/pre-commit`, `~/.cache/node/corepack`, `~/Library/Caches/ms-playwright`, `~/.npm`
- Disposable repo-owned build outputs (`build/`, `frontend/dist`, `.pytest_cache`) should be cleaned via `scripts/cleanup_local_rebuildables.py` when no longer needed after verification.
- Docker: Never run global pruning (`docker system prune -a`) or delete containers, images, or volumes without proven Dealwatcher ownership.

## 5. Git, GitHub & External Write Closeout Rules

- Default stance: No commits, pushes, PRs, merges, or branch/worktree deletions unless explicitly authorized in the current turn.
- Authorized Git/GitHub writes target only this repository:
  - Default write identity: `xiaojiou176`
  - Independent reviewer/approver identity: `leilei999lei-lab`
  - Never use `terryyifeng` in this repository.
- Follow branch -> PR -> approval -> merge whenever `main` protection requires review. Never force-push, hard-reset, or bypass review gates. Target closeout shape: `main` landed, one retained worktree, no stale delivery PRs or branches left open.
- External write safety: Outside explicitly authorized Git/GitHub actions for this repo, make zero writes to Owner's external accounts or services (social platforms, messaging, contacts, browser bookmarks/history, or third-party account/profile edits).
