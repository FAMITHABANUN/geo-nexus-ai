# Phase 2 Part 2: OCR and Image Support

## Changes
- `document_processing/ocr.py` (new): scanned-page detection, OCR, image validation, confidence.
- `backend/upload_security.py`: PNG/JPEG/TIFF allowed; extension, signature and decode checks; size, pixel and frame limits.
- `backend/main.py`: the three upload endpoints accept images; OCR runs off the event loop; advanced facts are extracted per page with page numbers; fact confidence is scaled by OCR confidence; OCR warnings join validation issues.
- `frontend/src/App.jsx`: image selection and OCR quality panel.
- `requirements.txt`: pypdfium2, pytesseract, Pillow. README updated.
- No database schema change. Authentication and role checks are unchanged.

## Tested (Linux, Tesseract, English)
- `python -m unittest tests.test_ocr`: 6 passed (PNG, JPG, JPEG, TIF, TIFF, multi-page TIFF, mixed PDF, invalid images, missing engine, low confidence).
- `py_compile` on backend files and the OCR module: passed.

## NOT tested
FastAPI, SQLAlchemy and pytest were not installed and there was no network, so:
- The API was never started.
- The existing Phase 1 / Part 1 test suite was NOT run; regressions are not ruled out.
- `tests/test_ocr_api.py` (3 tests) was written but not run.
- The frontend was not built, linted or tried in a browser.
- Windows, and real field scans, were not tested (only clean generated images).

## Limitations
- A page with 20+ characters of embedded text is not OCR'd, even if it also contains a scanned image.
- English only by default; no deskew or denoise; handwriting is unreliable.
- OCR runs inside the request, so large scans are slow.
- Confidence measures legibility, not geological correctness.

## For Part 3 integration
Shared files changed: `backend/main.py`, `backend/upload_security.py`, `App.jsx`, `requirements.txt`, `README.md`.
