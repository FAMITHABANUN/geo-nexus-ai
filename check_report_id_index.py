import sqlite3
from backend.auth.database import DATABASE_PATH

connection = sqlite3.connect(DATABASE_PATH)

rows = connection.execute("""
    SELECT name, sql
    FROM sqlite_master
    WHERE type = 'index'
    AND tbl_name = 'analysis_records'
""").fetchall()

print("ANALYSIS RECORD INDEXES:")

for row in rows:
    print(row)

connection.close()
