from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.exc import DataError, IntegrityError

from app.database import SessionLocal
from app.models.fitness_goal import FitnessGoal
from app.models.member import Member

# Allowed values, matching the CHECK constraint on member.gender
GENDERS = ("Male", "Female", "Other", "Prefer not to say")

# Allowed values, matching the CHECK constraint on fitness_goal.status
GOAL_STATUSES = ("Active", "Achieved", "Abandoned")


def to_positive_decimal(value) -> Decimal | None:
    # Convert input such as 65.5 or "65.5" to an exact Decimal; None if invalid
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None

    if not number.is_finite() or number <= 0:
        return None

    return number


def validate_member_values(
    email: str | None = None,
    date_of_birth: date | None = None,
    gender: str | None = None
) -> str | None:

    # Only the values that were given are checked
    if email is not None and "@" not in email:
        return "Error: invalid email address"

    if gender is not None and gender not in GENDERS:
        return "Error: gender must be one of: " + ", ".join(GENDERS)

    if date_of_birth is not None and date_of_birth >= date.today():
        return "Error: date of birth must be in the past"

    return None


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
    error = validate_member_values(email, date_of_birth, gender)

    if error is not None:
        return error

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


def update_member_profile(
    member_id: int,
    first_name: str | None = None,
    last_name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    date_of_birth: date | None = None,
    gender: str | None = None
) -> str:

    # None means "leave unchanged"; clean up the values that were given
    if first_name is not None:
        first_name = first_name.strip()
        if not first_name:
            return "Error: first name cannot be empty"

    if last_name is not None:
        last_name = last_name.strip()
        if not last_name:
            return "Error: last name cannot be empty"

    if email is not None:
        email = email.strip().lower()

    # Phone is optional, so an empty string clears it
    phone_given = phone is not None

    if phone_given:
        phone = phone.strip() or None

    if not phone_given and all(
        value is None
        for value in (first_name, last_name, email, date_of_birth, gender)
    ):
        return "Error: no changes given"

    # Field values
    error = validate_member_values(email, date_of_birth, gender)

    if error is not None:
        return error

    with SessionLocal() as db:

        # Load the member through the ORM by primary key
        member = db.get(Member, member_id)

        if member is None:
            return "Error: member not found"

        # New email must not belong to another member
        if email is not None:
            taken = db.scalar(
                select(Member.member_id).where(
                    Member.email == email,
                    Member.member_id != member_id
                )
            )

            if taken is not None:
                return "Error: a member with this email already exists"

        # Change only the given fields; the ORM turns this into an UPDATE
        if first_name is not None:
            member.first_name = first_name

        if last_name is not None:
            member.last_name = last_name

        if email is not None:
            member.email = email

        if phone_given:
            member.phone = phone

        if date_of_birth is not None:
            member.date_of_birth = date_of_birth

        if gender is not None:
            member.gender = gender

        # Save in PostgreSQL; undo the whole transaction if a constraint fails
        try:
            db.commit()
        except (IntegrityError, DataError):
            db.rollback()
            return "Error: profile change was rejected by the database"

        return "Profile updated successfully."


def set_fitness_goal(
    member_id: int,
    goal_type: str,
    target_value,
    unit: str,
    target_date: date | None = None
) -> str:

    # Clean up text input
    goal_type = (goal_type or "").strip()
    unit = (unit or "").strip()

    # Required fields
    if not goal_type:
        return "Error: goal type is required"

    if not unit:
        return "Error: unit is required"

    target = to_positive_decimal(target_value)

    if target is None:
        return "Error: target value must be a positive number"

    # The goal starts today, so the deadline cannot be in the past
    if target_date is not None and target_date < date.today():
        return "Error: target date cannot be in the past"

    with SessionLocal() as db:

        # The goal must belong to an existing member
        member = db.get(Member, member_id)

        if member is None:
            return "Error: member not found"

        # Add the goal through the Sets relationship; status and
        # start_date are filled in by their database defaults
        goal = FitnessGoal(
            goal_type=goal_type,
            target_value=target,
            unit=unit,
            target_date=target_date
        )

        member.goals.append(goal)

        # Save in PostgreSQL; undo the whole transaction if a constraint fails
        try:
            db.commit()
        except (IntegrityError, DataError):
            db.rollback()
            return "Error: goal was rejected by the database"

        return f"Goal set successfully. Goal ID: {goal.goal_id}"


def update_fitness_goal(
    member_id: int,
    goal_id: int,
    target_value=None,
    target_date: date | None = None,
    status: str | None = None
) -> str:

    # None means "leave unchanged"
    if target_value is None and target_date is None and status is None:
        return "Error: no changes given"

    target = None

    if target_value is not None:
        target = to_positive_decimal(target_value)

        if target is None:
            return "Error: target value must be a positive number"

    if status is not None and status not in GOAL_STATUSES:
        return "Error: status must be one of: " + ", ".join(GOAL_STATUSES)

    with SessionLocal() as db:

        goal = db.get(FitnessGoal, goal_id)

        # A member may only change their own goals
        if goal is None or goal.member_id != member_id:
            return "Error: goal not found for this member"

        # Achieved or abandoned goals are kept as history
        if goal.status != "Active":
            return "Error: only active goals can be changed"

        if target_date is not None and target_date < goal.start_date:
            return "Error: target date cannot be before the start date"

        # Change only the given fields; the ORM turns this into an UPDATE
        if target is not None:
            goal.target_value = target

        if target_date is not None:
            goal.target_date = target_date

        if status is not None:
            goal.status = status

        # Save in PostgreSQL; undo the whole transaction if a constraint fails
        try:
            db.commit()
        except (IntegrityError, DataError):
            db.rollback()
            return "Error: goal change was rejected by the database"

        return "Goal updated successfully."


def view_fitness_goals(member_id: int) -> list[FitnessGoal]:

    with SessionLocal() as db:

        # This member's goals: active ones first, then newest first
        goals = db.scalars(
            select(FitnessGoal)
            .where(FitnessGoal.member_id == member_id)
            .order_by(
                (FitnessGoal.status == "Active").desc(),
                FitnessGoal.start_date.desc(),
                FitnessGoal.goal_id.desc()
            )
        ).all()

        return list(goals)
