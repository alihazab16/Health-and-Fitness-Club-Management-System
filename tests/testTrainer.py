
from datetime import date, datetime, timedelta
from uuid import uuid4

from sqlalchemy import delete

from app.database import SessionLocal
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability
from app.models.member import Member
from app.models.room import Room
from app.models.PTSession import PTSession

from app.trainer import (
    set_availability,
    view_schedule,
    lookup_member
)


def test_trainer_functions():

    print("\n--- Setting up temporary test records ---")

    trainer_id = None
    member_id = None
    room_id = None

    try:
        # Create temporary records for testing
        with SessionLocal() as db:

            trainer = Trainer(
                first_name="Test",
                last_name="Trainer"
            )

            member = Member(
                first_name="John",
                last_name="LookupTest",
                email=f"test_{uuid4().hex}@example.com",
                date_of_birth=date(2000, 1, 1),
                gender="Male"
            )

            room = Room(
                capacity=10,
                room_name="Temporary Test Room"
            )

            db.add_all([trainer, member, room])
            db.commit()

            trainer_id = trainer.trainer_id
            member_id = member.member_id
            room_id = room.room_id

        print("Temporary records created.")

        # --------------------------------------------------
        # TEST 1: Valid availability
        # --------------------------------------------------

        print("\n--- Testing set_availability ---")

        start = datetime.now() + timedelta(days=10)
        start = start.replace(hour=9, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        result = set_availability(trainer_id, start, end)

        print("Test 1:", result)
        assert result == "Availability saved successfully."

        # --------------------------------------------------
        # TEST 2: Overlapping availability
        # --------------------------------------------------

        result = set_availability(
            trainer_id,
            start + timedelta(minutes=30),
            end + timedelta(minutes=30)
        )

        print("Test 2:", result)
        assert result == "Error: this availability overlaps an existing slot"

        # --------------------------------------------------
        # TEST 3: Invalid time range
        # --------------------------------------------------

        result = set_availability(
            trainer_id,
            end,
            start
        )

        print("Test 3:", result)
        assert result == "Error: start time must be before end time"

        # --------------------------------------------------
        # TEST 4: Trainer does not exist
        # --------------------------------------------------

        result = set_availability(
            -999999,
            start,
            end
        )

        print("Test 4:", result)
        assert result == "Error: trainer not found"

        # --------------------------------------------------
        # TEST 5: Adjacent availability slots
        # --------------------------------------------------

        result = set_availability(
            trainer_id,
            end,
            end + timedelta(hours=1)
        )

        print("Test 5:", result)
        assert result == "Availability saved successfully."

        # --------------------------------------------------
        # TEST 6: View schedule with no sessions
        # --------------------------------------------------

        print("\n--- Testing view_schedule ---")

        sessions = view_schedule(trainer_id)

        print("Test 6: Empty schedule:", sessions)
        assert len(sessions) == 0

        # --------------------------------------------------
        # TEST 7: View schedule for nonexistent trainer
        # --------------------------------------------------

        sessions = view_schedule(-999999)

        print("Test 7: Nonexistent trainer schedule:", sessions)
        assert sessions == []

        # --------------------------------------------------
        # Create two PT sessions for schedule testing
        # --------------------------------------------------

        later_session = PTSession(
            member_id=member_id,
            trainer_id=trainer_id,
            room_id=room_id,
            start_time=start + timedelta(hours=3),
            end_time=start + timedelta(hours=4),
            status="Scheduled"
        )

        earlier_session = PTSession(
            member_id=member_id,
            trainer_id=trainer_id,
            room_id=room_id,
            start_time=start + timedelta(hours=1),
            end_time=start + timedelta(hours=2),
            status="Scheduled"
        )

        with SessionLocal() as db:
            db.add_all([later_session, earlier_session])
            db.commit()

        # --------------------------------------------------
        # TEST 8: View schedule with sessions
        # --------------------------------------------------

        sessions = view_schedule(trainer_id)

        print("Test 8: Number of sessions:", len(sessions))
        assert len(sessions) == 2

        # --------------------------------------------------
        # TEST 9: Schedule is ordered by start time
        # --------------------------------------------------

        print("Test 9: Checking schedule order")

        assert sessions[0].start_time < sessions[1].start_time

        print("Schedule is correctly ordered.")

        # --------------------------------------------------
        # TEST 10: Member lookup
        # --------------------------------------------------

        print("\n--- Testing lookup_member ---")

        members = lookup_member("LookupTest")

        print("Test 10: Member found:", len(members))
        assert any(m.member_id == member_id for m in members)

        # --------------------------------------------------
        # TEST 11: Case-insensitive member lookup
        # --------------------------------------------------

        members = lookup_member("lookuptest")

        print("Test 11: Lowercase search:", len(members))
        assert any(m.member_id == member_id for m in members)

        # --------------------------------------------------
        # TEST 12: Empty member lookup
        # --------------------------------------------------

        members = lookup_member("   ")

        print("Test 12: Empty search:", members)
        assert members == []

        # --------------------------------------------------
        # TEST 13: Member does not exist
        # --------------------------------------------------

        members = lookup_member("ThisNameDoesNotExist")

        print("Test 13: Nonexistent member:", members)
        assert members == []

        print("\nAll Trainer tests passed!")

    finally:

        # Remove temporary test records
        print("\n--- Cleaning up test records ---")

        with SessionLocal() as db:

            if trainer_id is not None:
                db.execute(
                    delete(PTSession).where(
                        PTSession.trainer_id == trainer_id
                    )
                )

                db.execute(
                    delete(TrainerAvailability).where(
                        TrainerAvailability.trainer_id == trainer_id
                    )
                )

                trainer = db.get(Trainer, trainer_id)

                if trainer is not None:
                    db.delete(trainer)

            if member_id is not None:
                member = db.get(Member, member_id)

                if member is not None:
                    db.delete(member)

            if room_id is not None:
                room = db.get(Room, room_id)

                if room is not None:
                    db.delete(room)

            db.commit()

        print("Temporary records removed.")


if __name__ == "__main__":
    test_trainer_functions()
