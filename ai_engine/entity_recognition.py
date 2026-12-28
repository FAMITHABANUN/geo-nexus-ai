
import re

from ai_engine.geological_nlp import normalize_geological_text


def extract_borehole_ids(text: str) -> list:
    """Identify borehole identifiers."""

    pattern = r"\b(?:BH|Borehole)\s*[-:]?\s*[A-Z]{1,5}[-_]?\d{1,6}\b"

    matches = re.findall(pattern, text, re.IGNORECASE)

    return list(dict.fromkeys(
        match.upper().replace(" ", "")
        for match in matches
    ))


def extract_depths(text: str) -> list:
    """Identify geological depth measurements."""

    pattern = (
        r"\b\d+(?:\.\d+)?\s*"
        r"(?:metres?|meters?|m|feet|ft|kilometres?|km)\b"
    )

    matches = re.findall(pattern, text, re.IGNORECASE)

    return list(dict.fromkeys(
        match.strip() for match in matches
    ))


def extract_coordinates(text: str) -> dict:
    """Identify latitude and longitude values."""

    coordinates = {
        "latitude": None,
        "longitude": None
    }

    patterns = {
        "latitude": r"\bLatitude\s*[:=]\s*(-?\d+(?:\.\d+)?)",
        "longitude": r"\bLongitude\s*[:=]\s*(-?\d+(?:\.\d+)?)"
    }

    for field, pattern in patterns.items():

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            coordinates[field] = match.group(1)

    return coordinates


def extract_locations(text: str) -> list:
    """Identify explicitly labelled locations."""

    pattern = r"\bLocation\s*[:=]\s*([^\n.;]+)"

    matches = re.findall(pattern, text, re.IGNORECASE)

    return list(dict.fromkeys(
        match.strip() for match in matches
    ))


def extract_formations(text: str) -> list:
    """Identify geological formation names without crossing lines."""

    pattern = (
        r"\b([A-Z][A-Za-z-]*"
        r"(?:[ \t]+[A-Z][A-Za-z-]*){0,3}"
        r"[ \t]+Formation)\b"
    )

    matches = re.findall(pattern, text)

    return list(dict.fromkeys(matches))


def recognize_entities(text: str) -> dict:
    """Recognize geological entities from document text."""

    cleaned_text = normalize_geological_text(text)

    return {
        "borehole_ids": extract_borehole_ids(cleaned_text),
        "depths": extract_depths(cleaned_text),
        "locations": extract_locations(cleaned_text),
        "formations": extract_formations(cleaned_text),
        "coordinates": extract_coordinates(cleaned_text)
    }
