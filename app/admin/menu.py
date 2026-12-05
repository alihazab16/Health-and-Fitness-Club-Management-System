
from datetime import datetime

from sqlalchemy import select, text
from app.models.PTSession import PTSession
from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.equipment import Equipment
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability

from app.admin.admin import (
    report_issue,
    view_maintenance_records,
    assign_maintenance,
    resolve_maintenance,
    create_class,
    view_classes,
    update_class,
    cancel_class,
    change_class_room,
    change_pt_session_room
)


def read_int(message):
    return int(input(message))


def read_time(message):
    return datetime.strptime(
        input(message).strip(), "%Y-%m-%d %H:%M"
    )


def view_admins():

    with SessionLocal() as db:
        admins = db.scalars(select(AdminStaff)).all()

        print("\nAdmins:")

        for admin in admins:
            print(admin.admin_id, admin.full_name)


def view_equipment():

    with SessionLocal() as db:
        equipment = db.scalars(select(Equipment)).all()

        print("\nEquipment:")

        for item in equipment:
            print(
                item.equipment_id,
                item.equipment_name,
                item.status
            )


def view_rooms():

    with SessionLocal() as db:
        rooms = db.scalars(select(Room)).all()

        print("\nRooms:")

        for room in rooms:
            print(
                room.room_id,
                room.room_name,
                "Capacity:", room.capacity
            )


def view_trainers():

    with SessionLocal() as db:
        trainers = db.scalars(select(Trainer)).all()

        print("\nTrainers:")

        for trainer in trainers:
            print(trainer.trainer_id, trainer.full_name)

        availability = db.scalars(
            select(TrainerAvailability).order_by(
                TrainerAvailability.start_time
            )
        ).all()

        print("\nTrainer availability:")

        for slot in availability:
            print(
                "Trainer:", slot.trainer_id,
                slot.start_time, "-", slot.end_time
            )


def display_maintenance():

    records = view_maintenance_records()

    if not records:
        print("No maintenance records found.")

    for record in records:
        print(
            "\nID:", record.maintenance_id,
            "\nEquipment ID:", record.equipment_id,
            "\nIssue:", record.issue_description,
            "\nStatus:", record.status,
            "\nReported at:", record.reported_at,
            "\nLogged by:", record.logged_by,
            "\nAssigned to:", record.assigned_to,
            "\nResolved at:", record.resolved_at
        )


def display_open_maintenance():

    with SessionLocal() as db:
        records = db.execute(text("""
            SELECT *
            FROM open_maintenance
            ORDER BY reported_at DESC
        """)).mappings().all()

        if not records:
            print("No unresolved maintenance records.")

        for record in records:
            print(
                "\nID:", record["maintenance_id"],
                "\nEquipment:", record["equipment_name"],
                "\nRoom:", record["room_name"],
                "\nIssue:", record["issue_description"],
                "\nStatus:", record["status"]
            )


def display_classes():

    classes = view_classes()

    if not classes:
        print("No fitness classes found.")

    for fitness_class in classes:
        print(
            "\nID:", fitness_class.class_id,
            "\nName:", fitness_class.class_name,
            "\nTrainer ID:", fitness_class.trainer_id,
            "\nRoom ID:", fitness_class.room_id,
            "\nStart:", fitness_class.start_time,
            "\nEnd:", fitness_class.end_time,
            "\nCapacity:", fitness_class.capacity,
            "\nStatus:", fitness_class.status
        )


