from pathlib import Path
from collections.abc import Mapping
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage
)


# GEO NEXUS AI premium report palette
NAVY = colors.HexColor("#171020")
PLUM = colors.HexColor("#241631")
PURPLE = colors.HexColor("#382447")
GOLD = colors.HexColor("#D6AD55")
LIGHT_GOLD = colors.HexColor("#F3D58A")
IVORY = colors.HexColor("#F4EBDD")
MUTED = colors.HexColor("#81758B")
BORDER = colors.HexColor("#E5DCEB")
PALE = colors.HexColor("#F8F5FA")
GREEN = colors.HexColor("#19734B")
PALE_GREEN = colors.HexColor("#E9F6EF")
RED = colors.HexColor("#A83232")
PALE_RED = colors.HexColor("#FCEEEE")


def _safe_text(value, fallback="Not Available"):
    """Convert untrusted values into safe display text."""
    if value is None:
        return fallback

    try:
        text = str(value)
    except Exception:
        return fallback

    return text if text.strip() else fallback


def _safe_paragraph(value, style, fallback="Not Available"):
    """Escape untrusted text before passing it to ReportLab."""
    text = _safe_text(value, fallback)
    escaped_text = escape(text).replace("\n", "<br/>")
    return Paragraph(escaped_text, style)


