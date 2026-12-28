# GEO NEXUS AI

**An Intelligent Geological Document Analysis, Knowledge Discovery and Automated Reporting System**

SIH Problem Statement: SIH26023

---

## Table of contents

1. [Overview and objectives](#1-overview-and-objectives)
2. [What is implemented (and what is not)](#2-what-is-implemented-and-what-is-not)
3. [Technology stack](#3-technology-stack)
4. [System architecture](#4-system-architecture)
5. [Project structure](#5-project-structure)
6. [Prerequisites](#6-prerequisites)
7. [Environment configuration](#7-environment-configuration)
8. [Backend installation and startup](#8-backend-installation-and-startup)
9. [Frontend installation and startup](#9-frontend-installation-and-startup)
10. [Database setup, migrations and backups](#10-database-setup-migrations-and-backups)
11. [Authentication and roles](#11-authentication-and-roles)
12. [PDF upload and analysis workflow](#12-pdf-upload-and-analysis-workflow)
13. [AI functionality](#13-ai-functionality)
14. [Knowledge graph](#14-knowledge-graph)
15. [PDF report generation](#15-pdf-report-generation)
16. [API documentation and access](#16-api-documentation-and-access)
17. [Testing](#17-testing)
18. [Security considerations](#18-security-considerations)
19. [Known limitations](#19-known-limitations)

---

## 1. Overview and objectives

Geological and mining knowledge is often locked inside scattered PDF
documents. GEO NEXUS AI turns a geological PDF into structured,
validated, connected information that can be reviewed, stored and
reported on.

Objectives:

- Let authorised users upload geological PDF documents safely.
- Extract and validate key geological fields (location, mineral,
  survey date, borehole ID, depth, rock type, formation, coordinates).
- Generate summaries, insights, recognised entities and relationships
  from the document text.
- Present the relationships as an interactive knowledge graph.
- Store every analysis and produce a downloadable PDF report.
- Control access by role (administrator, geologist, researcher).

## 2. What is implemented (and what is not)

| Capability | Status |
|---|---|
| Registration, login, JWT sessions, change password | Implemented |
| Roles: administrator, geologist, researcher; user management | Implemented |
| Login brute-force throttling (per account and per IP) | Implemented |
| Geological PDF upload, text extraction (text-based PDFs) | Implemented |
| Extraction of nine geological fields and rule-based validation | Implemented |
| Rule-based NLP: keywords, entities, relationships, summary, insights | Implemented |
| Saved analysis records and report history | Implemented |
| Interactive knowledge graph (from the saved analysis of the latest document) | Implemented |
| PDF report generation and secure download | Implemented |
| OCR for scanned PDFs and supported images | Implemented (local Tesseract; subject to documented limits) |
| Evidence-grounded GEO Assistant (document Q&A, discrepancy detection and comparison) | Implemented |
| Machine-learning / LLM models or external generative AI services | **Not implemented** |
| Cross-document knowledge graph, historical trend analysis | **Not implemented** |

The "AI" modules are deterministic, rule-based text analysers (regular
expressions and keyword dictionaries). They do not call an external AI
service.

## 3. Technology stack

| Layer | Technology |
|---|---|
| Backend API | Python 3.12+, FastAPI, Uvicorn |
| Database | SQLite through SQLAlchemy 2.x |
| Authentication | JWT (PyJWT, HS256), Argon2 password hashing (pwdlib) |
| PDF reading / validation | pypdf |
| PDF reports | ReportLab |
| Frontend | React 19, Vite, Tailwind CSS 4, lucide-react icons |
| Tests | pytest, httpx (FastAPI TestClient) |

## 4. System architecture

```
 Browser (React + Vite)
        |  HTTPS / JSON, Authorization: Bearer <JWT>
        v
 FastAPI application (backend/main.py)
   CORS  ->  UploadLimitMiddleware  ->  ErrorBoundaryMiddleware  ->  routes
        |                |
        |                +-- upload endpoints: JWT is validated and the
        |                    10 MB body limit enforced BEFORE the body is read
        v
 +-------------------+   +---------------------+   +-------------------+
 | backend/auth      |   | document_processing |   | ai_engine         |
 | users, JWT, roles |   | pdf_reader,         |   | NLP, entities,    |
 | throttling, admin |   | extractor, validator|   | relationships,    |
 +---------+---------+   +----------+----------+   | summary, insights |
           |                        |              +---------+---------+
           v                        v                        v
      SQLite database        datasets/uploads         reports/ (PDF generator)
      (geo_nexus.db)         (stored PDFs)            reports/generated
```

Request flow for `/analyze-document`: authenticate -> validate and store
PDF -> extract text -> extract fields -> validate -> AI analysis ->
generate report -> save an `analysis_records` row -> return the result.

## 5. Project structure

```
GEO_NEXUS_AI/
â”œâ”€â”€ backend/
â”‚   â”œâ”€â”€ main.py                 FastAPI app, upload/report/analysis endpoints
â”‚   â”œâ”€â”€ upload_security.py      upload guard middleware, safe PDF storage
â”‚   â”œâ”€â”€ errors.py               error handlers and error-boundary middleware
â”‚   â””â”€â”€ auth/
â”‚       â”œâ”€â”€ config.py           environment configuration and start-up checks
â”‚       â”œâ”€â”€ database.py         SQLite engine and sessions
â”‚       â”œâ”€â”€ models.py           User and AnalysisRecord models
â”‚       â”œâ”€â”€ dependencies.py     JWT validation (shared) and current-user dependency
â”‚       â”œâ”€â”€ permissions.py      role-based access dependencies
â”‚       â”œâ”€â”€ routes.py           /auth endpoints (register, login, users, ...)
â”‚       â”œâ”€â”€ login_throttle.py   persistent login throttling
â”‚       â”œâ”€â”€ db_migrations.py    additive, idempotent migrations
â”‚       â”œâ”€â”€ security.py, tokens.py, schemas.py, email_service.py
â”‚       â””â”€â”€ create_admin.py     first administrator bootstrap
â”œâ”€â”€ document_processing/        pdf_reader, information_extractor, data_validator
â”œâ”€â”€ ai_engine/                  NLP, entity recognition, relationships,
â”‚                               summariser, insight generator, ai_service
â”œâ”€â”€ reports/                    report_generator, pdf_report_generator
â”œâ”€â”€ frontend/                   React + Vite application (src/App.jsx, ...)
â”œâ”€â”€ tests/                      isolated pytest suite (the supported test suite)
â”œâ”€â”€ docs/                       Phase 1 reports
â”œâ”€â”€ migrate_phase1.py           backup + migrate the database
â”œâ”€â”€ add_*.py, check_*.py        earlier single-purpose migration/check scripts
â”œâ”€â”€ test_*.py (project root)    legacy scripts, NOT part of the pytest suite
â”œâ”€â”€ requirements.txt, requirements-dev.txt, pytest.ini
â””â”€â”€ .env.example                environment template (placeholders only)
```

## 6. Prerequisites

- Python 3.12 or newer
- Node.js 20.19 or newer, or 22+ (with npm)
- Git (optional)

## 7. Environment configuration

### Backend (`.env` in the project root)

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

Two secrets are **required**. Generate each one separately (run the
command twice, use different values):

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

| Variable | Required | Purpose |
|---|---|---|
| `GEO_NEXUS_SECRET_KEY` | yes | JWT signing key, at least 32 bytes |
| `GEO_NEXUS_LOGIN_THROTTLE_HMAC_KEY` | yes | HMAC key for the stored login-throttle digests, at least 32 bytes, different from the JWT key |
| `GEO_NEXUS_ACCESS_TOKEN_EXPIRE_MINUTES` | no (30) | JWT lifetime |
| `GEO_NEXUS_LOGIN_ACCOUNT_MAX_FAILURES` | no (5) | failures per account before lockout |
| `GEO_NEXUS_LOGIN_IP_MAX_FAILURES` | no (20) | failures per IP before lockout |
| `GEO_NEXUS_LOGIN_WINDOW_MINUTES` | no (15) | failure counting window |
| `GEO_NEXUS_LOGIN_LOCKOUT_MINUTES` | no (15) | lockout duration |
| `GEO_NEXUS_CORS_ORIGINS` | no | comma-separated allowed browser origins; `*` is rejected |
| `GEO_NEXUS_DATABASE_PATH`, `GEO_NEXUS_UPLOAD_DIR`, `GEO_NEXUS_REPORT_DIR` | no | storage overrides (used by the tests) |
| `EMAIL_ADDRESS`, `EMAIL_APP_PASSWORD` | no | optional welcome e-mail sender |

If a required secret is missing, empty, a placeholder or shorter than 32
bytes, the backend **stops at start-up** with a message that names the
variable and shows how to generate a value. Secret values are never
printed. Never commit `.env`.

### Frontend (Vite, build-time)

The API address comes from `VITE_API_BASE_URL`. If it is not set, the
development fallback `http://127.0.0.1:8000` is used.

| Situation | Setting |
|---|---|
| Local development | nothing to set (fallback is used) |
| Local, different port/host | `frontend/.env.local`: `VITE_API_BASE_URL=http://localhost:9000` |
| Production | set `VITE_API_BASE_URL=https://api.example.com` **when building** |

Vite embeds the value into the bundle at build time, so changing it
requires a rebuild. `VITE_*` values are public; never put secrets there.
For production also set the backend's `GEO_NEXUS_CORS_ORIGINS` to the
exact origin that serves the frontend (for example `https://geo.example.com`).
See `frontend/.env.example`.

## 8. Backend installation and startup

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # add requirements-dev.txt for tests

# configure .env first (section 7), then BACK UP your database (section 10)
python migrate_phase1.py             # safe, additive; creates a backup first

python -m backend.auth.create_admin  # only once, to create the first administrator

uvicorn backend.main:app --reload    # http://127.0.0.1:8000
```

Migrations also run automatically at server start-up. Behind a reverse
proxy start Uvicorn with `--proxy-headers --forwarded-allow-ips=<proxy ip>`
so that login throttling sees the real client address.

## 9. Frontend installation and startup

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173
npm run build        # production build into frontend/dist
npm run preview      # serve the production build locally
npm run lint         # ESLint
```

## 10. Database setup, migrations and backups

GEO NEXUS AI uses one SQLite file, `geo_nexus.db`, in the project root
(override with `GEO_NEXUS_DATABASE_PATH`). Database files are git-ignored
and must never be committed, shared or placed in a ZIP.

### Back up BEFORE migrating

1. Stop the backend.
2. Make a consistent copy (SQLite online backup; safe even if the file is in use).
   Run from the project root:

   ```bash
   python -c "import sqlite3; s=sqlite3.connect('geo_nexus.db'); d=sqlite3.connect('geo_nexus.db.bak-manual'); s.backup(d); print('integrity:', d.execute('PRAGMA integrity_check').fetchone()[0]); d.close(); s.close()"
   ```

   It must print `integrity: ok`. With the `sqlite3` command-line tool you can
   instead run `sqlite3 geo_nexus.db ".backup 'geo_nexus.db.bak-manual'"`.
   The name matches the `.gitignore` rule `*.db.bak*`. Keep the copy somewhere
   safe and **outside** any folder or ZIP you share.
3. Optional: try the migration on a copy first by pointing the setting at it:
   `GEO_NEXUS_DATABASE_PATH=/path/to/copy.db python migrate_phase1.py`.

### Apply migrations

```bash
python migrate_phase1.py             # writes geo_nexus.db.bak-<UTC time>, verifies it, migrates
python migrate_phase1.py --no-backup # only if you already made your own backup
```

`migrate_phase1.py` creates a timestamped backup next to the database
(never overwriting an earlier one), checks it with `PRAGMA integrity_check`,
and stops without migrating if that check fails. The migrations are
**additive and repeatable**:

- create missing tables (`users`, `analysis_records`, `login_throttles`)
- add `analysis_records.ai_analysis`, `users.token_version`
  (default 0), `login_throttles.pending_attempts` (default 0)
- create the unique indexes on `lower(users.email)` and
  `analysis_records.report_id` (skipped and reported, never forced, if
  duplicates exist)
- create triggers that prevent removing or deactivating the last active administrator

They never drop a table or column, never delete or rewrite user,
analysis or report data, and keep existing foreign keys and indexes.
Foreign-key violations in existing data are reported, not repaired.

### Roll back

Stop the backend, then replace `geo_nexus.db` with the backup copy.

## 11. Authentication and roles

- Register at the login page (`POST /auth/register`). New accounts are
  always **researchers**; the role cannot be chosen at registration.
- Login (`POST /auth/login`, OAuth2 password form) returns a JWT. The
  frontend sends it as `Authorization: Bearer <token>`.
- Tokens carry `exp`, `iat`, `sub` and a token-version claim. Changing a
  password or an account's status invalidates older tokens.
- The first administrator is created with `python -m backend.auth.create_admin`.

| Role | Can do |
|---|---|
| Administrator | everything: upload and analyse documents, view **all** reports, manage users (change role, activate/deactivate) |
| Geologist | upload and analyse documents; view and download their own reports and analyses |
| Researcher | view and download their own reports and analyses; cannot upload |

The system never allows the last active administrator to be demoted,
deactivated or deleted (checked in the application and by database triggers).

## 12. PDF upload and analysis workflow

Endpoints `/upload-document`, `/extract-text` and `/analyze-document`
(administrators and geologists only):

1. The upload guard validates the bearer token (signature, expiry,
   required claims, user active, token version) **before** reading the
   request body. Missing, malformed, expired, revoked or invalid tokens
   get `401`; a valid user whose role may not upload (researcher) gets
   `403`. In both cases the body is never read or stored. Exactly one
   `Authorization` header is accepted.
2. The hard size limit is enforced from `Content-Length` and while streaming
   (`413`). PDFs and supported image uploads are limited to 10 MB. Image formats include PNG, JPG/JPEG and TIFF. OCR is limited to 30 pages and 40 megapixels per image.
3. The file is streamed to a server-generated name, then validated: `%PDF-`
   signature, parseable, unencrypted, at least one page, at most 500 pages.
4. Any failure removes the partial file.
5. `/analyze-document` then extracts text and fields, validates them, runs
   the AI analysis, builds the report, and saves the analysis record.

PDF pages with fewer than 20 embedded text characters are processed using local Tesseract OCR when the OCR engine and English language data are available. PNG, JPG/JPEG and TIFF image uploads are also supported. OCR availability and confidence warnings are included in the analysis response.

Extraction reads labelled lines in the document text, for example
`Location: Karur, Tamil Nadu`, `Mineral: Limestone`, `Survey Date: 2026-03-14`,
`Borehole ID: BH-KR-001`, `Depth: 125 metres`, `Rock Type: ...`,
`Formation: ...`, `Latitude: ...`, `Longitude: ...`.

Validation reports missing key fields and out-of-range or malformed values
as warnings; the status is `Passed` or `Warnings Found`.

## 13. AI functionality

`ai_engine/ai_service.py` runs these rule-based modules on the extracted text:

- **Geological NLP** - normalisation, sentence splitting, keyword
  identification (minerals, rock types, processes, structures)
- **Entity recognition** - borehole IDs, depths, locations, formations, coordinates
- **Relationship extraction** - links between the recognised entities
- **Summary** - extractive summary of up to five sentences
- **Insights** - observations derived from keywords and entities

The result is stored with the analysis. If the AI step fails, the analysis
and report are still produced and the response says the AI analysis was unavailable.

## 14. Knowledge graph

The `knowledge_graph` part of the AI result (nodes such as Borehole,
Location, Depth, Formation, and relationships between them) is stored with
each analysis. The **Knowledge Graph** page renders the latest saved
analysis of the signed-in user as an interactive graph. It covers one
document at a time; there is no cross-document graph or graph database.

## 15. PDF report generation

Each analysis generates `geological_report_<id>.pdf` (ReportLab) in
`reports/generated/` containing the extracted details, validation status
and issues, and a summary. Reports are downloaded through
`GET /download-report/{report_id}`: the id must be 32 hex characters, and
non-administrators can only download their own reports. If the analysis
cannot be saved, the generated PDF is removed.

## 16. API documentation and access

With the backend running:

- Interactive docs (Swagger UI): http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI schema: http://127.0.0.1:8000/openapi.json

Use **Authorize** in Swagger UI with the token from `POST /auth/login`.
These pages are public in the current configuration; restrict or disable
them in a production deployment if the API shape should not be exposed.

| Method and path | Access |
|---|---|
| `GET /`, `GET /health` | public |
| `POST /auth/register`, `POST /auth/login` | public (login is throttled) |
| `GET /auth/me`, `PATCH /auth/me`, `POST /auth/change-password` | any signed-in user |
| `GET /auth/users`, `PATCH /auth/users/{id}/role`, `PATCH /auth/users/{id}/status` | administrator |
| `POST /upload-document`, `/extract-text`, `/analyze-document` | administrator, geologist |
| `GET /reports`, `GET /analysis/latest`, `GET /download-report/{id}` | any signed-in user (own data; administrators see all reports) |

## 17. Testing

```bash
pip install -r requirements-dev.txt
python -m pytest                     # the isolated suite in tests/
python -m pytest -v                  # verbose
python -m pytest tests/test_upload_auth.py tests/test_login_throttle_concurrency.py
cd frontend && npm run build         # frontend production build
```

The suite runs against a temporary database and temporary upload/report
folders (it aborts if the database path is not inside them), so it never
touches `geo_nexus.db`. `pytest.ini` collects only `tests/`. The
`test_*.py` scripts in the project root are older ad-hoc scripts that use
the real database; do not run them against production data.

Coverage areas: authentication and token validation, upload
authentication and validation, registration and roles, administrator
protection, login throttling including concurrency, database constraints and
migrations (on isolated databases), error handling, and start-up
configuration checks.

## 18. Security considerations

- Secrets live only in `.env`; start-up fails clearly if required keys are
  missing or weak. `.env`, databases and backups are git-ignored.
- Passwords are hashed with Argon2; hashes are upgraded transparently.
- JWTs require `exp`, `iat`, `sub` and a token version; revocation on
  password change or deactivation.
- Login is throttled per account and per IP (HMAC-hashed identifiers, no raw
  e-mail or IP stored). A successful login cannot erase failures that are
  still in flight. Responses are identical for existing and unknown accounts.
- Uploads are authenticated before the body is read, size-limited, validated
  as real PDFs, stored under server-generated names, and cleaned up on failure.
- CORS accepts only listed origins; wildcard is rejected.
- Errors never expose stack traces, SQL or file paths; validation errors do
  not echo submitted values.
- Security headers (`nosniff`, `X-Frame-Options`, `no-referrer`) are set; `/auth/*`
  responses are `no-store`.
- Serve the backend and frontend over HTTPS in production.

## 19. Known limitations

- OCR is limited to PDF pages with fewer than 20 embedded text characters; pages containing more text are not OCR'd, even if they also contain scanned images.
- OCR requires the local Tesseract executable and the configured language data. English is the default; handwriting and poor-quality scans may produce unreliable text.
- Extraction expects labelled `Field: value` lines; free-form documents will yield
  fewer fields.
- PDF parsing runs inside the async endpoints (a hostile PDF can occupy a worker).
- Only login is throttled; registration and change-password are not.
- `/docs` and `/openapi.json` are public.
- SQLite is suited to a single server instance, not horizontal scaling.
- The legacy `test_*.py` scripts in the project root are not part of the supported suite.

## Phase 2 progress

See [PHASE2_STATUS.md](PHASE2_STATUS.md) and [the Part 1 integration report](docs/PHASE2_PART1_INTEGRATION_REPORT.md) for the current implementation status, verification results, setup notes, and remaining Phase 2 work. This isolated working copy includes Phase 2 Parts 1, 2 and 3. Implementation and verification are complete; Phase 1 integration and final GitHub delivery remain separate steps.

## Phase 2 Part 2: OCR and image support

Upload PDF, PNG, JPG/JPEG or TIFF (10 MB max; up to 30 OCR pages; 40 megapixels per page).

**Setup (Windows PowerShell)**

```powershell
winget install -e --id UB-Mannheim.TesseractOCR
pip install -r requirements-dev.txt
$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
python -m pytest
```

`TESSERACT_CMD` can specify the Tesseract executable when it is not available through PATH. `OCR_LANG` (default `eng`) is read from the process environment or `.env`. The default language-data directory is the project's `tessdata` folder, which must contain `eng.traineddata` for English OCR.

- PDF pages with fewer than 20 characters of embedded text are OCR'd.
- Responses include `ocr` (quality, mean confidence, per-page method); `/analyze-document` also saves it in `ai_analysis.ocr`.
- Without Tesseract, images return 503; PDFs are still processed with a warning.

## Phase 2 Part 3: GEO Intelligence Assistant

Sign in and open **GEO Assistant** to ask questions, detect discrepancies and compare documents. Answers are quotations from your own analysed documents with file and page references. No API key is needed. Endpoints: `GET /geo/documents`, `POST /geo/ask`, `POST /geo/discrepancies`, `POST /geo/compare`. Details, test status and limitations: `docs/PHASE2_PART3_REPORT.md`.



### OCR language data download

The English OCR language model is not included in this repository. Download it from the official Tesseract tessdata_fast project:

```powershell
New-Item -ItemType Directory -Force "tessdata"
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata" -OutFile "tessdata/eng.traineddata"
```

The language data is distributed under Apache-2.0. See the official [tessdata_fast licence](https://github.com/tesseract-ocr/tessdata_fast/blob/main/LICENSE).
