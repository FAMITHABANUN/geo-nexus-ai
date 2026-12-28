
import logging
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from pathlib import Path
from uuid import uuid4

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from document_processing.pdf_reader import extract_text_from_pdf
from document_processing.ocr import (
    IMAGE_FORMATS,
    OcrUnavailableError,
    extract_image_document,
    extract_pdf_document,
)
from document_processing.information_extractor import extract_geological_information
from document_processing.data_validator import validate_geological_information

from ai_engine.ai_service import analyze_geological_document_with_ai

from reports.report_generator import generate_geological_report
from reports.pdf_report_generator import generate_pdf_report

from backend.auth import models
from backend.auth.config import (
    CORS_ORIGINS,
    REPORT_DIR_OVERRIDE,
    UPLOAD_DIR_OVERRIDE,
)
from backend.auth.models import AnalysisRecord
from backend.geo_routes import router as geo_router
from backend.models import DocumentPage, ExtractedFact
from backend.services.advanced_facts import (
    persist_extracted_facts,
    serialize_extracted_fact,
)
from document_processing.advanced_extractor import (
    extract_advanced_geological_facts,
    summarize_extracted_facts,
)
from backend.auth.database import engine, get_db
from backend.auth.db_migrations import apply_migrations
from backend.auth.routes import router as auth_router
from backend.errors import ErrorBoundaryMiddleware, install_error_handlers
from backend.upload_security import (
    ALLOWED_EXTENSIONS,
    UNSUPPORTED_TYPE_MESSAGE,
    UploadLimitMiddleware,
    get_safe_filename,
    remove_stale_temp_files,
    save_upload_file,
)

from backend.auth.permissions import (
    ADMIN_AND_GEOLOGIST,
    ALL_AUTHENTICATED_USERS
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("geo_nexus.main")


# Directory configuration
BASE_DIR = Path(__file__).resolve().parents[1]

UPLOAD_DIR = (
    Path(UPLOAD_DIR_OVERRIDE).resolve()
    if UPLOAD_DIR_OVERRIDE
    else BASE_DIR / "datasets" / "uploads"
)
REPORT_DIR = (
    Path(REPORT_DIR_OVERRIDE).resolve()
    if REPORT_DIR_OVERRIDE
    else BASE_DIR / "reports" / "generated"
)

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")


# Safely initialize and update the existing database
@asynccontextmanager
async def lifespan(app: FastAPI):

    # Additive and idempotent: never drops or rewrites existing data.
    for action in apply_migrations(engine):
        logger.info("Database migration: %s", action)

    remove_stale_temp_files(UPLOAD_DIR)

    yield


# Create the GEO NEXUS AI application
app = FastAPI(
    title="GEO NEXUS AI",
    description="Intelligent Geological Document Analysis System",
    version="1.0.0",
    lifespan=lifespan
)


install_error_handlers(app)

# Middleware order: the last one added is the outermost. CORS must wrap
# everything so even error and 413 responses carry CORS headers.
app.add_middleware(ErrorBoundaryMiddleware)
app.add_middleware(UploadLimitMiddleware)

# Restrict browser communication to the configured frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PATCH",
        "PUT",
        "DELETE"
    ],
    allow_headers=[
        "Authorization",
        "Content-Type"
    ],
)


app.include_router(auth_router)
app.include_router(geo_router)


# Welcome endpoint
@app.get("/")
def home():

    return {
        "message": "Welcome to GEO NEXUS AI!",
        "status": "Backend is running successfully"
    }


# Health-check endpoint
@app.get("/health")
def health_check():

    return {
        "project": "GEO NEXUS AI",
        "status": "Healthy",
        "modules": {
            "frontend": "CORS configured; browser connectivity not verified",
            "backend": "Running",
            "authentication": "Running",
            "document_processing": "Implemented",
            "ai_engine": "Integrated into the document analysis workflow",
            "knowledge_graph": "AI-generated graph data available through saved analysis",
            "report_generation": "Implemented"
        }
    }


