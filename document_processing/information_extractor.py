
import re


def extract_geological_information(text):

    information = {
        "location": None,
        "mineral": None,
        "survey_date": None,
        "borehole_id": None,
        "depth": None,
        "rock_type": None,
        "formation": None,
        "latitude": None,
        "longitude": None
    }

    field_patterns = {
        "location": r"Location:\s*(.+)",
        "mineral": r"Mineral:\s*(.+)",
        "survey_date": r"Survey Date:\s*(.+)",
        "borehole_id": r"Borehole ID:\s*(.+)",
        "depth": r"Depth:\s*(.+)",
        "rock_type": r"Rock Type:\s*(.+)",
        "formation": r"Formation:\s*(.+)",
        "latitude": r"Latitude:\s*(.+)",
        "longitude": r"Longitude:\s*(.+)"
    }

    for field, pattern in field_patterns.items():

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            information[field] = match.group(1).strip()

    return information
