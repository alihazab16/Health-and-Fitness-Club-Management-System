from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.exc import DataError, IntegrityError

from app.database import SessionLocal
from app.models.class_registration import ClassRegistration
from app.models.fitness_class import FitnessClass
from app.models.fitness_goal import FitnessGoal
from app.models.health_metric import HealthMetric
from app.models.member import Member
from app.models.member_dashboard import MemberDashboard
from app.models.PTSession import PTSession
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability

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


def log_health_metric(
    member_id: int,
    weight_kg=None,
    height_cm=None,
    heart_rate_bpm=None,
    body_fat_pct=None,
    notes: str | None = None,
    recorded_at: datetime | None = None
) -> str:

    # A reading must contain at least one measurement
    if all(
        value is None
        for value in (weight_kg, height_cm, heart_rate_bpm, body_fat_pct)
    ):
        return "Error: enter at least one measurement"

    # Convert and check each measurement that was given
    weight = height = body_fat = heart_rate = None

    if weight_kg is not None:
        weight = to_positive_decimal(weight_kg)
        if weight is None or weight >= 1000:
            return "Error: weight must be a positive number of kg"

    if height_cm is not None:
        height = to_positive_decimal(height_cm)
        if height is None or height >= 1000:
            return "Error: height must be a positive number of cm"

    if body_fat_pct is not None:
        body_fat = to_positive_decimal(body_fat_pct)
        if body_fat is None or body_fat >= 100:
            return "Error: body fat must be between 0 and 100 percent"

    if heart_rate_bpm is not None:
        try:
            heart_rate = int(heart_rate_bpm)
        except (TypeError, ValueError):
            return "Error: heart rate must be a whole number"
        if not 20 <= heart_rate <= 250:
            return "Error: heart rate must be between 20 and 250 bpm"

    notes = (notes or "").strip() or None

    if notes is not None and len(notes) > 255:
        return "Error: notes are too long (255 characters max)"

    # Readings can be back-dated but not in the future
    if recorded_at is not None and recorded_at > datetime.now():
        return "Error: reading time cannot be in the future"

    with SessionLocal() as db:

        member = db.get(Member, member_id)

        if member is None:
            return "Error: member not found"

        # Weak entity: (member_id, recorded_at) is the primary key,
        # so the same member cannot have two readings at the same time
        if recorded_at is not None:
            existing = db.get(HealthMetric, (member_id, recorded_at))

            if existing is not None:
                return "Error: a reading already exists at this time"

        # Always a new row: history is never overwritten
        metric = HealthMetric(
            weight_kg=weight,
            height_cm=height,
            heart_rate_bpm=heart_rate,
            body_fat_pct=body_fat,
            notes=notes
        )

        # If no time is given, PostgreSQL fills in the current time
        if recorded_at is not None:
            metric.recorded_at = recorded_at

        member.health_metrics.append(metric)

        # Save in PostgreSQL; undo the whole transaction if a constraint fails
        try:
            db.commit()
        except (IntegrityError, DataError):
            db.rollback()
            return "Error: reading was rejected by the database"

        return f"Health metric recorded at {metric.recorded_at:%Y-%m-%d %H:%M}."


def view_health_history(member_id: int) -> list[HealthMetric]:

    with SessionLocal() as db:

        # Every reading for this member, oldest first, to show the trend
        history = db.scalars(
            select(HealthMetric)
            .where(HealthMetric.member_id == member_id)
            .order_by(HealthMetric.recorded_at)
        ).all()

        return list(history)


def get_latest_health_metric(member_id: int) -> HealthMetric | None:

    with SessionLocal() as db:

        # Most recent reading: sort newest first and keep one row
        return db.scalars(
            select(HealthMetric)
            .where(HealthMetric.member_id == member_id)
            .order_by(HealthMetric.recorded_at.desc())
            .limit(1)
        ).first()


