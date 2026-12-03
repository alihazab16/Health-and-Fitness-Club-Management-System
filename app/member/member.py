from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import DataError, IntegrityError

from app.database import SessionLocal
from app.models.member import Member

# Allowed values, matching the CHECK constraint on member.gender
GENDERS = ("Male", "Female", "Other", "Prefer not to say")


def register_member(
    first_name: str,
    last_name: str,
    email: str,
    date_of_birth: date,
    gender: str,
    phone: str | None = None
) -> str:

    # Clean up text input; emails are stored in lowercase
    first_name = (first_name or "").strip()
    last_name = (last_name or "").strip()
    email = (email or "").strip().lower()
    phone = (phone or "").strip() or None

    # Required fields
    if not first_name or not last_name:
        return "Error: first and last name are required"

    if not email:
        return "Error: email is required"

    if date_of_birth is None:
        return "Error: date of birth is required"

    if not gender:
        return "Error: gender is required"

    # Field values
    if "@" not in email:
        return "Error: invalid email address"

    if gender not in GENDERS:
        return "Error: gender must be one of: " + ", ".join(GENDERS)

    if date_of_birth >= date.today():
        return "Error: date of birth must be in the past"

    with SessionLocal() as db:

        # Email must be unique
        existing = db.scalar(
            select(Member.member_id).where(Member.email == email)
        )

        if existing is not None:
            return "Error: a member with this email already exists"

        # Create the new member record
        member = Member(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            date_of_birth=date_of_birth,
            gender=gender
        )

        db.add(member)

        # Save in PostgreSQL; undo the whole transaction if a constraint fails
        try:
            db.commit()
        except (IntegrityError, DataError):
            db.rollback()
            return "Error: member data was rejected by the database"

        return f"Member registered successfully. Member ID: {member.member_id}"