# Retrieve report history
@app.get("/reports")
def get_reports(
    current_user=Depends(ALL_AUTHENTICATED_USERS),
    db: Session = Depends(get_db)
):

    query = db.query(AnalysisRecord)

    if current_user.role != models.UserRole.ADMINISTRATOR:

        query = query.filter(
            AnalysisRecord.user_id == current_user.id
        )

    records = (
        query
        .order_by(
            AnalysisRecord.created_at.desc(),
            AnalysisRecord.id.desc()
        )
        .all()
    )

    reports = []

    for record in records:

        reports.append({
            "id": record.id,
            "filename": record.filename,
            "report_id": record.report_id,
            "validation_status": record.validation_status,
            "validation_issues": record.validation_issues,
            "geological_information": record.geological_information,
            "ai_analysis": record.ai_analysis,
            "created_at": record.created_at,
            "report_download_url": (
                f"/download-report/{record.report_id}"
            )
        })

    return {
        "total": len(reports),
        "reports": reports,
        "message": "Report history retrieved successfully."
    }


# Secure PDF report download
@app.get("/download-report/{report_id}")
def download_report(
    report_id: str,
    current_user=Depends(ALL_AUTHENTICATED_USERS),
    db: Session = Depends(get_db)
):

    if not REPORT_ID_PATTERN.fullmatch(report_id):

        raise HTTPException(
            status_code=400,
            detail="Invalid report ID."
        )

    record = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.report_id == report_id)
        .first()
    )

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="Requested report was not found."
        )

    if (
        current_user.role != models.UserRole.ADMINISTRATOR
        and record.user_id != current_user.id
    ):

        raise HTTPException(
            status_code=403,
            detail="You do not have permission to download this report."
        )

    pdf_path = REPORT_DIR / f"geological_report_{report_id}.pdf"

    if not pdf_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Requested PDF report file was not found."
        )

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"GEO_NEXUS_AI_Report_{report_id}.pdf"
    )


# Retrieve the latest saved analysis, including AI results
@app.get("/analysis/{analysis_id}/facts")
def get_analysis_facts(
    analysis_id: int,
    current_user=Depends(ALL_AUTHENTICATED_USERS),
    db: Session = Depends(get_db),
):
    """Return Phase 2 facts for an analysis the caller may access."""
    record = db.query(AnalysisRecord).filter(
        AnalysisRecord.id == analysis_id
    ).first()

    if record is None:
        raise HTTPException(status_code=404, detail="Analysis was not found.")

    if (
        current_user.role != models.UserRole.ADMINISTRATOR
        and record.user_id != current_user.id
    ):
        raise HTTPException(status_code=404, detail="Analysis was not found.")

    facts = (
        db.query(ExtractedFact)
        .filter(ExtractedFact.analysis_id == analysis_id)
        .order_by(ExtractedFact.id.asc())
        .all()
    )
    items = [serialize_extracted_fact(fact) for fact in facts]
    return {"analysis_id": analysis_id, **summarize_extracted_facts(items), "items": items}


@app.get("/analysis/latest")
def get_latest_analysis(
    current_user=Depends(ALL_AUTHENTICATED_USERS),
    db: Session = Depends(get_db)
):

    record = (
        db.query(AnalysisRecord)
        .filter(AnalysisRecord.user_id == current_user.id)
        .order_by(
            AnalysisRecord.created_at.desc(),
            AnalysisRecord.id.desc()
        )
        .first()
    )

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="No saved analysis was found for this account."
        )

    return {
        "filename": record.filename,
        "geological_information": record.geological_information,
        "validation_status": record.validation_status,
        "validation_issues": record.validation_issues,
        "ai_analysis": record.ai_analysis,
        "report_id": record.report_id,
        "report_download_url": f"/download-report/{record.report_id}",
        "created_at": record.created_at,
        "message": "Latest saved geological analysis retrieved successfully."
    }


async def _require_supported_type(file: UploadFile, filename: str) -> str:
    suffix = Path(filename).suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        await file.close()
        raise HTTPException(status_code=400, detail=UNSUPPORTED_TYPE_MESSAGE)

    return suffix


