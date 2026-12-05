
from datetime import datetime, timedelta
from uuid import uuid4

from app.database import SessionLocal, engine
from app.models.admin_staff import AdminStaff
from app.models.member import Member
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability
from app.models.PTSession import PTSession

from app.admin.admin import validate_class


def test_scheduling_integration():

    with SessionLocal() as db:

        try:
            start = (datetime.now() + timedelta(days=7)).replace(
                hour=10, minute=0, second=0, microsecond=0
            )

            end = start + timedelta(hours=1)

            admin = AdminStaff(
                first_name="Test",
                last_name="Admin",
                email="integration_admin@example.com"
            )

            member = Member(
                first_name="Test",
                last_name="Member",
                email=f"{uuid4()}@example.com",
                date_of_birth=datetime(2000, 1, 1).date(),
                gender="Male"
            )

            trainer1 = Trainer(
                first_name="Test",
                last_name="Trainer One"
            )

            trainer2 = Trainer(
                first_name="Test",
                last_name="Trainer Two"
            )

            room1 = Room(
                room_name="Integration Room One",
                capacity=30
            )

            room2 = Room(
                room_name="Integration Room Two",
                capacity=30
            )

            db.add_all([
                admin, member, trainer1,
                trainer2, room1, room2
            ])

            db.flush()

            for trainer in [trainer1, trainer2]:
                db.add(TrainerAvailability(
                    trainer_id=trainer.trainer_id,
                    start_time=start - timedelta(hours=1),
                    end_time=end + timedelta(hours=3)
                ))

            session = PTSession(
                member_id=member.member_id,
                trainer_id=trainer1.trainer_id,
                room_id=room1.room_id,
                start_time=start,
                end_time=end,
                status="Scheduled"
            )

            db.add(session)
            db.flush()

            # Same room, different trainer
            result = validate_class(
                db, admin.admin_id,
                trainer2.trainer_id, room1.room_id,
                "Yoga", start, end, 10
            )

            assert result == "Error: room is booked for a PT session"
            print("PT session room conflict rejected")

            # Same trainer, different room
            result = validate_class(
                db, admin.admin_id,
                trainer1.trainer_id, room2.room_id,
                "Yoga", start, end, 10
            )

            assert result == "Error: trainer is booked for a PT session"
            print("PT session trainer conflict rejected")

            # Different trainer and room
            result = validate_class(
                db, admin.admin_id,
                trainer2.trainer_id, room2.room_id,
                "Yoga", start, end, 10
            )

            assert result is None
            print("Non-conflicting class allowed")

            # Class starts when the PT session ends
            result = validate_class(
                db, admin.admin_id,
                trainer1.trainer_id, room1.room_id,
                "Yoga", end, end + timedelta(hours=1), 10
            )

            assert result is None
            print("Back-to-back PT session and class allowed")

            # Cancelled sessions should not block bookings
            session.status = "Cancelled"
            db.flush()

            result = validate_class(
                db, admin.admin_id,
                trainer1.trainer_id, room1.room_id,
                "Yoga", start, end, 10
            )

            assert result is None
            print("Cancelled PT session no longer blocks booking")

            print("All scheduling integration tests passed")

        finally:
            db.rollback()
            print("Temporary test data rolled back")


if __name__ == "__main__":

    if engine.url.database != "fitness_club_integration_test":
        raise RuntimeError("Run this test on the integration database")

    test_scheduling_integration()
