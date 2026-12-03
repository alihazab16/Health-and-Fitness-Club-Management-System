
from pathlib import Path

from app.database import engine


sql_file = (
    Path(__file__).resolve().parent.parent
    / "sql"
    / "admin_features.sql"
)

with engine.begin() as connection:
    with connection.connection.driver_connection.cursor() as cursor:
        cursor.execute(sql_file.read_text(encoding="utf-8"))

print("Admin database features created successfully.")
