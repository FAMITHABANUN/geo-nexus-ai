
from pathlib import Path
from uuid import uuid4

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


def generate_pdf_report(report_data):

    # Create output directory
    output_dir = Path("reports/generated")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate a unique report ID
    report_id = uuid4().hex

    # Generate a unique PDF filename
    filename = f"geological_report_{report_id}.pdf"
    pdf_path = output_dir / filename

    # Create PDF document
    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=18,
        textColor=colors.HexColor("#4527A0"),
        alignment=TA_CENTER,
        spaceAfter=18
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#4527A0"),
        spaceBefore=14,
        spaceAfter=8
    )

    story = []

    # Report title
    story.append(
        Paragraph(
            report_data["report_title"],
            title_style
        )
    )

    story.append(Spacer(1, 10))

    # Report information
    story.append(
        Paragraph("REPORT INFORMATION", heading_style)
    )

    report_info = [
        ["Report ID", report_id],
        ["Generated On", str(report_data["generated_on"])],
        ["Document Name", str(report_data["document_name"])],
        ["Validation Status", str(report_data["validation_status"])]
    ]

    info_table = Table(
        report_info,
        colWidths=[150, 330]
    )

    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EDE7F6")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP")
    ]))

    story.append(info_table)

    # Geological details
    story.append(
        Paragraph("GEOLOGICAL DETAILS", heading_style)
    )

    geological_details = [
        ["Field", "Extracted Value"]
    ]

    for field, value in report_data["geological_details"].items():

        geological_details.append([
            field.replace("_", " ").title(),
            str(value) if value is not None else "Not Available"
        ])

    details_table = Table(
        geological_details,
        colWidths=[150, 330],
        repeatRows=1
    )

    details_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4527A0")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP")
    ]))

    story.append(details_table)

    # Validation results
    story.append(
        Paragraph("VALIDATION RESULTS", heading_style)
    )

    issues = report_data["validation_issues"]

    if issues:
        for issue in issues:
            story.append(
                Paragraph(
                    f"• {issue}",
                    styles["BodyText"]
                )
            )
    else:
        story.append(
            Paragraph(
                "No validation issues found.",
                styles["BodyText"]
            )
        )

    # Analysis summary
    story.append(
        Paragraph("ANALYSIS SUMMARY", heading_style)
    )

    story.append(
        Paragraph(
            report_data["summary"],
            styles["BodyText"]
        )
    )

    # Build PDF
    document.build(story)

    return str(pdf_path)
