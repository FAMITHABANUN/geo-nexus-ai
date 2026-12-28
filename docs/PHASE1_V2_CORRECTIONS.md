# GEO NEXUS AI - Phase 1 v2 corrections

Responds to the independent static source review of
`GEO_NEXUS_AI_Phase1_Updated.zip`. Only files needed for the review items were changed.

## Summary of corrections

| # | Review item | Correction |
|---|---|---|
| 1 | Hard-coded API URL | `frontend/src/App.jsx` now uses `import.meta.env.VITE_API_BASE_URL`, falling back to `http://127.0.0.1:8000`; trailing slashes are trimmed. `frontend/.env.example` added; `.gitignore` covers `.env.local`. |
| 2 | Upload authentication | `UploadLimitMiddleware` no longer checks only for a `Bearer ` prefix. It validates the JWT with the same `authenticate_token()` function the API dependency uses (signature, algorithm, `exp`/`iat`/`sub`, token version, user exists and is active) **before** the body is read. Missing, malformed, expired, badly signed, revoked and inactive-user tokens get 401; database failure fails closed (503). Exactly one `Authorization` header is accepted (a duplicate-header mismatch between the guard and FastAPI's dependency would otherwise have been a bypass). Size limit (10 MB + overhead, 413), 10 MB file limit and PDF validation are unchanged. `save_upload_file` now removes partial files on every failure, including task cancellation / client disconnect, and never removes a file it did not create. (Superseded in v3: roles are now also checked in the guard; see `PHASE1_V3_CORRECTIONS.md`.) |
| 3 | Environment configuration | `.env.example` documents `GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY` (empty placeholder), how to generate secrets, and every existing variable. `config.py` now fails at start-up with a `ConfigurationError` naming the variable and showing the generator command when a secret is missing, blank, a placeholder, has stray whitespace or is under 32 bytes. Secret values are never printed. |
| 4 | Throttle concurrency | Confirmed defect: `record_login_success` deleted the whole account row, erasing failures reserved by concurrent attempts. Added `login_throttles.pending_attempts` (reservations whose outcome is unknown). A success now resets the account counter to the number of *other* pending attempts, keeps a lock written by concurrent failures, and releases only its own IP reservation. All reads/writes remain inside one `BEGIN IMMEDIATE` transaction. Limits, window, lockout, account + IP scopes and HTTP behaviour are unchanged. Policy difference (intended): a success clears failures that are already finalised, but not attempts still in flight. A request that crashes between reservation and result leaves one stale pending count until its window expires (conservative). |
| 5 | Migration safety | One new additive step: `ALTER TABLE login_throttles ADD COLUMN pending_attempts INTEGER NOT NULL DEFAULT 0` (only if missing; `add_login_throttle_table.py` updated to match). `migrate_phase1.py` backups are now integrity-checked, never overwrite an earlier backup, and abort the migration if the check fails. No drops, deletes or rewrites. |
| 6 | README | Replaced the template README with full project documentation. Only implemented features are described; limitations are listed. |

## Files modified

- `frontend/src/App.jsx` (API base URL constant only)
- `frontend/.gitignore`
- `backend/upload_security.py`
- `backend/auth/dependencies.py`
- `backend/auth/config.py`
- `backend/auth/login_throttle.py`
- `backend/auth/db_migrations.py`
- `add_login_throttle_table.py`
- `migrate_phase1.py`
- `.env.example`
- `README.md`
- `docs/PHASE1_REPORT.md` (statements made stale by v2 updated)
- `tests/test_database.py` (tests appended)

## Files added

- `frontend/.env.example`
- `tests/test_upload_auth.py`
- `tests/test_login_throttle_concurrency.py`
- `tests/test_config.py`
- `docs/PHASE1_V2_CORRECTIONS.md`

## Upgrade steps

1. Stop the backend and back up `geo_nexus.db` (README section 10).
2. `python migrate_phase1.py`
3. Make sure `.env` has both required secrets (README section 7).
4. For a production frontend build, set `VITE_API_BASE_URL` before `npm run build`.
