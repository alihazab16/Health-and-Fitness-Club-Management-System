
from datetime import datetime

from sqlalchemy import select

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.equipment import Equipment
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability


def seed_admin_data():

    with SessionLocal() as db:

        existing = db.scalars(
            select(AdminStaff).where(
                AdminStaff.email == "sarah@example.com"
            )
        ).first()

        if existing is not None:
            print("Admin demonstration data already exists.")
            return

        admin1 = AdminStaff(
            first_name="Sarah",
            last_name="Wilson",
            email="sarah@example.com"
        )

        admin2 = AdminStaff(
            first_name="James",
            last_name="Brown",
            email="james@example.com"
        )

        trainer1 = Trainer(
            first_name="Alex",
            last_name="Smith"
        )

        trainer2 = Trainer(
            first_name="Daniel",
            last_name="Johnson"
        )

        room1 = Room(
            room_name="Main Fitness Room",
            capacity=30
        )

        room2 = Room(
            room_name="Yoga Studio",
            capacity=20
        )

        room3 = Room(
            room_name="Boxing Room",
            capacity=15
        )

        db.add_all([
            admin1, admin2,
            trainer1, trainer2,
            room1, room2, room3
        ])

        db.flush()

        equipment = [
            Equipment(
                equipment_name="Treadmill",
                room_id=room1.room_id,
                status="Available"
            ),
            Equipment(
                equipment_name="Exercise Bike",
                room_id=room1.room_id,
                status="Available"
            ),
            Equipment(
                equipment_name="Cable Machine",
                room_id=room1.room_id,
                status="Available"
            ),
            Equipment(
                equipment_name="Punching Bag",
                room_id=room3.room_id,
                status="Available"
            )
        ]

        availability = [
            TrainerAvailability(
                trainer_id=trainer1.trainer_id,
                start_time=datetime(2026, 12, 7, 9),
                end_time=datetime(2026, 12, 7, 17)
            ),
            TrainerAvailability(
                trainer_id=trainer2.trainer_id,
                start_time=datetime(2026, 12, 7, 10),
                end_time=datetime(2026, 12, 7, 16)
            )
        ]

        db.add_all(equipment)
        db.add_all(availability)

        db.commit()

        print("Admin demonstration data created successfully.")


if __name__ == "__main__":
    seed_admin_data()
