
from reports.report_generator import generate_geological_report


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


# Generate report
report = generate_geological_report(
    "geological_advanced_sample.txt.pdf",
    geological_information,
    validation_issues
)


# Display generated report
print("\n========== GEO NEXUS AI REPORT ==========\n")

print("Report Title:", report["report_title"])
print("Generated On:", report["generated_on"])
print("Document:", report["document_name"])

print("\n--- GEOLOGICAL DETAILS ---")

for field, value in report["geological_details"].items():
    print(f"{field}: {value}")

print("\nValidation Status:", report["validation_status"])

print("\nValidation Issues:")

if report["validation_issues"]:
    for issue in report["validation_issues"]:
        print("-", issue)
else:
    print("No validation issues found.")

print("\nSummary:", report["summary"])

print("\n========== REPORT GENERATION COMPLETED ==========")
