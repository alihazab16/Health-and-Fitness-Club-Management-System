
from sqlalchemy import inspect

from app.database import Base, engine

# Importing the package registers every model with Base.metadata
import app.models


def create_member_tables():

    # Build every registered table that does not exist yet.
    # SQLAlchemy orders the CREATE TABLE statements so each table is
    # created after the tables its foreign keys reference.
    # Existing tables are skipped, so running this again is safe.
    Base.metadata.create_all(bind=engine)

    # Show what is now in the database
    tables = sorted(inspect(engine).get_table_names())
    print("Tables in the database:", ", ".join(tables))

    print("Member database tables created successfully.")


if __name__ == "__main__":
    create_member_tables()