def validate_pt_booking(
    db,
    member_id: int,
    trainer_id: int,
    room_id: int,
    start_time: datetime,
    end_time: datetime,
    session_id: int | None = None
) -> str | None:

    # Time range
    if start_time >= end_time:
        return "Error: start time must be before end time"

    if start_time <= datetime.now():
        return "Error: sessions must be booked in the future"

    # Member, trainer and room must exist
    if db.get(Member, member_id) is None:
        return "Error: member not found"

    if db.get(Trainer, trainer_id) is None:
        return "Error: trainer not found"

    if db.get(Room, room_id) is None:
        return "Error: room not found"

    # One availability slot must cover the whole session
    available = db.scalar(
        select(TrainerAvailability.availability_id).where(
            TrainerAvailability.trainer_id == trainer_id,
            TrainerAvailability.start_time <= start_time,
            TrainerAvailability.end_time >= end_time
        ).limit(1)
    )

    if available is None:
        return "Error: trainer is not available at that time"

    # Scheduled sessions that overlap the requested time.
    # Two ranges overlap when each one starts before the other ends.
    overlapping = select(PTSession.session_id).where(
        PTSession.status == "Scheduled",
        PTSession.start_time < end_time,
        PTSession.end_time > start_time
    )

    # When rescheduling, ignore the session being moved
    if session_id is not None:
        overlapping = overlapping.where(PTSession.session_id != session_id)

    if db.scalar(overlapping.where(PTSession.trainer_id == trainer_id).limit(1)) is not None:
        return "Error: trainer already has a session at that time"

    if db.scalar(overlapping.where(PTSession.room_id == room_id).limit(1)) is not None:
        return "Error: room is already booked at that time"

    if db.scalar(overlapping.where(PTSession.member_id == member_id).limit(1)) is not None:
        return "Error: you already have a session at that time"

    # Group classes that are not cancelled and overlap the requested time
    overlapping_classes = select(FitnessClass.class_id).where(
        FitnessClass.status != "Cancelled",
        FitnessClass.start_time < end_time,
        FitnessClass.end_time > start_time
    )

    if db.scalar(overlapping_classes.where(FitnessClass.trainer_id == trainer_id).limit(1)) is not None:
        return "Error: trainer is teaching a class at that time"

    if db.scalar(overlapping_classes.where(FitnessClass.room_id == room_id).limit(1)) is not None:
        return "Error: room is being used for a class at that time"

    # The member must not be registered for a class at that time
    member_class = overlapping_classes.join(
        ClassRegistration, ClassRegistration.class_id == FitnessClass.class_id
    ).where(
        ClassRegistration.member_id == member_id,
        ClassRegistration.reg_status == "Registered"
    )

    if db.scalar(member_class.limit(1)) is not None:
        return "Error: you are registered for a class at that time"

    return None


def book_pt_session(
    member_id: int,
    trainer_id: int,
    room_id: int,
    start_time: datetime,
    end_time: datetime
) -> str:

    with SessionLocal() as db:

        # Check every booking rule before saving anything
        error = validate_pt_booking(
            db, member_id, trainer_id, room_id, start_time, end_time
        )

        if error is not None:
            return error

        # Create the session (the Books relationship)
        session = PTSession(
            member_id=member_id,
            trainer_id=trainer_id,
            room_id=room_id,
            start_time=start_time,
            end_time=end_time,
            status="Scheduled"
        )

        db.add(session)

        # Save in PostgreSQL; undo the whole transaction if a constraint fails
        try:
            db.commit()
        except (IntegrityError, DataError):
            db.rollback()
            return "Error: booking was rejected by the database"

        return f"PT session booked successfully. Session ID: {session.session_id}"


def find_own_upcoming_session(db, member_id: int, session_id: int):

    # Returns (session, None) if the member may change it, else (None, error)
    session = db.get(PTSession, session_id)

    # A member may only change their own sessions
    if session is None or session.member_id != member_id:
        return None, "Error: session not found for this member"

    if session.status != "Scheduled":
        return None, "Error: only scheduled sessions can be changed"

    if session.start_time <= datetime.now():
        return None, "Error: sessions that have already started cannot be changed"

    return session, None


