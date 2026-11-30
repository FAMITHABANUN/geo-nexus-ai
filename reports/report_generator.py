
from datetime import datetime


def generate_geological_report(
    filename,
    geological_information,
    validation_issues
):

    report = {
        "report_title": "GEO NEXUS AI - Geological Analysis Report",

        "generated_on": datetime.now().strftime(
            "%d %B %Y, %I:%M %p"
        ),

        "document_name": filename,

        "geological_details": geological_information,

        "validation_status": (
            "Passed" if not validation_issues
            else "Warnings Found"
        ),

        "validation_issues": validation_issues,

        "summary": (
            "Geological document analysis completed successfully. "
            "Extracted information and validation results "
            "are included in this report."
        )
    }

    return report
