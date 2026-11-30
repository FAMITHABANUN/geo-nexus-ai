
from document_processing.data_validator import validate_geological_information


# Test Case 1: All information is valid
valid_data = {
    "location": "Karur, Tamil Nadu",
    "mineral": "Limestone",
    "survey_date": "15 November 2026",
    "borehole_id": "BH-KR-001",
    "depth": "125 metres",
    "latitude": "10.9601",
    "longitude": "78.0766"
}


# Test Case 2: Some information is invalid or missing
invalid_data = {
    "location": "Karur, Tamil Nadu",
    "mineral": None,
    "survey_date": "15 November 2026",
    "borehole_id": "   ",
    "depth": "-10 metres",
    "latitude": "120",
    "longitude": "abc"
}


# Run Test Case 1
print("\n========== TEST CASE 1: VALID DATA ==========")

result1 = validate_geological_information(valid_data)

if not result1:
    print("All validations passed!")
else:
    for issue in result1:
        print(issue)


# Run Test Case 2
print("\n========== TEST CASE 2: INVALID DATA ==========")

result2 = validate_geological_information(invalid_data)

if result2:
    for issue in result2:
        print("WARNING:", issue)
else:
    print("All validations passed!")