def reschedule_pt_session(
    member_id: int,
    session_id: int,
    new_start: datetime,
    new_end: datetime,
    new_room_id: int | None = None
) -> str:

    with SessionLocal() as db:

        session, error = find_own_upcoming_session(db, member_id, session_id)

        if error is not None:
            return error

        # Same trainer; keep the current room unless a new one is given
        room_id = new_room_id if new_room_id is not None else session.room_id

        # Same rules as a new booking, ignoring this session's old time
        error = validate_pt_booking(
            db,
            member_id,
            session.trainer_id,
            room_id,
            new_start,
            new_end,
            session_id=session_id
        )

        if error is not None:
            return error

        # Move the session; the ORM turns this into an UPDATE
        session.start_time = new_start
        session.end_time = new_end
        session.room_id = room_id

        # Save in PostgreSQL; undo the whole transaction if a constraint fails
        try:
            db.commit()
        except (IntegrityError, DataError):
            db.rollback()
            return "Error: reschedule was rejected by the database"

        return "PT session rescheduled successfully."


def cancel_pt_session(member_id: int, session_id: int) -> str:

    with SessionLocal() as db:

        session, error = find_own_upcoming_session(db, member_id, session_id)

        if error is not None:
            return error

        # Keep the row as history; it no longer blocks the time slot
        session.status = "Cancelled"

        db.commit()

        return "PT session cancelled successfully."


def view_my_pt_sessions(member_id: int):

    with SessionLocal() as db:

        # Upcoming scheduled sessions with trainer and room details (joins)
        rows = db.execute(
            select(PTSession, Trainer, Room)
            .join(Trainer, PTSession.trainer_id == Trainer.trainer_id)
            .join(Room, PTSession.room_id == Room.room_id)
            .where(
                PTSession.member_id == member_id,
                PTSession.status == "Scheduled",
                PTSession.start_time > datetime.now()
            )
            .order_by(PTSession.start_time)
        ).all()

        # Each row has .PTSession, .Trainer and .Room
        return list(rows)


def count_seats_taken(db, class_id: int) -> int:

    # Number of active registrations for a class (aggregate, Lecture 6)
    return db.scalar(
        select(func.count()).where(
            ClassRegistration.class_id == class_id,
            ClassRegistration.reg_status == "Registered"
        )
    )


def view_available_classes():

    with SessionLocal() as db:

        # Active registrations per class: GROUP BY with COUNT
        seats = (
            select(
                ClassRegistration.class_id,
                func.count().label("seats_taken")
            )
            .where(ClassRegistration.reg_status == "Registered")
            .group_by(ClassRegistration.class_id)
            .subquery()
        )

        # Upcoming scheduled classes with trainer, room and seats taken.
        # LEFT OUTER JOIN keeps classes that have no registrations yet.
        rows = db.execute(
            select(
                FitnessClass,
                Trainer,
                Room,
                func.coalesce(seats.c.seats_taken, 0).label("seats_taken")
            )
            .join(Trainer, FitnessClass.trainer_id == Trainer.trainer_id)
            .join(Room, FitnessClass.room_id == Room.room_id)
            .outerjoin(seats, seats.c.class_id == FitnessClass.class_id)
            .where(
                FitnessClass.status == "Scheduled",
                FitnessClass.start_time > datetime.now()
            )
            .order_by(FitnessClass.start_time)
        ).all()

        # Each row has .FitnessClass, .Trainer, .Room and .seats_taken
        return list(rows)


