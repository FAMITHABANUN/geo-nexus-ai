import re


def extract_geological_information(text):

    information = {
        "location": None,
        "mineral": None,
        "survey_date": None
    }

    # Extract location
    location = re.search(
        r"Location:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if location:
        information["location"] = location.group(1).strip()

    # Extract mineral
    mineral = re.search(
        r"Mineral:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if mineral:
        information["mineral"] = mineral.group(1).strip()

    # Extract survey date
    survey_date = re.search(
        r"Survey Date:\s*(.+)",
        text,
        re.IGNORECASE
    )

    if survey_date:
        information["survey_date"] = survey_date.group(1).strip()

    return information