def generate_pdf_report(report_data, output_dir=None):

    if not isinstance(report_data, Mapping):
        raise ValueError("Report data must be a valid mapping.")

    if output_dir is None:
        BASE_DIR = Path(__file__).resolve().parents[1]
        output_dir = BASE_DIR / "reports" / "generated"

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    report_id = uuid4().hex
    filename = f"geological_report_{report_id}.pdf"
    pdf_path = output_dir / filename

    base_dir = Path(__file__).resolve().parents[1]
    logo_path = base_dir / "frontend" / "public" / "geo-nexus-logo.png"

    document = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.65 * inch,
        title="GEO NEXUS AI - Geological Analysis Report",
        author="GEO NEXUS AI"
    )

    styles = getSampleStyleSheet()

    brand_title = ParagraphStyle(
        "GeoBrandTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=21,
        leading=25,
        textColor=LIGHT_GOLD,
        alignment=TA_LEFT,
        spaceAfter=4
    )

    brand_subtitle = ParagraphStyle(
        "GeoBrandSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=12,
        textColor=IVORY,
        alignment=TA_LEFT,
        tracking=1
    )

    section_style = ParagraphStyle(
        "GeoSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=LIGHT_GOLD,
        spaceAfter=0
    )

    label_style = ParagraphStyle(
        "GeoLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=PURPLE,
        wordWrap="CJK"
    )

    value_style = ParagraphStyle(
        "GeoValue",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=NAVY,
        wordWrap="CJK"
    )

    table_header_style = ParagraphStyle(
        "GeoTableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=LIGHT_GOLD
    )

    body_style = ParagraphStyle(
        "GeoBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=15,
        textColor=NAVY,
        spaceAfter=2
    )

    small_style = ParagraphStyle(
        "GeoSmall",
        parent=styles["Normal"],
        fontSize=8,
        leading=12,
        textColor=MUTED
    )

    def section_heading(text):
        heading = Table(
            [[Paragraph(escape(text.upper()), section_style)]],
            colWidths=[document.width]
        )
        heading.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), PLUM),
            ("BOX", (0, 0), (-1, -1), 0.6, GOLD),
            ("LINEBEFORE", (0, 0), (0, -1), 3, GOLD),
            ("LEFTPADDING", (0, 0), (-1, -1), 11),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        return heading

    def draw_page_chrome(canvas, doc):
        canvas.saveState()

        # Slim premium top border
        canvas.setFillColor(PLUM)
        canvas.rect(
            0,
            A4[1] - 0.13 * inch,
            A4[0],
            0.13 * inch,
            fill=1,
            stroke=0
        )

        canvas.setFillColor(GOLD)
        canvas.rect(
            0,
            A4[1] - 0.13 * inch,
            0.12 * inch,
            0.13 * inch,
            fill=1,
            stroke=0
        )

        # Footer
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.7)
        canvas.line(
            0.65 * inch,
            0.48 * inch,
            A4[0] - 0.65 * inch,
            0.48 * inch
        )

        canvas.setFont("Helvetica-Bold", 7)
        canvas.setFillColor(PURPLE)
        canvas.drawString(
            0.65 * inch,
            0.31 * inch,
            "GEO NEXUS AI"
        )

        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTED)
        canvas.drawCentredString(
            A4[0] / 2,
            0.31 * inch,
            "GEOLOGICAL INTELLIGENCE REPORT"
        )

        canvas.drawRightString(
            A4[0] - 0.65 * inch,
            0.31 * inch,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    story = []

    # Branded report header
    if logo_path.is_file():
        try:
            logo = RLImage(
                str(logo_path),
                width=0.78 * inch,
                height=0.78 * inch,
                kind="proportional"
            )
        except Exception:
            logo = Paragraph(
                "<b>GEO</b>",
                ParagraphStyle(
                    "LogoFallback",
                    parent=styles["Normal"],
                    fontSize=18,
                    textColor=LIGHT_GOLD
                )
            )
    else:
        logo = Paragraph(
            "<b>GEO</b>",
            ParagraphStyle(
                "LogoFallback",
                parent=styles["Normal"],
                fontSize=18,
                textColor=LIGHT_GOLD
            )
        )

    brand_text = [
        Paragraph("GEO NEXUS AI", brand_title),
        Paragraph(
            "GEOLOGICAL INTELLIGENCE  |  ANALYSIS REPORT",
            brand_subtitle
        ),
        Spacer(1, 6),
        Paragraph(
            "Intelligence Beyond Documents",
            ParagraphStyle(
                "GeoTagline",
                parent=styles["Normal"],
                fontSize=8,
                textColor=LIGHT_GOLD
            )
        )
    ]

    header = Table(
        [[logo, brand_text]],
        colWidths=[1.0 * inch, document.width - 1.0 * inch]
    )

    header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PLUM),
        ("BOX", (0, 0), (-1, -1), 1, GOLD),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 13),
        ("RIGHTPADDING", (0, 0), (-1, -1), 13),
        ("TOPPADDING", (0, 0), (-1, -1), 13),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
    ]))

    story.append(header)
    story.append(Spacer(1, 17))

    # Report information
    story.append(section_heading("Report Information"))
    story.append(Spacer(1, 8))

    report_info = [
        ("Report ID", report_id),
        ("Generated On", report_data.get("generated_on")),
        ("Document Name", report_data.get("document_name")),
        ("Validation Status", report_data.get("validation_status"))
    ]

    info_data = []

    for label, value in report_info:
        info_data.append([
            _safe_paragraph(label, label_style),
            _safe_paragraph(value, value_style)
        ])

    info_table = Table(
        info_data,
        colWidths=[1.65 * inch, document.width - 1.65 * inch]
    )

    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), PALE),
        ("BACKGROUND", (1, 0), (1, -1), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 2, GOLD),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))

    story.append(info_table)
    story.append(Spacer(1, 17))

    # Geological details
    story.append(section_heading("Geological Details"))
    story.append(Spacer(1, 8))

    geological_details = report_data.get("geological_details", {})

    if not isinstance(geological_details, Mapping):
        geological_details = {}

    details_data = [[
        Paragraph("FIELD", table_header_style),
        Paragraph("EXTRACTED VALUE", table_header_style)
    ]]

    for field, value in geological_details.items():
        field_name = _safe_text(
            field,
            "Unknown Field"
        ).replace("_", " ").title()

        details_data.append([
            _safe_paragraph(field_name, label_style),
            _safe_paragraph(value, value_style)
        ])

    details_table = Table(
        details_data,
        colWidths=[1.65 * inch, document.width - 1.65 * inch],
        repeatRows=1
    )

    detail_style = [
        ("BACKGROUND", (0, 0), (-1, 0), PURPLE),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]

    for row in range(1, len(details_data)):
        background = PALE if row % 2 else colors.white
        detail_style.append(
            ("BACKGROUND", (0, row), (-1, row), background)
        )

    details_table.setStyle(TableStyle(detail_style))

    story.append(details_table)
    story.append(Spacer(1, 17))

    # Validation results
    story.append(section_heading("Validation Results"))
    story.append(Spacer(1, 8))

    issues = report_data.get("validation_issues", [])

    if isinstance(issues, (str, bytes)):
        issues = [issues]
    elif not isinstance(issues, (list, tuple)):
        issues = []

    validation_status = _safe_text(
        report_data.get("validation_status"),
        "Not Available"
    )

    status_lower = validation_status.lower()

    if status_lower in ("passed", "pass", "success", "successful"):
        status_color = GREEN
        status_background = PALE_GREEN
    elif status_lower in ("failed", "failure", "error"):
        status_color = RED
        status_background = PALE_RED
    else:
        status_color = PURPLE
        status_background = PALE

    status_card = Table(
        [[
            Paragraph(
                "<b>VALIDATION STATUS</b>",
                ParagraphStyle(
                    "ValidationLabel",
                    parent=styles["Normal"],
                    fontSize=8,
                    textColor=MUTED
                )
            ),
            Paragraph(
                f"<b>{escape(validation_status)}</b>",
                ParagraphStyle(
                    "ValidationValue",
                    parent=styles["Normal"],
                    fontSize=10,
                    textColor=status_color,
                    alignment=TA_CENTER
                )
            )
        ]],
        colWidths=[
            document.width * 0.55,
            document.width * 0.45
        ]
    )

    status_card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), status_background),
        ("BOX", (0, 0), (-1, -1), 0.8, status_color),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))

    story.append(status_card)
    story.append(Spacer(1, 8))

    if issues:
        issue_rows = []

        for issue in issues:
            issue_rows.append([
                _safe_paragraph(
                    f"• {_safe_text(issue)}",
                    body_style
                )
            ])

        issue_table = Table(
            issue_rows,
            colWidths=[document.width]
        )

        issue_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), PALE_RED),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("LEFTPADDING", (0, 0), (-1, -1), 11),
            ("RIGHTPADDING", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))

        story.append(issue_table)
    else:
        success_message = Table(
            [[
                Paragraph(
                    "<b>No validation issues found.</b>",
                    ParagraphStyle(
                        "ValidationSuccess",
                        parent=styles["Normal"],
                        fontSize=9,
                        textColor=GREEN
                    )
                )
            ]],
            colWidths=[document.width]
        )

        success_message.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), PALE_GREEN),
            ("BOX", (0, 0), (-1, -1), 0.6, GREEN),
            ("LEFTPADDING", (0, 0), (-1, -1), 11),
            ("RIGHTPADDING", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))

        story.append(success_message)

    story.append(Spacer(1, 17))

    # Analysis summary
    story.append(section_heading("Analysis Summary"))
    story.append(Spacer(1, 8))

    summary = Table(
        [[_safe_paragraph(report_data.get("summary"), body_style)]],
        colWidths=[document.width]
    )

    summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 3, GOLD),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 13),
        ("RIGHTPADDING", (0, 0), (-1, -1), 13),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))

    story.append(summary)
    story.append(Spacer(1, 12))

    try:
        document.build(
            story,
            onFirstPage=draw_page_chrome,
            onLaterPages=draw_page_chrome
        )

    except Exception:
        pdf_path.unlink(missing_ok=True)
        raise

    return str(pdf_path)
