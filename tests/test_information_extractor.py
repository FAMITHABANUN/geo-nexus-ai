
import pytest

from document_processing.information_extractor import (
    extract_geological_information,
)


def test_extracts_all_geological_fields():
    text = """\
GEOLOGICAL FIELD NOTE
Document ID: OCR-KR-003
Survey Location: Karur, Tamil Nadu
Survey Date: 17 December 2026
Borehole ID: BH-KR-003
Mineral: Quartz
Depth: 85 metres
Rock Type: Metamorphic Rock
Formation: Test Formation
Latitude: 10.9620
Longitude: 78.0790
"""

    expected = {
        "location": "Karur, Tamil Nadu",
        "mineral": "Quartz",
        "survey_date": "17 December 2026",
        "borehole_id": "BH-KR-003",
        "depth": "85 metres",
        "rock_type": "Metamorphic Rock",
        "formation": "Test Formation",
        "latitude": "10.9620",
        "longitude": "78.0790",
    }

    assert extract_geological_information(text) == expected


def test_supports_legacy_location_label():
    text = "Location: Karur, Tamil Nadu"

    result = extract_geological_information(text)

    assert result["location"] == "Karur, Tamil Nadu"


def test_empty_field_does_not_capture_next_label():
    text = """\
Location:
Mineral: Quartz
Depth: 85 metres
"""

    result = extract_geological_information(text)

    assert result["location"] is None
    assert result["mineral"] == "Quartz"
    assert result["depth"] == "85 metres"


def test_missing_fields_remain_none():
    result = extract_geological_information(
        "Location: Karur\nMineral: Quartz"
    )

    assert result["location"] == "Karur"
    assert result["mineral"] == "Quartz"
    assert result["survey_date"] is None
    assert result["borehole_id"] is None


def test_field_matching_is_case_insensitive():
    result = extract_geological_information(
        "survey location: Karur\nmineral: Quartz"
    )

    assert result["location"] == "Karur"
    assert result["mineral"] == "Quartz"


def test_rejects_non_string_input():
    with pytest.raises(ValueError):
        extract_geological_information(None)


def test_rejects_empty_input():
    with pytest.raises(ValueError):
        extract_geological_information("   ")


def test_rejects_oversized_input():
    with pytest.raises(ValueError):
        extract_geological_information("A" * 2_000_001)
