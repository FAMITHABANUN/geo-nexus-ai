
import re

MAX_INPUT_LENGTH = 2_000_000
MAX_FIELD_LENGTH = 500


def extract_geological_information(text):
    if not isinstance(text, str):
        raise ValueError("Input must be a text string.")

    if not text.strip():
        raise ValueError("No text was provided for extraction.")

    if len(text) > MAX_INPUT_LENGTH:
        raise ValueError("Document text exceeds the extraction limit.")

    information = {
        "location": None,
        "mineral": None,
        "survey_date": None,
        "borehole_id": None,
        "depth": None,
        "rock_type": None,
        "formation": None,
        "latitude": None,
        "longitude": None,
    }

    field_patterns = {
        "location": (
            r"^[ \t]*(?:Survey[ \t]+)?Location[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "mineral": (
            r"^[ \t]*Mineral[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "survey_date": (
            r"^[ \t]*Survey[ \t]+Date[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "borehole_id": (
            r"^[ \t]*Borehole[ \t]+ID[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "depth": (
            r"^[ \t]*Depth[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "rock_type": (
            r"^[ \t]*Rock[ \t]+Type[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "formation": (
            r"^[ \t]*Formation[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "latitude": (
            r"^[ \t]*Latitude[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
        "longitude": (
            r"^[ \t]*Longitude[ \t]*:"
            r"[ \t]*([^\r\n]*)"
        ),
    }

    for field, pattern in field_patterns.items():
        match = re.search(
            pattern,
            text,
            re.IGNORECASE | re.MULTILINE,
        )

        if match:
            value = match.group(1).strip()

            if value:
                information[field] = value[:MAX_FIELD_LENGTH]

    return information
