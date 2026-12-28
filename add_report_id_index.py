from sqlalchemy import text
from backend.auth.database import engine

with engine.begin() as connection:
    connection.execute(text("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        ux_analysis_records_report_id
        ON analysis_records (report_id)
    """))

print("Report ID unique index created successfully.")
