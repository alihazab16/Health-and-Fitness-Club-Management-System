
from datetime import datetime

from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.room import Room
from app.models.equipment import Equipment
from app.models.maintenance_record import MaintenanceRecord


with SessionLocal() as db:
    admin = AdminStaff(
        first_name="John",
        last_name="Smith",
        email="john@example.com"
    )

    room = Room(
        room_name="Weight Room",
        capacity=30
    )

    db.add(admin)
    db.add(room)
    db.flush()

    equipment = Equipment(
        equipment_name="Bench Press",
        status="Under Maintenance",
        room_id=room.room_id
    )

    db.add(equipment)
    db.flush()

    record = MaintenanceRecord(
        equipment_id=equipment.equipment_id,
        logged_by=admin.admin_id,
        issue_description="Damaged bench",
        reported_at=datetime.now(),
        status="Open"
    )

    db.add(record)
    db.flush()

    print("Admin:", admin.full_name)
    print("Room:", room.room_name)
    print("Equipment:", equipment.equipment_name)
    print("Issue:", record.issue_description)
    print("Status:", record.status)

    print("Valid records inserted successfully")

    assert db.get(Room, -1) is None

    invalid_equipment = Equipment(
        equipment_name="Treadmill",
        status="Available",
        room_id=-1
    )

    try:
        db.add(invalid_equipment)
        db.flush()
    except IntegrityError as e:
        if e.orig.sqlstate != "23503":
            raise
        print("Invalid room ID rejected successfully")
    else:
        raise AssertionError("Invalid room ID was accepted")
    finally:
        db.rollback()
