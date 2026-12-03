
from sqlalchemy import select

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.room import Room
from app.models.equipment import Equipment
from app.models.maintenance_record import MaintenanceRecord
from app.admin.admin import report_issue, view_maintenance_records, assign_maintenance, resolve_maintenance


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

    db.add_all([admin, room])
    db.flush()

    equipment = Equipment(
        equipment_name="Treadmill",
        status="Available",
        room_id=room.room_id
    )

    db.add(equipment)
    db.commit()

    admin_id = admin.admin_id
    equipment_id = equipment.equipment_id
    room_id = room.room_id


try:
    result = report_issue(admin_id, -1, "Broken treadmill")
    assert result == "Error: equipment not found"
    print(result)

    result = report_issue(admin_id, equipment_id, "Broken treadmill")
    assert result == "Equipment issue reported successfully."
    print(result)

    with SessionLocal() as db:
        equipment = db.get(Equipment, equipment_id)

        records = db.scalars(
            select(MaintenanceRecord).where(
                MaintenanceRecord.equipment_id == equipment_id
            )
        ).all()

        assert len(records) == 1
        assert records[0].status == "Open"
        assert records[0].logged_by == admin_id
        assert equipment.status == "Under Maintenance"

        print("Issue:", records[0].issue_description)
        print("Maintenance status:", records[0].status)
        print("Equipment status:", equipment.status)


        maintenance_id = records[0].maintenance_id

    records = view_maintenance_records()

    assert any(
        record.maintenance_id == maintenance_id
        for record in records
    )

    print("View maintenance records passed")

    result = assign_maintenance(-1, admin_id)
    assert result == "Error: maintenance record not found"
    print(result)

    result = assign_maintenance(maintenance_id, -1)
    assert result == "Error: admin not found"
    print(result)

    result = assign_maintenance(maintenance_id, admin_id)
    assert result == "Maintenance assigned successfully."
    print(result)

    with SessionLocal() as db:
        record = db.get(MaintenanceRecord, maintenance_id)

        assert record.assigned_to == admin_id
        assert record.status == "In Progress"

        print("Assigned admin:", record.assigned_to)
        print("Maintenance status:", record.status)


    result = resolve_maintenance(-1)
    assert result == "Error: maintenance record not found"
    print(result)

    # Report a second issue for the same equipment
    result = report_issue(admin_id, equipment_id, "Damaged screen")
    assert result == "Equipment issue reported successfully."

    result = resolve_maintenance(maintenance_id)
    assert result == "Maintenance resolved successfully."
    print(result)

    with SessionLocal() as db:
        record = db.get(MaintenanceRecord, maintenance_id)
        equipment = db.get(Equipment, equipment_id)

        assert record.status == "Resolved"
        assert record.resolved_at is not None
        assert equipment.status == "Under Maintenance"

        second_record = db.scalars(
            select(MaintenanceRecord).where(
                MaintenanceRecord.equipment_id == equipment_id,
                MaintenanceRecord.status == "Open"
            )
        ).one()

        second_id = second_record.maintenance_id

        print("Equipment still under maintenance")

    result = resolve_maintenance(second_id)
    assert result == "Maintenance resolved successfully."

    with SessionLocal() as db:
        equipment = db.get(Equipment, equipment_id)
        assert equipment.status == "Available"
        print("Equipment is now available")

    result = resolve_maintenance(maintenance_id)
    assert result == "Error: maintenance already resolved"
    print(result)

    result = assign_maintenance(maintenance_id, admin_id)
    assert result == "Error: maintenance already resolved"
    print(result)



finally:
    with SessionLocal() as db:
        records = db.scalars(
            select(MaintenanceRecord).where(
                MaintenanceRecord.equipment_id == equipment_id
            )
        ).all()

        for record in records:
            db.delete(record)

        db.flush()
        db.delete(db.get(Equipment, equipment_id))
        db.flush()
        db.delete(db.get(Room, room_id))
        db.delete(db.get(AdminStaff, admin_id))
        db.commit()

print("All maintenance tests passed")
