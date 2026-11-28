from sqlalchemy import select


from datetime import datetime

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.equipment import Equipment
from app.models.maintenance_record import MaintenanceRecord


def report_issue(
    admin_id: int,
    equipment_id: int,
    issue_description: str
) -> str:

    issue_description = issue_description.strip()

    if not issue_description:
        return "Error: issue description cannot be empty"

    if len(issue_description) > 255:
        return "Error: issue description is too long"

    with SessionLocal() as db:

        # Check if the admin exists
        admin = db.get(AdminStaff, admin_id)

        if admin is None:
            return "Error: admin not found"

        # Check if the equipment exists
        equipment = db.get(Equipment, equipment_id)

        if equipment is None:
            return "Error: equipment not found"

        record = MaintenanceRecord(
            equipment_id=equipment_id,
            logged_by=admin_id,
            issue_description=issue_description,
            reported_at=datetime.now(),
            status="Open"
        )

        equipment.status = "Under Maintenance"

        db.add(record)
        db.commit()

        return "Equipment issue reported successfully."



def view_maintenance_records() -> list[MaintenanceRecord]:

    with SessionLocal() as db:
        records = db.scalars(
            select(MaintenanceRecord).order_by(
                MaintenanceRecord.reported_at.desc()
            )
        ).all()

        return list(records)



def assign_maintenance(
    maintenance_id: int,
    admin_id: int
) -> str:

    with SessionLocal() as db:
        record = db.get(MaintenanceRecord, maintenance_id)

        if record is None:
            return "Error: maintenance record not found"

        if record.status == "Resolved":
            return "Error: maintenance already resolved"

        admin = db.get(AdminStaff, admin_id)

        if admin is None:
            return "Error: admin not found"

        record.assigned_to = admin_id
        record.status = "In Progress"

        db.commit()

        return "Maintenance assigned successfully."



def resolve_maintenance(maintenance_id: int) -> str:

    with SessionLocal() as db:
        record = db.get(MaintenanceRecord, maintenance_id)

        if record is None:
            return "Error: maintenance record not found"

        if record.status == "Resolved":
            return "Error: maintenance already resolved"

        record.status = "Resolved"
        record.resolved_at = datetime.now()

        db.flush()

        # Check if the equipment has other unresolved issues
        remaining = db.scalars(
            select(MaintenanceRecord).where(
                MaintenanceRecord.equipment_id == record.equipment_id,
                MaintenanceRecord.status != "Resolved"
            )
        ).first()

        if remaining is None:
            equipment = db.get(Equipment, record.equipment_id)
            equipment.status = "Available"

        db.commit()

        return "Maintenance resolved successfully."



