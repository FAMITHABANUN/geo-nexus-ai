# GEO NEXUS AI - Phase 1 v3 corrections

Targeted changes on top of v2. No features, routes or migrations were removed or changed.

## 1. Login-throttle audit (successful logins overlapping failures)

Re-audited every ordering of begin / failure / success. The v2 design (pending reservations,
success clears only finalised failures, keeps in-flight attempts and concurrent locks) was
confirmed correct. One weakness was found and fixed:

- A request that crashed between reserving an attempt and finishing it (for example a database
  error or a hasher exception) left a reservation "pending" until the window expired, which
  made a later success retain one phantom failure. `POST /auth/login` now records such a crash
  as a failed attempt before the error is returned (HTTP 500 as before).

New deterministic tests (`tests/test_login_throttle_concurrency.py`):
all six valid interleavings of {A begins, A fails, B begins, B succeeds} with the exact expected
counter state; failures after a success count from zero; in-flight attempts still reach the
lockout after a success; a crash during verification leaves nothing pending.

## 2. Upload permission before the body is read

`UploadLimitMiddleware` now also rejects authenticated users whose role may not upload with
**403** before the body is read, spooled or size-checked. The allowed roles are a single
constant, `UPLOAD_ROLES` in `backend/auth/permissions.py`, used by both the middleware and the
existing `ADMIN_AND_GEOLOGIST` endpoint dependency (still in place). JWT validation is
unchanged: invalid tokens are still 401, checked first.

New tests (`tests/test_upload_auth.py`): researcher gets 403 on all three endpoints with the body
never read; 403 takes precedence over the 413 size check; administrator and geologist pass;
invalid token stays 401; nothing is stored; middleware and endpoint share the role set.

## Files modified

- `backend/auth/permissions.py` (adds `UPLOAD_ROLES`; `ADMIN_AND_GEOLOGIST` unchanged in behaviour)
- `backend/upload_security.py`
- `backend/auth/routes.py` (login crash handling only)
- `tests/test_upload_auth.py`, `tests/test_login_throttle_concurrency.py` (tests appended)
- `README.md` (upload workflow step), `docs/PHASE1_V2_CORRECTIONS.md` (one sentence)

## Added

- `docs/PHASE1_V3_CORRECTIONS.md`

## Verification status

See the delivery message: the backend suite and the frontend build could not be executed in the
authoring environment (no network, required packages missing). Run:

    pip install -r requirements-dev.txt && python -m pytest -v
    cd frontend && npm install && npm run build
