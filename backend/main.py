
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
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

    # Validate report ID
    if len(report_id) != 32 or not report_id.isalnum():
        raise HTTPException(
            status_code=400,
            detail="Invalid report ID."
        )

    # Locate the requested report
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

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF documents are allowed."
        )

    safe_filename = Path(file.filename or "document.pdf").name

    if not safe_filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file."
        )

    file_path = UPLOAD_DIR / safe_filename

    if file_path.exists():
        raise HTTPException(
            status_code=409,
            detail="A file with this name already exists."
        )

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

    finally:
        await file.close()

    return {
        "message": "Document uploaded successfully!",
        "filename": safe_filename,
        "status": "Stored successfully"
    }


# PDF text extraction endpoint
@app.post("/extract-text")
async def extract_pdf_text(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    temp_path = UPLOAD_DIR / Path(file.filename).name

    try:
        with temp_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        extracted_text = extract_text_from_pdf(temp_path)

        return {
            "filename": file.filename,
            "extracted_text": extracted_text,
            "message": "PDF text extracted successfully!"
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"PDF processing failed: {str(error)}"
        )

    finally:
        await file.close()


# Complete geological document analysis endpoint
@app.post("/analyze-document")
async def analyze_document(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    # Use a safe filename
    safe_filename = Path(file.filename).name
    temp_path = UPLOAD_DIR / safe_filename

    try:
        # Step 1: Save uploaded PDF
        with temp_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Step 2: Extract text from PDF
        extracted_text = extract_text_from_pdf(temp_path)

        # Step 3: Extract geological information
        geological_info = extract_geological_information(
            extracted_text
        )

        # Step 4: Validate geological information
        validation_issues = validate_geological_information(
            geological_info
        )

        # Step 5: Generate structured geological report
        generated_report = generate_geological_report(
            safe_filename,
            geological_info,
            validation_issues
        )

        # Step 6: Generate a unique PDF report
        pdf_path = Path(
            generate_pdf_report(generated_report)
        )

        # Step 7: Extract the unique report ID
        report_id = pdf_path.stem.replace(
            "geological_report_",
            "",
            1
        )

        # Step 8: Return complete analysis results
        return {
            "filename": safe_filename,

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

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document analysis failed: {str(error)}"
        )

    finally:
        await file.close()
