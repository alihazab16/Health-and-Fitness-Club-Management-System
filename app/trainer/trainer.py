
from datetime import datetime

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability
from app.models.PTSession import PTSession
from app.models.member import Member
from app.models.fitness_class import FitnessClass

from app.member.member import (
    view_fitness_goals,
    get_latest_health_metric
)


def set_availability(
    trainer_id: int,
    start_time: datetime,
    end_time: datetime
) -> str:
    # Make sure the start time is before the end time
    if start_time >= end_time:
        return "Error: start time must be before end time"

    with SessionLocal() as db:

        # Check that the trainer exists
        trainer = db.get(Trainer, trainer_id)

        if trainer is None:
            return "Error: trainer not found"

        # Check for overlapping availability slots
        conflict = db.scalar(
            select(TrainerAvailability.availability_id).where(
                TrainerAvailability.trainer_id == trainer_id,
                TrainerAvailability.start_time < end_time,
                TrainerAvailability.end_time > start_time
            ).limit(1)
        )

        if conflict is not None:
            return "Error: this availability overlaps an existing slot"

        # Create the new availability record
        availability = TrainerAvailability(
            trainer_id=trainer_id,
            start_time=start_time,
            end_time=end_time
        )

        db.add(availability)
        db.commit()

        return "Availability saved successfully."


def view_schedule(trainer_id: int) -> list[PTSession]:

    with SessionLocal() as db:

        # Find all personal training sessions belonging to this trainer
        sessions = db.scalars(
            select(PTSession)
            .where(PTSession.trainer_id == trainer_id)
            .order_by(PTSession.start_time)
        ).all()

        return list(sessions)


def view_trainer_classes(trainer_id: int) -> list[FitnessClass]:

    with SessionLocal() as db:

        # Find all non-cancelled classes assigned to this trainer
        classes = db.scalars(
            select(FitnessClass)
            .where(
                FitnessClass.trainer_id == trainer_id,
                FitnessClass.status != "Cancelled"
            )
            .order_by(FitnessClass.start_time)
        ).all()

        return list(classes)


def lookup_member(last_name: str) -> list[Member]:
    # Prevent an empty search
    if not last_name.strip():
        return []

    with SessionLocal() as db:

        # Search for members by last name, ignoring capitalization
        members = db.scalars(
            select(Member)
            .where(
                func.lower(Member.last_name) == last_name.strip().lower()
            )
            .order_by(Member.first_name)
        ).all()

        return list(members)