def maintenance_menu():

    while True:
        print("\n--- Equipment Maintenance ---")
        print("1. Report equipment issue")
        print("2. View maintenance records")
        print("3. Assign maintenance")
        print("4. Resolve maintenance")
        print("5. View unresolved issues")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                view_admins()
                admin_id = read_int("Admin ID: ")

                view_equipment()
                equipment_id = read_int("Equipment ID: ")

                description = input("Issue description: ")

                print(report_issue(
                    admin_id, equipment_id, description
                ))

            elif choice == "2":
                display_maintenance()

            elif choice == "3":
                display_open_maintenance()
                maintenance_id = read_int("Maintenance ID: ")

                view_admins()
                admin_id = read_int("Assigned admin ID: ")

                print(assign_maintenance(
                    maintenance_id, admin_id
                ))

            elif choice == "4":
                display_open_maintenance()
                maintenance_id = read_int("Maintenance ID: ")

                print(resolve_maintenance(maintenance_id))

            elif choice == "5":
                display_open_maintenance()

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print("Error: enter a valid number")


def class_menu():

    while True:
        print("\n--- Fitness Class Management ---")
        print("1. Create class")
        print("2. View classes")
        print("3. Update class")
        print("4. Cancel class")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                view_admins()
                admin_id = read_int("Admin ID: ")

                view_trainers()
                trainer_id = read_int("Trainer ID: ")

                view_rooms()
                room_id = read_int("Room ID: ")

                name = input("Class name: ")
                start = read_time("Start (YYYY-MM-DD HH:MM): ")
                end = read_time("End (YYYY-MM-DD HH:MM): ")
                capacity = read_int("Capacity: ")

                print(create_class(
                    admin_id, trainer_id, room_id,
                    name, start, end, capacity
                ))

            elif choice == "2":
                display_classes()

            elif choice == "3":
                display_classes()
                class_id = read_int("Class ID: ")

                view_trainers()
                trainer_id = read_int("Trainer ID: ")

                name = input("Class name: ")
                start = read_time("Start (YYYY-MM-DD HH:MM): ")
                end = read_time("End (YYYY-MM-DD HH:MM): ")
                capacity = read_int("Capacity: ")

                print(update_class(
                    class_id, trainer_id,
                    name, start, end, capacity
                ))

            elif choice == "4":
                display_classes()
                class_id = read_int("Class ID: ")

                print(cancel_class(class_id))

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print("Error: invalid number or date format")



def display_pt_sessions():

    with SessionLocal() as db:
        sessions = db.scalars(
            select(PTSession).where(
                PTSession.status == "Scheduled",
                PTSession.start_time > datetime.now()
            ).order_by(PTSession.start_time)
        ).all()

        if not sessions:
            print("No upcoming PT sessions found.")

        for session in sessions:
            print(
                "\nSession ID:", session.session_id,
                "\nMember ID:", session.member_id,
                "\nTrainer ID:", session.trainer_id,
                "\nRoom ID:", session.room_id,
                "\nStart:", session.start_time,
                "\nEnd:", session.end_time,
                "\nStatus:", session.status
            )


def room_menu():

    while True:
        print("\n--- Room Booking ---")
        print("1. View rooms")
        print("2. Change fitness class room")
        print("3. Change PT session room")
        print("4. View upcoming PT sessions")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                view_rooms()

            elif choice == "2":
                display_classes()
                class_id = read_int("Class ID: ")

                view_rooms()
                room_id = read_int("New room ID: ")

                print(change_class_room(class_id, room_id))

            elif choice == "3":
                display_pt_sessions()
                session_id = read_int("PT session ID: ")

                view_rooms()
                room_id = read_int("New room ID: ")

                print(change_pt_session_room(
                    session_id, room_id
                ))

            elif choice == "4":
                display_pt_sessions()

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print("Error: enter a valid number")



def admin_menu():

    while True:
        print("\n================================")
        print("      ADMIN MANAGEMENT MENU")
        print("================================")
        print("1. Equipment Maintenance")
        print("2. Fitness Class Management")
        print("3. Room Booking")
        print("0. Exit")

        choice = input("Enter choice: ").strip()

        if choice == "1":
            maintenance_menu()

        elif choice == "2":
            class_menu()

        elif choice == "3":
            room_menu()

        elif choice == "0":
            return

        else:
            print("Invalid choice.")


if __name__ == "__main__":
    admin_menu()


