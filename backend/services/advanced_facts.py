"""Persistence helpers for evidence-grounded Phase 2 geological facts."""

from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy.orm import Session

from backend.models import ExtractedFact


FACT_FIELDS = (
    "category",
    "value",
    "original_unit",
    "normalized_value",
    "normalized_unit",
    "source_text",
    "page_number",
    "confidence",
    "status",
)


def persist_extracted_facts(
    db: Session,
    analysis_id: int,
    facts: Iterable[dict[str, Any]],
) -> list[ExtractedFact]:
    """Add facts to the current transaction; the caller commits/rolls back.

    Input is deliberately allow-listed rather than unpacked into the ORM
    constructor, so unexpected extractor keys cannot become DB attributes.
    """
    rows: list[ExtractedFact] = []
    for fact in facts:
        row_data = {key: fact.get(key) for key in FACT_FIELDS}
        row_data["analysis_id"] = analysis_id
        rows.append(ExtractedFact(**row_data))

    if rows:
        db.add_all(rows)
    return rows


def serialize_extracted_fact(fact: ExtractedFact) -> dict[str, Any]:
    """Serialize a fact without exposing internal ORM state."""
    return {
        "id": fact.id,
        "analysis_id": fact.analysis_id,
        "category": fact.category,
        "value": fact.value,
        "original_unit": fact.original_unit,
        "normalized_value": fact.normalized_value,
        "normalized_unit": fact.normalized_unit,
        "source_text": fact.source_text,
        "page_number": fact.page_number,
        "confidence": fact.confidence,
        "status": fact.status,
        "created_at": fact.created_at.isoformat() if fact.created_at else None,
    }
