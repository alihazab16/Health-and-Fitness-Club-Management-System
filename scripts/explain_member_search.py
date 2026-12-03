
from datetime import date

from sqlalchemy import insert, text

from app.database import SessionLocal
from app.models.member import Member

# Demo for idx_member_last_name_lower: shows PostgreSQL's query plan
# for the trainer's name search. Nothing is saved: the transaction
# is rolled back at the end.

LAST_NAMES = ["Smith", "Nguyen", "Patel", "Garcia", "Kim", "Brown", "Wilson", "Lee"]


def show_plan(db, title, query, params):

    print(f"\n-- {title}")
    print(query.strip())

    # EXPLAIN ANALYZE runs the query and returns the plan PostgreSQL chose,
    # one line per row; :name values are bound parameters, not pasted in
    for (line,) in db.execute(text(query), params):
        print("   ", line)


def explain_member_search():

    with SessionLocal() as db:

        # Temporary test data: 5000 members (bulk insert through the ORM)
        db.execute(
            insert(Member),
            [
                {
                    "first_name": f"Test{i}",
                    "last_name": f"{LAST_NAMES[i % len(LAST_NAMES)]}{i}",
                    "email": f"explain{i}@demo.member",
                    "date_of_birth": date(1990, 1, 1),
                    "gender": "Other"
                }
                for i in range(5000)
            ]
        )

        # Refresh the table statistics the optimizer uses for its estimates
        db.execute(text("ANALYZE member"))

        # Exact case-insensitive match
        show_plan(
            db,
            "Exact name, any capitalisation",
            "EXPLAIN ANALYZE SELECT member_id, first_name, last_name FROM member "
            "WHERE lower(last_name) = lower(:name)",
            {"name": "SMITH4000"}
        )

        # Names starting with some letters
        show_plan(
            db,
            "Names starting with 'patel10'",
            "EXPLAIN ANALYZE SELECT member_id, first_name, last_name FROM member "
            "WHERE lower(last_name) LIKE lower(:prefix) || '%'",
            {"prefix": "Patel10"}
        )

        # Same table, but a search the index cannot help with
        show_plan(
            db,
            "ILIKE does not use this index (full scan)",
            "EXPLAIN ANALYZE SELECT member_id, first_name, last_name FROM member "
            "WHERE last_name ILIKE :name",
            {"name": "smith4000"}
        )

        # Remove the temporary data
        db.rollback()

        print("\nTemporary members removed (transaction rolled back).")


if __name__ == "__main__":
    explain_member_search()
