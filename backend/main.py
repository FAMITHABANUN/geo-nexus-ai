
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from uuid import uuid4
from pypdf import PdfReader
import shutil

from document_processing.pdf_reader import extract_text_from_pdf
from document_processing.information_extractor import extract_geological_information
from document_processing.data_validator import validate_geological_information

from reports.report_generator import generate_geological_report
from reports.pdf_report_generator import generate_pdf_report


# Create the GEO NEXUS AI application
app = FastAPI(
    title="GEO NEXUS AI",
    description="Intelligent Geological Document Analysis System",
    version="1.0.0"
)


# Directory configuration
UPLOAD_DIR = Path("datasets/uploads")
REPORT_DIR = Path("reports/generated")

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# Upload security configuration
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB
CHUNK_SIZE = 1024 * 1024  # 1 MB


# Generate a safe original filename
def get_safe_filename(filename):

    clean_filename = (filename or "document.pdf").replace("\\", "/")

    return Path(clean_filename).name


# Save and validate an uploaded PDF
async def save_upload_file(file: UploadFile, destination: Path):

    total_size = 0

    try:
        first_chunk = await file.read(CHUNK_SIZE)

        if not first_chunk:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        # Verify PDF signature within the first 1024 bytes
        if b"%PDF-" not in first_chunk[:1024]:
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file. PDF signature not found."
            )

        with destination.open("xb") as buffer:

            chunk = first_chunk

            while chunk:

                total_size += len(chunk)

                if total_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File too large. Maximum allowed size is 10 MB."
                    )

                buffer.write(chunk)

                chunk = await file.read(CHUNK_SIZE)

        # Verify that the uploaded file has a readable PDF structure
        reader = PdfReader(str(destination))

        if len(reader.pages) == 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file. The document contains no pages."
            )

    except HTTPException:
        destination.unlink(missing_ok=True)
        raise

    except Exception:
        destination.unlink(missing_ok=True)

        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid or readable PDF document."
        )


# Welcome endpoint
@app.get("/")
def home():

    return {
        "message": "Welcome to GEO NEXUS AI!",
        "status": "Backend is running successfully"
    }


# Project health-check endpoint
@app.get("/health")
def health_check():

    return {
        "project": "GEO NEXUS AI",
        "status": "Healthy",
        "modules": {
            "frontend": "Not connected yet",
            "backend": "Running",
            "document_processing": "Under development",
            "ai_engine": "Under development",
            "knowledge_graph": "Under development",
            "report_generation": "Running"
        }
    }


# Download a specific geological PDF report
@app.get("/download-report/{report_id}")
def download_report(report_id: str):

    if len(report_id) != 32 or not report_id.isalnum():
        raise HTTPException(
            status_code=400,
            detail="Invalid report ID."
        )

    pdf_path = REPORT_DIR / f"geological_report_{report_id}.pdf"

    if not pdf_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Requested PDF report was not found."
        )

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"GEO_NEXUS_AI_Report_{report_id}.pdf"
    )


# Geological document upload endpoint
@app.post("/upload-document")
async def upload_document(file: UploadFile = File(...)):

    original_filename = get_safe_filename(file.filename)

    if not original_filename.lower().endswith(".pdf"):
        await file.close()

        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file."
        )

    stored_filename = f"{uuid4().hex}.pdf"
    file_path = UPLOAD_DIR / stored_filename

    try:
        await save_upload_file(file, file_path)

        return {
            "message": "Document uploaded and validated successfully!",
            "filename": original_filename,
            "stored_filename": stored_filename,
            "file_size_bytes": file_path.stat().st_size,
            "status": "Stored successfully"
        }

    finally:
        await file.close()


# PDF text extraction endpoint
@app.post("/extract-text")
async def extract_pdf_text(file: UploadFile = File(...)):

    original_filename = get_safe_filename(file.filename)

    if not original_filename.lower().endswith(".pdf"):
        await file.close()

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    temp_path = UPLOAD_DIR / f"processing_{uuid4().hex}.pdf"

    try:
        await save_upload_file(file, temp_path)

        extracted_text = extract_text_from_pdf(temp_path)

        return {
            "filename": original_filename,
            "extracted_text": extracted_text,
            "message": "PDF text extracted successfully!"
        }

    finally:
        temp_path.unlink(missing_ok=True)
        await file.close()


# Complete geological document analysis endpoint
@app.post("/analyze-document")
async def analyze_document(file: UploadFile = File(...)):

    original_filename = get_safe_filename(file.filename)

    if not original_filename.lower().endswith(".pdf"):
        await file.close()

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    temp_path = UPLOAD_DIR / f"processing_{uuid4().hex}.pdf"

    try:
        await save_upload_file(file, temp_path)

        extracted_text = extract_text_from_pdf(temp_path)

        geological_info = extract_geological_information(
            extracted_text
        )

        validation_issues = validate_geological_information(
            geological_info
        )

        generated_report = generate_geological_report(
            original_filename,
            geological_info,
            validation_issues
        )

        pdf_path = Path(
            generate_pdf_report(generated_report)
        )

        report_id = pdf_path.stem.replace(
            "geological_report_",
            "",
            1
        )

        return {
            "filename": original_filename,
            "geological_information": geological_info,
            "validation_status": (
                "Passed" if not validation_issues
                else "Warnings Found"
            ),
            "validation_issues": validation_issues,
            "generated_report": generated_report,
            "report_id": report_id,
            "report_pdf": str(pdf_path),
            "report_download_url": (
                f"/download-report/{report_id}"
            ),
            "message": (
                "Document analyzed and unique PDF report "
                "generated successfully!"
            )
        }

    finally:
        temp_path.unlink(missing_ok=True)
        await file.close()
