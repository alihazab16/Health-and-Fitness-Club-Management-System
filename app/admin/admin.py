from sqlalchemy import select
from app.models.PTSession import PTSession

from datetime import datetime

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.equipment import Equipment
from app.models.maintenance_record import MaintenanceRecord

from app.models.fitness_class import FitnessClass
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability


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





def validate_class(
    db,
    admin_id: int,
    trainer_id: int,
    room_id: int,
    class_name: str,
    start_time: datetime,
    end_time: datetime,
    capacity: int,
    class_id: int | None = None
) -> str | None:

    if not class_name:
        return "Error: class name cannot be empty"

    if len(class_name) > 100:
        return "Error: class name is too long"

    if start_time >= end_time:
        return "Error: invalid class times"

    if capacity <= 0:
        return "Error: invalid class capacity"

    admin = db.get(AdminStaff, admin_id)
    trainer = db.get(Trainer, trainer_id)
    room = db.get(Room, room_id)

    if admin is None:
        return "Error: admin not found"

    if trainer is None:
        return "Error: trainer not found"

    if room is None:
        return "Error: room not found"

    if capacity > room.capacity:
        return "Error: class exceeds room capacity"

    # Check trainer availability
    availability = db.scalars(
        select(TrainerAvailability).where(
            TrainerAvailability.trainer_id == trainer_id,
            TrainerAvailability.start_time <= start_time,
            TrainerAvailability.end_time >= end_time
        )
    ).first()

    if availability is None:
        return "Error: trainer is not available"

    # Find overlapping classes
    conflicts = select(FitnessClass).where(
        FitnessClass.status != "Cancelled",
        FitnessClass.start_time < end_time,
        FitnessClass.end_time > start_time
    )

    if class_id is not None:
        conflicts = conflicts.where(
            FitnessClass.class_id != class_id
        )

    room_conflict = db.scalars(
        conflicts.where(FitnessClass.room_id == room_id)
    ).first()

    if room_conflict is not None:
        return "Error: room is already booked"

    trainer_conflict = db.scalars(
        conflicts.where(FitnessClass.trainer_id == trainer_id)
    ).first()

    if trainer_conflict is not None:
        return "Error: trainer is already booked"

    # Check for overlapping personal training sessions
    pt_conflicts = select(PTSession).where(
        PTSession.status == "Scheduled",
        PTSession.start_time < end_time,
        PTSession.end_time > start_time
    )

    room_conflict = db.scalars(
        pt_conflicts.where(PTSession.room_id == room_id)
    ).first()

    if room_conflict is not None:
        return "Error: room is booked for a PT session"

    trainer_conflict = db.scalars(
        pt_conflicts.where(PTSession.trainer_id == trainer_id)
    ).first()

    if trainer_conflict is not None:
        return "Error: trainer is booked for a PT session"

    return None


def create_class(
    admin_id: int,
    trainer_id: int,
    room_id: int,
    class_name: str,
    start_time: datetime,
    end_time: datetime,
    capacity: int
) -> str:

    class_name = class_name.strip()

    with SessionLocal() as db:
        error = validate_class(
            db, admin_id, trainer_id, room_id,
            class_name, start_time, end_time, capacity
        )

        if error is not None:
            return error

        fitness_class = FitnessClass(
            admin_id=admin_id,
            trainer_id=trainer_id,
            room_id=room_id,
            class_name=class_name,
            start_time=start_time,
            end_time=end_time,
            capacity=capacity,
            status="Scheduled"
        )

        db.add(fitness_class)
        db.commit()

        return "Fitness class created successfully."





def view_classes() -> list[FitnessClass]:

    with SessionLocal() as db:
        classes = db.scalars(
            select(FitnessClass).order_by(
                FitnessClass.start_time
            )
        ).all()

        return list(classes)




def cancel_class(class_id: int) -> str:

    with SessionLocal() as db:
        fitness_class = db.get(FitnessClass, class_id)

        if fitness_class is None:
            return "Error: class not found"

        if fitness_class.status == "Cancelled":
            return "Error: class already cancelled"

        fitness_class.status = "Cancelled"

        db.commit()

        return "Fitness class cancelled successfully."



def update_class(
    class_id: int,
    trainer_id: int,
    class_name: str,
    start_time: datetime,
    end_time: datetime,
    capacity: int
) -> str:

    class_name = class_name.strip()

    with SessionLocal() as db:
        fitness_class = db.get(FitnessClass, class_id)

        if fitness_class is None:
            return "Error: class not found"

        if fitness_class.status == "Cancelled":
            return "Error: class already cancelled"

        error = validate_class(
            db, fitness_class.admin_id,
            trainer_id, fitness_class.room_id,
            class_name, start_time, end_time,
            capacity, class_id
        )

        if error is not None:
            return error

        fitness_class.trainer_id = trainer_id
        fitness_class.class_name = class_name
        fitness_class.start_time = start_time
        fitness_class.end_time = end_time
        fitness_class.capacity = capacity

        db.commit()

        return "Fitness class updated successfully."





def change_class_room(class_id: int, room_id: int) -> str:

    with SessionLocal() as db:
        fitness_class = db.get(FitnessClass, class_id)

        if fitness_class is None:
            return "Error: class not found"

        if fitness_class.status == "Cancelled":
            return "Error: class already cancelled"

        error = validate_class(
            db, fitness_class.admin_id,
            fitness_class.trainer_id, room_id,
            fitness_class.class_name,
            fitness_class.start_time,
            fitness_class.end_time,
            fitness_class.capacity, class_id
        )

        if error is not None:
            return error

        fitness_class.room_id = room_id

        db.commit()

        return "Class room updated successfully."





def change_pt_session_room(session_id: int, room_id: int) -> str:

    with SessionLocal() as db:

        session = db.get(PTSession, session_id)

        if session is None:
            return "Error: PT session not found"

        if session.status != "Scheduled":
            return "Error: only scheduled sessions can be changed"

        if session.start_time <= datetime.now():
            return "Error: session has already started"

        room = db.get(Room, room_id)

        if room is None:
            return "Error: room not found"

        # Check for other PT sessions in the requested room
        pt_conflict = db.scalars(
            select(PTSession).where(
                PTSession.session_id != session_id,
                PTSession.room_id == room_id,
                PTSession.status == "Scheduled",
                PTSession.start_time < session.end_time,
                PTSession.end_time > session.start_time
            )
        ).first()

        if pt_conflict is not None:
            return "Error: room is booked for a PT session"

        # Check for overlapping fitness classes
        class_conflict = db.scalars(
            select(FitnessClass).where(
                FitnessClass.room_id == room_id,
                FitnessClass.status != "Cancelled",
                FitnessClass.start_time < session.end_time,
                FitnessClass.end_time > session.start_time
            )
        ).first()

        if class_conflict is not None:
            return "Error: room is booked for a fitness class"

        session.room_id = room_id

        db.commit()

        return "PT session room updated successfully."








