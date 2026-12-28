"""GEO Intelligence Assistant API (Phase 2 Part 3).

Ownership matches /analysis/{id}/facts: a user reaches only their own
analyses (administrators: any, when named explicitly). Another user's ID is
reported as 404 so that IDs cannot be probed.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ai_engine.geo_evidence import answer_question, compare_documents, detect_discrepancies
from backend.auth import models
from backend.auth.database import get_db
from backend.auth.models import AnalysisRecord
from backend.auth.permissions import ALL_AUTHENTICATED_USERS
from backend.models import DocumentPage, ExtractedFact
from backend.services.advanced_facts import serialize_extracted_fact

MAX_DOCUMENTS = 20
router = APIRouter(prefix="/geo", tags=["geo-intelligence"])


class Selection(BaseModel):
    analysis_ids: list[int] = Field(default_factory=list, max_length=MAX_DOCUMENTS)


class Question(Selection):
    question: str = Field(min_length=3, max_length=500)


def _load(ids: list[int], user, db: Session) -> list[dict]:
    """Authorised documents; with no IDs, the caller's own most recent ones."""
    query = db.query(AnalysisRecord)
    ids = list(dict.fromkeys(ids))
    if ids:
        query = query.filter(AnalysisRecord.id.in_(ids))
    if not ids or user.role != models.UserRole.ADMINISTRATOR:
        query = query.filter(AnalysisRecord.user_id == user.id)
    records = query.order_by(AnalysisRecord.id.desc()).limit(MAX_DOCUMENTS).all()
    if ids and len(records) != len(ids):
        raise HTTPException(status_code=404, detail="Analysis was not found.")

    documents = {r.id: {"id": r.id, "filename": r.filename, "pages": [], "facts": []} for r in records}
    if documents:
        for page in (db.query(DocumentPage).filter(DocumentPage.analysis_id.in_(documents))
                     .order_by(DocumentPage.page_number)):
            documents[page.analysis_id]["pages"].append(
                {"page_number": page.page_number, "text": page.text})
        for fact in (db.query(ExtractedFact).filter(ExtractedFact.analysis_id.in_(documents))
                     .order_by(ExtractedFact.id)):
            documents[fact.analysis_id]["facts"].append(serialize_extracted_fact(fact))
    return list(documents.values())


@router.get("/documents")
def list_documents(current_user=Depends(ALL_AUTHENTICATED_USERS), db: Session = Depends(get_db)):
    records = (db.query(AnalysisRecord.id, AnalysisRecord.filename)
               .filter(AnalysisRecord.user_id == current_user.id)
               .order_by(AnalysisRecord.id.desc()).all())
    return {"documents": [{"analysis_id": r.id, "filename": r.filename} for r in records]}


@router.post("/ask")
def ask(body: Question, current_user=Depends(ALL_AUTHENTICATED_USERS), db: Session = Depends(get_db)):
    documents = _load(body.analysis_ids, current_user, db)
    return {**answer_question(body.question, documents), "documents_searched": len(documents)}


@router.post("/discrepancies")
def discrepancies(body: Selection, current_user=Depends(ALL_AUTHENTICATED_USERS),
                  db: Session = Depends(get_db)):
    documents = _load(body.analysis_ids, current_user, db)
    found = detect_discrepancies(documents)
    return {"documents_checked": len(documents), "total": len(found), "discrepancies": found}


@router.post("/compare")
def compare(body: Selection, current_user=Depends(ALL_AUTHENTICATED_USERS),
            db: Session = Depends(get_db)):
    if len(set(body.analysis_ids)) < 2:
        raise HTTPException(status_code=400, detail="Select at least two documents to compare.")
    return compare_documents(_load(body.analysis_ids, current_user, db))
