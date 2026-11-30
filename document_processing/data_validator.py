
import re


def validate_geological_information(information):

    validation_issues = []

    # Rule 1: Check for missing important information
    required_fields = [
        "location",
        "mineral",
        "survey_date",
        "borehole_id",
        "depth"
    ]

    for field in required_fields:

        if information.get(field) is None or not str(information.get(field)).strip():
            validation_issues.append(
                f"Missing information: {field}"
            )

    # Rule 2: Validate latitude and longitude
    coordinate_ranges = {
        "latitude": (-90, 90),
        "longitude": (-180, 180)
    }

    for field, valid_range in coordinate_ranges.items():

        value = information.get(field)

        if value is not None:

            try:
                coordinate = float(value)

                if not valid_range[0] <= coordinate <= valid_range[1]:
                    validation_issues.append(
                        f"Invalid {field}: value is outside the permitted range."
                    )

            except (ValueError, TypeError):
                validation_issues.append(
                    f"Invalid {field}: value must be numeric."
                )

    # Rule 3: Validate borehole depth
    depth = information.get("depth")

    if depth:

        depth_pattern = r"^\s*(\d+(?:\.\d+)?)\s*(m|metres?|meters?|ft|feet)\s*$"

        match = re.match(
            depth_pattern,
            str(depth),
            re.IGNORECASE
        )

        if not match:
            validation_issues.append(
                "Invalid depth: enter a positive number with a unit (m or ft)."
            )

        elif float(match.group(1)) <= 0:
            validation_issues.append(
                "Invalid depth: depth must be greater than zero."
            )

    return validation_issues
    # Rule 4: Validate borehole ID
    borehole_id = information.get("borehole_id")

    if borehole_id is not None:

        if not str(borehole_id).strip():

            validation_issues.append(
                "Invalid borehole ID: ID cannot be empty."
            )