def _read_document(path: Path) -> dict:
    """Text, per-page detail and OCR quality for a validated PDF or image."""

    try:
        if path.suffix in IMAGE_FORMATS:
            return extract_image_document(path)

        return extract_pdf_document(path, _extract_text_or_422(path))

    except OcrUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


# Upload geological document
@app.post("/upload-document")
async def upload_document(
    file: UploadFile = File(...),
    current_user=Depends(ADMIN_AND_GEOLOGIST)
):

    original_filename = get_safe_filename(file.filename)

    suffix = await _require_supported_type(file, original_filename)

    stored_filename = f"{uuid4().hex}{suffix}"
    file_path = UPLOAD_DIR / stored_filename

    try:
        file_size = await save_upload_file(file, file_path)

        return {
            "message": "Document uploaded and validated successfully!",
            "filename": original_filename,
            "stored_filename": stored_filename,
            "file_size_bytes": file_size,
            "status": "Stored successfully"
        }

    finally:
        await file.close()


def _extract_text_or_422(pdf_path: Path) -> str:
    """Run text extraction, mapping parser failures to a clean 422."""

    try:
        return extract_text_from_pdf(pdf_path)

    except ValueError as error:
        # Messages raised by the PDF reader are static and safe to show.
        raise HTTPException(status_code=422, detail=str(error))


# Extract text from PDF
@app.post("/extract-text")
async def extract_pdf_text(
    file: UploadFile = File(...),
    current_user=Depends(ADMIN_AND_GEOLOGIST)
):

    original_filename = get_safe_filename(file.filename)

    suffix = await _require_supported_type(file, original_filename)

    temp_path = UPLOAD_DIR / f"processing_{uuid4().hex}{suffix}"

    try:
        await save_upload_file(file, temp_path)

        document = await run_in_threadpool(_read_document, temp_path)

        return {
            "filename": original_filename,
            "extracted_text": document["text"],
            "ocr": document["ocr"],
            "message": (
                "Image text extracted successfully!"
                if suffix in IMAGE_FORMATS
                else "PDF text extracted successfully!"
            )
        }

    finally:
        temp_path.unlink(missing_ok=True)
        await file.close()


def _extract_page_facts(pages: list[dict]) -> list[dict]:
    """Run advanced extraction per page, discounting by OCR confidence."""

    facts = []

    for page in pages:
        if not page["text"].strip():
            continue

        for fact in extract_advanced_geological_facts(
            page["text"], page_number=page["page_number"]
        ):
            if page["method"] == "ocr" and fact.get("confidence") is not None:
                weight = (page["confidence"] or 0) / 100
                fact["confidence"] = round(fact["confidence"] * weight, 2)
            facts.append(fact)

    return facts


