# Dealwatcher Diff Review Checklist

High-signal checks for independent diff reviewers (beyond pytest and CI scripts):

1. **PostgreSQL & Migration Truth**: Confirm all product writes go to PostgreSQL (`DATABASE_URL`) via Alembic migrations—never legacy SQLite writes or relying on `PRODUCT_AUTO_CREATE_SCHEMA` as a permanent migration path.
2. **Store Onboarding & Enablement Integrity**: Verify store adapters declare complete metadata in `src/dealwatcher/stores/manifest.py`, keep `official_in_progress` stores ineligible for `ENABLED_STORES` live binding, and keep limited-support URLs strictly evidence-only (no watch tasks or alerts).
3. **Host Process, Browser & Cache Isolation**: Check that code/scripts never widen process signals beyond repo-recorded child PIDs, never second-launch or touch unowned Chrome/Docker resources, and keep `~/.cache/dealwatcher/browser/chrome-user-data/**` and `.runtime-cache/browser-identity/**` excluded from cleanup.
4. **Evidence Honesty & Secret Redaction**: Ensure `storage_state` mainline proof is never conflated with debug-lane bootstrap/clone evidence, and no cookies, local paths, or `DATABASE_URL` / `OWNER_BOOTSTRAP_TOKEN` / `POSTMARK_SERVER_TOKEN` leak into logs, bundles, or tracked docs.
5. **External Write, Language & Git Identity Boundaries**: Confirm zero unapproved writes to external accounts/services, pure-English tracked markdown/code surfaces, and only approved GitHub identities (`xiaojiou176` / `leilei999lei-lab`).
