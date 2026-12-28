# GEO NEXUS AI — Phase 1 Report (Backend and Security Completion)

SIH Problem ID 26023. Scope: Phase 1 only. No Phase 2 features were started.

## 1. Setup

```bash
# from the project root, inside your virtual environment
pip install -r requirements.txt          # runtime
pip install -r requirements-dev.txt      # + pytest, httpx (for the tests)

# BEFORE first start after upgrading: migrate the existing database
python migrate_phase1.py
```

`migrate_phase1.py` writes a consistent backup (`geo_nexus.db.bak-<timestamp>`) next to
your database, then applies only additive changes (see section 4). It is idempotent.
The same migrations also run automatically at server start-up and in `create_admin.py`.
Backups match `.gitignore` (`*.db.bak*`) and must not be committed or shared.

### Environment changes (`.env.example` lists everything; placeholders only)

| Variable | Status | Notes |
|---|---|---|
| `GEO_NEXUS_SECRET_KEY` | required | **Now must be at least 32 bytes** (HS256). Server refuses to start otherwise. Generate: `python -c "import secrets; print(secrets.token_hex(32))"`. A shorter existing key must be replaced; everyone is signed out once. |
| `GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY` | required (unchanged) | Use a different value from the secret key. |
| `GEO_NEXUS_ACCESS_TOKEN_EXPIRE_MINUTES` | optional, default 30 | |
| `GEO_NEXUS_CORS_ORIGINS` | optional | Defaults to the two Vite dev origins. `*` is rejected. |
| `GEO_NEXUS_DATABASE_PATH`, `_UPLOAD_DIR`, `_REPORT_DIR` | optional | Used by the test suite for isolation. Unset = original locations. |

**Existing sessions:** tokens issued before this upgrade carry no token-version claim and are
rejected, so every user signs in once after deployment.

## 2. Assessment of the supplied project

**Already implemented and kept:** Argon2 hashing, JWT creation, `login_throttles` table with
HMAC digests and `BEGIN IMMEDIATE` writes, role dependencies (`ADMIN_ONLY`, ...), owner-scoped
report access, foreign-key PRAGMA, 10 MB streaming limit, PDF signature check, page-limit
constant, temp-file cleanup on most paths, last-admin checks inside an immediate transaction.

**Defects and weaknesses found (all verified, then fixed):**

1. `create_admin.py` crashed (`TypeError: EmailStr() takes no arguments`) — admin bootstrap was broken.
2. Password change did not invalidate existing tokens; deactivate → reactivate revived old tokens.
3. JWT decoding did not require `exp`/`iat`/`sub`.
4. `GEO_NEXUS_SECRET_KEY` had no length check.
5. Throttle: verification happened *before* the attempt was recorded, so N parallel guesses all
   got through; a lock whose expiry preceded a longer failure window re-locked instantly; expired
   rows were never pruned; `datetime.utcnow()` (deprecated); IPv6 /64 rotation bypassed the IP limit.
6. `login_throttles` was created only by a manual script, not at start-up (fresh/rebuilt DB had no table).
7. Unique index on `report_id` and any case-insensitive email index existed only if manual scripts
   had been run; the model's only email constraint was case-sensitive.
8. Concurrent duplicate registration returned **500** instead of 409.
9. Encrypted / over-long / unreadable PDFs reached `analyze-document` and `extract-text` as an unhandled
   `ValueError` → 500; page limit was only enforced after the file had been stored.
10. Generated PDF report was left on disk if any step after generation failed.
11. `/analyze-document` response leaked a server filesystem path (`report_pdf`). Not used by the frontend.
12. `download-report` ID check used `str.isalnum()`, which accepts non-ASCII characters.
13. FastAPI's default 422 body echoed submitted values (e.g. the rejected password).
14. Multipart bodies were parsed/spooled to disk before authentication and size checks.
15. Welcome-email code used `print`; no logging configuration; no consistent error handlers.
16. The old root-level `test_report_id_protection.py` could never fail: it omits the required
    `filename`, so the first insert raises an `IntegrityError` and prints "PASSED". The old root test
    scripts also open the real database at import time.

## 3. Security improvements

- **Tokens:** `users.token_version` (claim `tv`). Bumped on password change and on any status
  change; password change returns a fresh token so the user stays signed in. `exp`, `iat`, `sub`, `tv`
  are mandatory. The frontend now stores the returned token (4-line change in `App.jsx`).
- **Throttling (spec: 5/account, 20/IP, 15-minute window and lockout):** attempts are *reserved*
  inside one `BEGIN IMMEDIATE` transaction before the password is checked, so concurrency cannot
  exceed the limit. Success resets the account's *finalised* failures and returns its own IP reservation;
  failures still in flight and locks written by concurrent attempts are kept (see v2 corrections). HTTP 429 with `Retry-After`. Failed attempts 1–5 return 401 and the
  6th gets 429 (behaviour of the original code retained). Identical for existing and non-existing
  emails. Digests only (HMAC-SHA256); raw email/IP are never stored. `X-Forwarded-For` is ignored;
  IPv6 is grouped by /64. Expired rows are pruned. Storage failure fails closed (503).
