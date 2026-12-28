"""Regression tests for Phase 2 advanced geological extraction."""

import pytest

from document_processing.advanced_extractor import (
    _format_number,
    extract_advanced_geological_facts,
    summarize_extracted_facts,
)


def test_advanced_extractor_captures_evidence_and_normalizes_units():
    sample = """\
Location: Karur
Mineral: Gold
Gold grade: 2.5 g/t
Depth: 125 m
Resource: 1,200 tonnes
Borehole ID: BH-KR-001
Formation: Karur Formation
Rock Type: Limestone
Latitude: 10.9601
Longitude: 78.0766
"""
    facts = extract_advanced_geological_facts(sample, page_number=1)
    categories = {fact["category"] for fact in facts}

    assert {"mineral", "mineral_grade", "depth", "mineral_quantity",
            "borehole_id", "formation", "rock_type", "latitude",
            "longitude", "location"}.issubset(categories)
    assert not any(
        fact["category"] == "mineral" and fact["value"] == "limestone"
        for fact in facts
    )
    assert any(
        fact["category"] == "depth"
        and fact["normalized_value"] == "125"
        and fact["normalized_unit"] == "m"
        for fact in facts
    )
    assert all(fact["source_text"] for fact in facts)
    assert all(fact["page_number"] == 1 for fact in facts)
    assert all(0 <= fact["confidence"] <= 1 for fact in facts)

    summary = summarize_extracted_facts(facts)
    assert summary["total_facts"] == len(facts)
    assert summary["pending_review"] == len(facts)


def test_advanced_extractor_converts_feet_and_rejects_invalid_coordinates():
    facts = extract_advanced_geological_facts(
        "Depth: 100 ft\nLatitude: 120\nLongitude: 200"
    )
    depth = next(fact for fact in facts if fact["category"] == "depth")

    assert depth["normalized_value"] == "30.48"
    assert depth["normalized_unit"] == "m"
    assert not any(
        fact["category"] in {"latitude", "longitude"}
        for fact in facts
    )


def test_zero_normalization_is_not_lost():
    assert _format_number(0.0) == "0"


@pytest.mark.parametrize("value", [None, "", 123])
def test_advanced_extractor_rejects_invalid_input(value):
    with pytest.raises(ValueError):
        extract_advanced_geological_facts(value)


def test_advanced_extractor_rejects_invalid_page_number():
    with pytest.raises(ValueError):
        extract_advanced_geological_facts("Depth: 10 m", page_number=0)
