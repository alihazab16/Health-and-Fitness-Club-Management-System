
from datetime import datetime

from sqlalchemy import select, delete

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability
from app.models.room import Room
from app.models.fitness_class import FitnessClass
from app.admin.admin import create_class, view_classes, cancel_class, update_class, change_class_room



with SessionLocal() as db:
    admin = AdminStaff(
        first_name="John",
        last_name="Smith",
        email="john@example.com"
    )

    trainer = Trainer(
        first_name="Alex",
        last_name="Brown"
    )

    room = Room(
        room_name="Fitness Room",
        capacity=30
    )

    second_room = Room(
        room_name="Boxing Room",
        capacity=20
    )

    second_trainer = Trainer(
        first_name="Adam",
        last_name="Wilson"
    )

    db.add_all([admin, trainer, second_trainer, room, second_room])
    db.flush()

    availability = TrainerAvailability(
        trainer_id=trainer.trainer_id,
        start_time=datetime(2026, 12, 5, 9),
        end_time=datetime(2026, 12, 5, 15)
    )

    second_availability = TrainerAvailability(
        trainer_id=second_trainer.trainer_id,
        start_time=datetime(2026, 12, 5, 9),
        end_time=datetime(2026, 12, 5, 15)
    )

    db.add_all([availability, second_availability])
    db.commit()

    admin_id = admin.admin_id
    trainer_id = trainer.trainer_id
    second_trainer_id = second_trainer.trainer_id
    room_id = room.room_id
    second_room_id = second_room.room_id


start = datetime(2026, 12, 5, 10)
end = datetime(2026, 12, 5, 11)

