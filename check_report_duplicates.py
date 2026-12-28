from sqlalchemy import text
from backend.auth.database import engine

with engine.connect() as connection:
    duplicates = connection.execute(text("""
        SELECT report_id, COUNT(*) AS total
        FROM analysis_records
        GROUP BY report_id
        HAVING COUNT(*) > 1
    """)).fetchall()

    print("DUPLICATE REPORT IDs:")

    if duplicates:
        for row in duplicates:
            print(row)
    else:
        print("No duplicate report IDs found.")