def register_for_class(member_id: int, class_id: int) -> str:

    with SessionLocal() as db:

        if db.get(Member, member_id) is None:
            return "Error: member not found"

        fitness_class = db.get(FitnessClass, class_id)

        if fitness_class is None:
            return "Error: class not found"

        if fitness_class.status != "Scheduled":
            return "Error: this class is not open for registration"

        if fitness_class.start_time <= datetime.now():
            return "Error: this class has already started"

        # One registration per member per class (the primary key)
        registration = db.get(ClassRegistration, (member_id, class_id))

        if registration is not None and registration.reg_status == "Registered":
            return "Error: you are already registered for this class"

        # Room left in the class
        if count_seats_taken(db, class_id) >= fitness_class.capacity:
            return "Error: this class is full"

        start_time = fitness_class.start_time
        end_time = fitness_class.end_time

        # No overlapping PT session for this member
        pt_clash = db.scalar(
            select(PTSession.session_id).where(
                PTSession.member_id == member_id,
                PTSession.status == "Scheduled",
                PTSession.start_time < end_time,
                PTSession.end_time > start_time
            ).limit(1)
        )

        if pt_clash is not None:
            return "Error: you have a PT session at that time"

        # No other overlapping class this member is registered for
        class_clash = db.scalar(
            select(FitnessClass.class_id)
            .join(ClassRegistration, ClassRegistration.class_id == FitnessClass.class_id)
            .where(
                ClassRegistration.member_id == member_id,
                ClassRegistration.reg_status == "Registered",
                FitnessClass.class_id != class_id,
                FitnessClass.status != "Cancelled",
                FitnessClass.start_time < end_time,
                FitnessClass.end_time > start_time
            ).limit(1)
        )

        if class_clash is not None:
            return "Error: you are registered for another class at that time"

        # Re-activate a cancelled registration, or create a new one
        if registration is not None:
            registration.reg_status = "Registered"
            registration.registered_at = datetime.now()
        else:
            db.add(ClassRegistration(member_id=member_id, class_id=class_id))

        # Save in PostgreSQL; the capacity trigger is the final check
        try:
            db.commit()
        except IntegrityError as error:
            db.rollback()

            if "full" in str(error.orig):
                return "Error: this class is full"

            return "Error: registration was rejected by the database"

        return f"Registered for {fitness_class.class_name} successfully."


def cancel_class_registration(member_id: int, class_id: int) -> str:

    with SessionLocal() as db:

        registration = db.get(ClassRegistration, (member_id, class_id))

        # A member may only cancel their own active registration
        if registration is None or registration.reg_status != "Registered":
            return "Error: you are not registered for this class"

        if registration.fitness_class.start_time <= datetime.now():
            return "Error: this class has already started"

        # Keep the row as history; the seat becomes free
        registration.reg_status = "Cancelled"

        db.commit()

        return "Class registration cancelled successfully."


def view_my_classes(member_id: int):

    with SessionLocal() as db:

        # Upcoming classes this member is registered for (joins)
        rows = db.execute(
            select(FitnessClass, Trainer, Room)
            .join(ClassRegistration, ClassRegistration.class_id == FitnessClass.class_id)
            .join(Trainer, FitnessClass.trainer_id == Trainer.trainer_id)
            .join(Room, FitnessClass.room_id == Room.room_id)
            .where(
                ClassRegistration.member_id == member_id,
                ClassRegistration.reg_status == "Registered",
                FitnessClass.status != "Cancelled",
                FitnessClass.start_time > datetime.now()
            )
            .order_by(FitnessClass.start_time)
        ).all()

        # Each row has .FitnessClass, .Trainer and .Room
        return list(rows)


def get_dashboard(member_id: int) -> dict | None:

    with SessionLocal() as db:

        # One row from the member_dashboard view, read through the ORM
        summary = db.get(MemberDashboard, member_id)

    if summary is None:
        return None

    # Details behind the counts, from the existing member functions
    active_goals = [
        goal for goal in view_fitness_goals(member_id)
        if goal.status == "Active"
    ]

    return {
        "summary": summary,
        "active_goals": active_goals,
        "upcoming_sessions": view_my_pt_sessions(member_id),
        "upcoming_classes": view_my_classes(member_id)
    }