- **Login input:** oversized email/password is rejected without running Argon2; unreadable stored
  hashes count as failures; hashes are upgraded transparently if parameters are outdated.
- **Registration:** normalised (NFKC + lower) emails; blank / email-equal passwords and control
  characters rejected; unique-race → 409.
- **Administrator protection:** existing application checks kept; added database triggers
  (`trg_users_keep_active_admin_update/_delete`) so *no* statement can remove or deactivate the last
  active administrator. Trigger failures become a clean 400.
- **Database:** unique index on `lower(email)` and on `report_id` (created only after a duplicate
  check; duplicates are reported, never deleted). FK enforcement verified on every connection.
- **Uploads:** JWT validated (full validation, v2) before the body is read + `Content-Length`/streamed size guard (413) before parsing; PDF content
  validated with pypdf (signature, parse, first page, encryption, page count) *at upload*; safe display
  filename (stored names are always server uuids); `xb` exclusive create; failed uploads/partial files
  removed; stale `processing_*.pdf` swept on start-up; no orphan reports.
- **Errors:** sanitised 422s; 409/503/500 mapping for database errors; catch-all returns
  `{"detail":"An internal error occurred.","request_id":...}` while the traceback is logged with the same id;
  CORS headers survive error responses; `nosniff`, `X-Frame-Options`, `no-referrer`; `no-store` on `/auth/*`.

## 4. Database migration (additive, non-destructive)

`python migrate_phase1.py` (backup first). It performs, only if missing:
create `login_throttles`; add `login_throttles.pending_attempts INTEGER NOT NULL DEFAULT 0` (v2);
add `analysis_records.ai_analysis` (existing behaviour) and
`users.token_version INTEGER NOT NULL DEFAULT 0`; create `ux_users_email_lower`,
`ux_analysis_records_report_id`; create the two last-admin triggers. Existing rows are untouched.
It reports (does not repair) foreign-key violations. The older `add_login_throttle_table.py` and
`add_report_id_index.py` use the same names with `IF NOT EXISTS` and remain harmless.
Rollback: stop the app and restore the `.bak-` copy.

## 5. Tests

`python -m pytest` runs only `tests/` (see `pytest.ini`) against a temporary database, upload and report
folder; `conftest.py` aborts if the database path is not inside that temp folder.
Result of the *original* Phase 1 delivery (Python 3.13, SQLAlchemy 2.1, FastAPI 0.168): 122 passed, 0 failed.
That figure predates the v2 corrections; see `docs/PHASE1_V2_CORRECTIONS.md` for the v2 verification status.

| Required item | Tests |
|---|---|
| 1 Successful login / 2 Invalid login | `test_auth.py` |
| 3 Account limit / 4 IP limit / 5 Lockout expiry / 6 Window reset / 7 Success reset | `test_rate_limit.py` |
| 8 Duplicate email / 9 Concurrent duplicate registration | `test_registration_and_rbac.py` |
| 10 Role authorization / 11 Admin-only routes | `test_registration_and_rbac.py` |
| 12 Last-admin / 13 Concurrent admin protection | `test_admin_protection.py` |
| 14 FK integrity / 15 Duplicate report id | `test_database.py` |
| 16 Invalid PDF / 17 Oversized / 18 Encrypted & malformed / 19 Failure cleanup | `test_uploads.py` |
| 20 Regression | `test_uploads.py` (full analyse → store → download), `test_error_handling.py`; unchanged AI/extraction/report scripts re-run |

Also exercised: migration of a legacy-shaped database (data preserved, idempotent, duplicates skipped,
FK violations reported), `create_admin` on a fresh database, a live `uvicorn` run (login, 5×401 then
429 + `Retry-After: 900`), and `vite build`. Seven deliberate code breakages were introduced in a scratch
copy and every one was detected by the suite.

## 6. Known limitations / decisions for review

- **Administrators can see every user's records** (existing behaviour in `/reports` and
  `/download-report`, kept). Say if admins should be limited to management functions only.
- A real `.env` and your actual database were not available, so the migration was verified on
  legacy-shaped test databases, not yours. Run it on a copy first if you prefer.
- Registration, `change-password` (current-password guesses) and `/auth/me` are not throttled; only login is, per spec.
- Heavy PDF parsing runs synchronously inside async endpoints (existing design; a hostile 10 MB PDF can
  occupy the worker). Moving it to a threadpool/worker is a candidate for a later phase.
- Behind a reverse proxy, run uvicorn with `--proxy-headers --forwarded-allow-ips=<proxy>` so the peer
  address is the real client; otherwise all users share one IP bucket.
- `/docs` and `/openapi.json` remain public (useful for the demo).
- Scanned (text-less) PDFs are still analysed with warnings, as before; OCR is Phase 2.
- Frontend ESLint reports 12 problems that exist in the supplied source; untouched.
- Legacy root `test_*.py` scripts were left in place but are superseded; do not run them against a production database.
