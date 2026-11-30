
from reports.report_generator import generate_geological_report
from reports.pdf_report_generator import generate_pdf_report


# Sample geological information
geological_information = {
    "location": "Karur, Tamil Nadu",
    "mineral": "Limestone",
    "survey_date": "15 November 2026",
    "borehole_id": "BH-KR-001",
    "depth": "125 metres",
    "rock_type": "Sedimentary Rock",
    "formation": "Karur Formation",
    "latitude": "10.9601",
    "longitude": "78.0766"
}


# Sample validation results
validation_issues = []


# Generate structured report
report = generate_geological_report(
    "geological_advanced_sample.txt.pdf",
    geological_information,
    validation_issues
)


# Generate PDF report
pdf_path = generate_pdf_report(report)


print("\n========== PDF REPORT TEST ==========")
print("PDF generated successfully!")
print("File location:", pdf_path)
print("=====================================")