try:
    # Test room capacity
    result = create_class(
        admin_id, trainer_id, room_id,
        "Boxing", start, end, 40
    )
    assert result == "Error: class exceeds room capacity"
    print(result)

    # Test trainer availability
    result = create_class(
        admin_id, trainer_id, room_id,
        "Boxing",
        datetime(2026, 12, 5, 14),
        datetime(2026, 12, 5, 16),
        20
    )
    assert result == "Error: trainer is not available"
    print(result)

    # Create a valid class
    result = create_class(
        admin_id, trainer_id, room_id,
        "Boxing", start, end, 20
    )
    assert result == "Fitness class created successfully."
    print(result)

    # Test room conflict
    result = create_class(
        admin_id, trainer_id, room_id,
        "Yoga", start, end, 15
    )
    assert result == "Error: room is already booked"
    print(result)

    # Test trainer conflict in another room
    result = create_class(
        admin_id, trainer_id, second_room_id,
        "Yoga", start, end, 15
    )
    assert result == "Error: trainer is already booked"
    print(result)

    # Test back-to-back classes
    result = create_class(
        admin_id, trainer_id, room_id,
        "Yoga", end,
        datetime(2026, 12, 5, 12),
        15
    )
    assert result == "Fitness class created successfully."
    print("Back-to-back classes allowed")

    with SessionLocal() as db:
        classes = db.scalars(
            select(FitnessClass).where(
                FitnessClass.admin_id == admin_id
            )
        ).all()

        assert len(classes) == 2

        for fitness_class in classes:
            assert fitness_class.status == "Scheduled"
            print(fitness_class.class_name, fitness_class.status)



    classes = view_classes()

    admin_classes = [
        c for c in classes if c.admin_id == admin_id
    ]

    assert len(admin_classes) == 2
    assert admin_classes[0].class_name == "Boxing"
    assert admin_classes[1].class_name == "Yoga"

    class_id = admin_classes[0].class_id

    print("View classes passed")

    result = cancel_class(-1)
    assert result == "Error: class not found"
    print(result)

    result = cancel_class(class_id)
    assert result == "Fitness class cancelled successfully."
    print(result)

    with SessionLocal() as db:
        fitness_class = db.get(FitnessClass, class_id)
        assert fitness_class.status == "Cancelled"

    result = cancel_class(class_id)
    assert result == "Error: class already cancelled"
    print(result)

    # Check if the cancelled time slot can be booked again
    result = create_class(
        admin_id, trainer_id, room_id,
        "Pilates", start, end, 15
    )

    assert result == "Fitness class created successfully."
    print("Cancelled time slot can be booked again")


    yoga_id = admin_classes[1].class_id

    result = update_class(
        -1, trainer_id, "Yoga", start, end, 15
    )
    assert result == "Error: class not found"
    print(result)

    result = update_class(
        class_id, trainer_id, "Boxing", start, end, 15
    )
    assert result == "Error: class already cancelled"
    print(result)

    # Test updating without changing the time
    result = update_class(
        yoga_id, trainer_id, "Yoga Basics",
        datetime(2026, 12, 5, 11),
        datetime(2026, 12, 5, 12),
        18
    )
    assert result == "Fitness class updated successfully."
    print("Class updated without self conflict")

    # Test moving into an occupied time slot
    result = update_class(
        yoga_id, trainer_id, "Yoga Basics",
        start, end, 18
    )
    assert result == "Error: room is already booked"
    print(result)

    # Test moving into a free time slot
    result = update_class(
        yoga_id, trainer_id, "Yoga Basics",
        datetime(2026, 12, 5, 12),
        datetime(2026, 12, 5, 13),
        18
    )
    assert result == "Fitness class updated successfully."
    print(result)

    with SessionLocal() as db:
        fitness_class = db.get(FitnessClass, yoga_id)

        assert fitness_class.class_name == "Yoga Basics"
        assert fitness_class.capacity == 18
        assert fitness_class.start_time == datetime(2026, 12, 5, 12)
        assert fitness_class.end_time == datetime(2026, 12, 5, 13)

        print("Updated class verified in database")


    result = change_class_room(-1, second_room_id)
    assert result == "Error: class not found"
    print(result)

    result = change_class_room(class_id, second_room_id)
    assert result == "Error: class already cancelled"
    print(result)

    result = change_class_room(yoga_id, -1)
    assert result == "Error: room not found"
    print(result)

    # Increase capacity before moving to a smaller room
    result = update_class(
        yoga_id, trainer_id, "Yoga Basics",
        datetime(2026, 12, 5, 12),
        datetime(2026, 12, 5, 13),
        25
    )
    assert result == "Fitness class updated successfully."

    result = change_class_room(yoga_id, second_room_id)
    assert result == "Error: class exceeds room capacity"
    print(result)

    # Reduce capacity so the class fits in the new room
    result = update_class(
        yoga_id, trainer_id, "Yoga Basics",
        datetime(2026, 12, 5, 12),
        datetime(2026, 12, 5, 13),
        18
    )
    assert result == "Fitness class updated successfully."

    result = change_class_room(yoga_id, second_room_id)
    assert result == "Class room updated successfully."
    print(result)

    with SessionLocal() as db:
        fitness_class = db.get(FitnessClass, yoga_id)

        assert fitness_class.room_id == second_room_id
        assert fitness_class.capacity == 18
        assert fitness_class.trainer_id == trainer_id

        print("New room verified in database")


    result = create_class(
        admin_id, second_trainer_id, room_id,
        "Cardio",
        datetime(2026, 12, 5, 12),
        datetime(2026, 12, 5, 13),
        20
    )
    assert result == "Fitness class created successfully."

    result = change_class_room(yoga_id, room_id)
    assert result == "Error: room is already booked"
    print(result)

    with SessionLocal() as db:
        fitness_class = db.get(FitnessClass, yoga_id)
        assert fitness_class.room_id == second_room_id

        print("Original room assignment preserved")





finally:
    with SessionLocal() as db:
        db.execute(
            delete(FitnessClass).where(
                FitnessClass.admin_id == admin_id
            )
        )

        db.execute(
            delete(TrainerAvailability).where(
                TrainerAvailability.trainer_id.in_([trainer_id, second_trainer_id])
            )
        )

        db.delete(db.get(Room, room_id))
        db.delete(db.get(Room, second_room_id))
        db.delete(db.get(Trainer, trainer_id))
        db.delete(db.get(Trainer, second_trainer_id))
        db.delete(db.get(AdminStaff, admin_id))
        db.commit()

print("All fitness class and room booking tests passed")