# Complete geological document analysis
@app.post("/analyze-document")
async def analyze_document(
    file: UploadFile = File(...),
    current_user=Depends(ADMIN_AND_GEOLOGIST),
    db: Session = Depends(get_db)
):

    original_filename = get_safe_filename(file.filename)

    suffix = await _require_supported_type(file, original_filename)

    temp_path = UPLOAD_DIR / f"processing_{uuid4().hex}{suffix}"
    pdf_path = None
    record_saved = False

    try:
        await save_upload_file(file, temp_path)

        # Step 1: Extract text, using OCR where a page needs it
        document = await run_in_threadpool(_read_document, temp_path)
        extracted_text = document["text"]
        ocr_info = document["ocr"]

        # Step 2: Extract geological information
        try:
            geological_info = extract_geological_information(
                extracted_text
            )

        except ValueError:
            raise HTTPException(
                status_code=422,
                detail=(
                    "No readable text was found in this document, "
                    "even after OCR."
                )
            )

        # Phase 2: Extract evidence-grounded facts from the same PDF text.
        # This is additive: the Phase 1 geological_info payload is unchanged.
        try:
            advanced_facts = _extract_page_facts(document["pages"])
        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail="The document text could not be processed for advanced extraction."
            ) from error

        advanced_facts_summary = summarize_extracted_facts(advanced_facts)

        # Step 3: Validate extracted information
        validation_issues = [
            *validate_geological_information(geological_info),
            *ocr_info["warnings"],
        ]

        # Step 4: Run AI analysis
        try:

            ai_analysis = analyze_geological_document_with_ai(
                extracted_text
            )

        except Exception:

            logger.exception("AI analysis failed.")

            ai_analysis = {
                "success": False,
                "message": "AI analysis could not be completed.",
                "error": "An internal AI engine error occurred."
            }

        # Stored inside the existing JSON column, so no schema change.
        if isinstance(ai_analysis, dict):
            ai_analysis = {**ai_analysis, "ocr": ocr_info}

        # Step 5: Generate geological report
        generated_report = generate_geological_report(
            original_filename,
            geological_info,
            validation_issues
        )

        # Step 6: Generate downloadable PDF report
        pdf_path = Path(
            generate_pdf_report(generated_report, output_dir=REPORT_DIR)
        )

        report_prefix = "geological_report_"

        if (
            pdf_path.parent.resolve() != REPORT_DIR.resolve()
            or not pdf_path.name.startswith(report_prefix)
        ):
            raise RuntimeError("The generated report path is invalid.")

        report_id = pdf_path.stem[len(report_prefix):]

        if not REPORT_ID_PATTERN.fullmatch(report_id):
            raise RuntimeError("The generated report ID is invalid.")

        validation_status = (
            "Passed" if not validation_issues
            else "Warnings Found"
        )

        # Step 7: Save all analysis results in SQLite
        analysis_record = AnalysisRecord(
            user_id=current_user.id,
            filename=original_filename,
            report_id=report_id,
            geological_information=geological_info,
            validation_status=validation_status,
            validation_issues=validation_issues,
            ai_analysis=ai_analysis,
            created_at=datetime.now(timezone.utc)
        )

        try:

            db.add(analysis_record)
            db.flush()  # Obtain analysis_record.id without committing yet.
            saved_fact_rows = persist_extracted_facts(
                db, analysis_record.id, advanced_facts
            )
            # Page text is the assistant's evidence; same transaction.
            db.add_all(
                DocumentPage(
                    analysis_id=analysis_record.id,
                    page_number=page["page_number"],
                    text=page["text"],
                )
                for page in document["pages"]
                if page["text"].strip()
            )
            db.commit()  # Analysis and its facts are committed atomically.
            db.refresh(analysis_record)
            for fact_row in saved_fact_rows:
                db.refresh(fact_row)
            record_saved = True

        except (IntegrityError, SQLAlchemyError):

            db.rollback()
            logger.exception("Saving the analysis record failed.")

            raise HTTPException(
                status_code=500,
                detail="Analysis completed, but saving it to the database failed."
            )

        # Step 8: Return complete analysis
        ai_success = (
            isinstance(ai_analysis, dict)
            and ai_analysis.get("success") is True
        )

        return {
            "filename": original_filename,
            "geological_information": geological_info,
            "validation_status": validation_status,
            "validation_issues": validation_issues,
            "ai_analysis": ai_analysis,
            "ocr": ocr_info,
            "analysis_id": analysis_record.id,
            "advanced_facts": {
                **advanced_facts_summary,
                "items": [
                    serialize_extracted_fact(fact_row)
                    for fact_row in saved_fact_rows
                ],
            },
            "generated_report": generated_report,
            "report_id": report_id,
            "report_download_url": (
                f"/download-report/{report_id}"
            ),
            "message": (
                "Document analyzed, AI analysis completed, "
                "saved successfully, and unique PDF report generated!"
                if ai_success
                else
                "Document analyzed and report generated successfully. "
                "AI analysis was unavailable."
            )
        }

    finally:
        temp_path.unlink(missing_ok=True)

        # Never leave a generated report that has no database record.
        if pdf_path is not None and not record_saved:
            pdf_path.unlink(missing_ok=True)

        await file.close()
