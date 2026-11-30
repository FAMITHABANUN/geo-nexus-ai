
from fastapi import FastAPI
from document_processing.pdf_reader import extract_text_from_pdf
from document_processing.information_extractor import extract_geological_information
from document_processing.data_validator import validate_geological_information
# Create the GEO NEXUS AI application
app = FastAPI(
    title="GEO NEXUS AI",
    description="Intelligent Geological Document Analysis System",
    version="1.0.0"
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
            "report_generation": "Under development"
        }
    }

from fastapi import UploadFile, File, HTTPException
from pathlib import Path
import shutil

# Upload storage location
UPLOAD_DIR = Path("datasets/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Geological document upload endpoint
@app.post("/upload-document")
async def upload_document(file: UploadFile = File(...)):

    # Allow PDF files only
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF documents are allowed."
        )

    # Create a safe filename
    safe_filename = Path(file.filename or "document.pdf").name

    if not safe_filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file."
        )

    file_path = UPLOAD_DIR / safe_filename

    # Prevent overwriting an existing document
    if file_path.exists():
        raise HTTPException(
            status_code=409,
            detail="A file with this name already exists."
        )

    # Save the uploaded document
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
@app.post("/extract-text")
async def extract_pdf_text(file: UploadFile = File(...)):

    # Check whether the uploaded file is a PDF
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    # Temporarily save the uploaded PDF
    temp_path = UPLOAD_DIR / file.filename

    try:
        with temp_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Extract text from the PDF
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
@app.post("/analyze-document")
async def analyze_document(file: UploadFile = File(...)):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    temp_path = UPLOAD_DIR / file.filename

    try:
        with temp_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Read PDF text
        extracted_text = extract_text_from_pdf(temp_path)

        # Identify geological information
        geological_info = extract_geological_information(
            extracted_text
        )
        # Validate extracted geological information
        validation_issues = validate_geological_information(
             geological_info
        )

        return {
    "filename": file.filename,
    "geological_information": geological_info,
    "validation_status": (
        "Passed" if not validation_issues else "Warnings Found"
    ),
    "validation_issues": validation_issues,
    "message": "Document analyzed successfully!"
}

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document analysis failed: {str(error)}"
        )

    finally:
        await file.close()
