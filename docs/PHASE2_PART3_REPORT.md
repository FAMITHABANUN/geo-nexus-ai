# Phase 2 Part 3: GEO Intelligence Assistant and Advanced Analysis

Base: the supplied Phase 2 Part 2 project (it already contains Part 1), so this ZIP has Parts 1, 2 and 3.

## What was added
- **Assistant** (`POST /geo/ask`): extractive retrieval. Returns up to 8 quoted evidence lines with filename, page and analysis ID, or says no evidence was found. It does not write free-form prose.
- **Discrepancies** (`POST /geo/discrepancies`): depth/thickness/interval, latitude, longitude, location and formation conflicts, within and across documents, matched by borehole ID. Unit-normalised. Values that cannot be attributed to one borehole are skipped.
- **Comparison** (`POST /geo/compare`): 2-20 documents, per-category shared and unique values with evidence.
- **Documents list** (`GET /geo/documents`).
- **Frontend**: "GEO Assistant" page (`frontend/src/GeoAssistant.jsx`).
- **Database**: new additive table `document_pages`, created automatically at start-up. No existing table is altered.

## Files
New: `ai_engine/geo_evidence.py`, `backend/geo_routes.py`, `backend/models/document_page.py`, `frontend/src/GeoAssistant.jsx`, `tests/test_geo_engine.py`, `tests/test_geo_api.py`.
Changed: `backend/main.py`, `backend/models/__init__.py`, `backend/auth/db_migrations.py`, `frontend/src/App.jsx`, `README.md`.

## Security and ownership
All endpoints require a valid login. Users reach only their own analyses; another user's ID returns 404. Administrators may name any analysis ID; with no IDs they get only their own. Rejected facts are ignored. Note: full page text is now stored in the database for new analyses, so protect and back up the database accordingly. It is deleted with its analysis record.

## Dependencies and API keys
No new packages and **no external API keys**. Part 2 OCR still needs the Tesseract program.

## Test results (only what was actually run)
| Check | Result |
|---|---|
| `tests/test_geo_engine.py` (assistant, discrepancies, comparison) | 12/12 passed |
| `tests/test_ocr.py` (Part 2 regression) | 6/6 passed |
| `tests/test_advanced_extraction.py` functions, called directly with a stand-in for `pytest` (not a real pytest run) | 7/7 cases passed |
| Python syntax parse of all files | passed |
| JSX syntax check of `App.jsx`, `GeoAssistant.jsx` | 0 errors |

**NOT run:** `tests/test_geo_api.py`, the rest of the existing pytest suite (auth, RBAC, uploads, database, rate limit, OCR API), the frontend build/lint, and any browser test. The build environment had no FastAPI, SQLAlchemy or pytest and no network. The new API routes and database changes are therefore **unverified at runtime**.

## Run these before relying on it
```powershell
pip install -r requirements-dev.txt
python -m pytest
cd frontend; npm install; npm run build; npm run lint
```
Back up `geo_nexus.db` before the first start.

## Limitations
- Keyword and fact matching, not semantic understanding: rephrased or unusual questions may return "no evidence".
- Analyses saved before Part 3 have no page text; only their extracted fact lines are searchable. Re-upload for full coverage. Phase 1 records without facts are not searched.
- "No conflicts detected" does not mean the documents are correct. Extraction is rule-based and OCR errors propagate.

## Merging with a different Part 2
If your final Part 2 differs from the supplied one, merge only the files listed above (the edits to shared files are small).
