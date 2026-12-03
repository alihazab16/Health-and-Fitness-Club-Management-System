from datetime import datetime

from sqlalchemy import select

from app.database import SessionLocal
from app.models.member import Member
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability

from app.member.member import (
    GENDERS,
    GOAL_STATUSES,
    register_member,
    update_member_profile,
    set_fitness_goal,
    update_fitness_goal,
    view_fitness_goals,
    log_health_metric,
    view_health_history,
    book_pt_session,
    reschedule_pt_session,
    cancel_pt_session,
    view_my_pt_sessions
)

INPUT_HELP = (
    "Error: invalid input (numbers like 12 or 65.5, "
    "dates as YYYY-MM-DD, times as YYYY-MM-DD HH:MM)"
)


# ---------- Input helpers ----------

def read_int(message):
    return int(input(message))


def read_date(message):
    return datetime.strptime(input(message).strip(), "%Y-%m-%d").date()


def read_time(message):
    return datetime.strptime(input(message).strip(), "%Y-%m-%d %H:%M")


def read_optional(message):
    # Blank input means "skip / keep the current value"
    value = input(message).strip()
    return value or None


def read_optional_int(message):
    value = read_optional(message)
    return int(value) if value is not None else None


def read_optional_date(message):
    value = read_optional(message)
    return datetime.strptime(value, "%Y-%m-%d").date() if value is not None else None


# ---------- Display helpers ----------

def show_profile(member_id):

    with SessionLocal() as db:
        member = db.get(Member, member_id)

        print("\nProfile:")
        print("  ID:           ", member.member_id)
        print("  Name:         ", member.full_name)
        print("  Email:        ", member.email)
        print("  Phone:        ", member.phone or "-")
        print("  Date of birth:", member.date_of_birth, f"(age {member.age})")
        print("  Gender:       ", member.gender)
        print("  Member since: ", member.registered_on)


def show_goals(member_id):

    goals = view_fitness_goals(member_id)

    print("\nYour goals:")

    if not goals:
        print("  (none)")

    for goal in goals:
        print(
            f"  #{goal.goal_id} {goal.goal_type}: {goal.target_value} {goal.unit}"
            f" | {goal.status} | from {goal.start_date}"
            f" to {goal.target_date or 'open-ended'}"
        )


def show_history(member_id):

    history = view_health_history(member_id)

    print("\nHealth history (oldest first):")

    if not history:
        print("  (no readings yet)")

    for h in history:
        print(
            f"  {h.recorded_at:%Y-%m-%d %H:%M}"
            f" | weight {h.weight_kg or '-'} kg"
            f" | height {h.height_cm or '-'} cm"
            f" | heart rate {h.heart_rate_bpm or '-'} bpm"
            f" | body fat {h.body_fat_pct or '-'} %"
            + (f" | {h.notes}" if h.notes else "")
        )


def show_sessions(member_id):

    rows = view_my_pt_sessions(member_id)

    print("\nYour upcoming PT sessions:")

    if not rows:
        print("  (none)")

    for row in rows:
        s = row.PTSession
        print(
            f"  #{s.session_id} {s.start_time:%Y-%m-%d %H:%M}-{s.end_time:%H:%M}"
            f" with {row.Trainer.full_name} in {row.Room.room_name}"
        )


def show_trainer_availability():

    with SessionLocal() as db:

        # Upcoming availability slots with the trainer's name
        rows = db.execute(
            select(TrainerAvailability, Trainer)
            .join(Trainer, TrainerAvailability.trainer_id == Trainer.trainer_id)
            .where(TrainerAvailability.end_time > datetime.now())
            .order_by(Trainer.trainer_id, TrainerAvailability.start_time)
        ).all()

        print("\nTrainer availability:")

        if not rows:
            print("  (no upcoming availability)")

        for row in rows:
            a = row.TrainerAvailability
            print(
                f"  Trainer {row.Trainer.trainer_id} {row.Trainer.full_name}:"
                f" {a.start_time:%Y-%m-%d %H:%M} to {a.end_time:%Y-%m-%d %H:%M}"
            )


def show_rooms():

    with SessionLocal() as db:
        rooms = db.scalars(select(Room).order_by(Room.room_id)).all()

        print("\nRooms:")

        for room in rooms:
            print(f"  {room.room_id} {room.room_name} (capacity {room.capacity})")


# ---------- Menus ----------

def register_flow():

    print("\n--- Register ---")
    first_name = input("First name: ")
    last_name = input("Last name: ")
    email = input("Email: ")
    phone = read_optional("Phone (optional): ")
    date_of_birth = read_date("Date of birth (YYYY-MM-DD): ")
    gender = input("Gender (" + " / ".join(GENDERS) + "): ").strip()

    print(register_member(
        first_name, last_name, email, date_of_birth, gender, phone
    ))


def login_flow():

    email = input("\nEmail: ").strip().lower()

    with SessionLocal() as db:
        member = db.scalars(
            select(Member).where(Member.email == email)
        ).first()

    if member is None:
        print("Error: no member with that email")
        return

    print(f"Welcome, {member.full_name}!")
    member_home_menu(member.member_id)


def profile_menu(member_id):

    while True:
        show_profile(member_id)
        print("\n--- Profile ---")
        print("1. Update details")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                print("Leave a field blank to keep it.")
                first_name = read_optional("First name: ")
                last_name = read_optional("Last name: ")
                email = read_optional("Email: ")
                phone = read_optional("Phone ('-' to remove): ")
                date_of_birth = read_optional_date("Date of birth (YYYY-MM-DD): ")
                gender = read_optional("Gender (" + " / ".join(GENDERS) + "): ")

                if phone == "-":
                    phone = ""

                print(update_member_profile(
                    member_id, first_name, last_name, email,
                    phone, date_of_birth, gender
                ))

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print(INPUT_HELP)


def goals_menu(member_id):

    while True:
        print("\n--- Fitness Goals ---")
        print("1. View goals")
        print("2. Set a new goal")
        print("3. Update a goal")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                show_goals(member_id)

            elif choice == "2":
                goal_type = input("Goal type (e.g. Weight, Body Fat): ")
                target_value = input("Target value: ")
                unit = input("Unit (e.g. kg, %): ")
                target_date = read_optional_date("Target date (YYYY-MM-DD, optional): ")

                print(set_fitness_goal(
                    member_id, goal_type, target_value, unit, target_date
                ))

            elif choice == "3":
                show_goals(member_id)
                goal_id = read_int("Goal ID: ")
                print("Leave a field blank to keep it.")
                target_value = read_optional("New target value: ")
                target_date = read_optional_date("New target date (YYYY-MM-DD): ")
                status = read_optional("New status (" + " / ".join(GOAL_STATUSES) + "): ")

                print(update_fitness_goal(
                    member_id, goal_id, target_value, target_date, status
                ))

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print(INPUT_HELP)


def health_menu(member_id):

    while True:
        print("\n--- Health Metrics ---")
        print("1. Log a new reading")
        print("2. View history")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                print("Leave a measurement blank to skip it.")
                weight = read_optional("Weight (kg): ")
                height = read_optional("Height (cm): ")
                heart_rate = read_optional_int("Heart rate (bpm): ")
                body_fat = read_optional("Body fat (%): ")
                notes = read_optional("Notes: ")

                print(log_health_metric(
                    member_id, weight, height, heart_rate, body_fat, notes
                ))

            elif choice == "2":
                show_history(member_id)

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print(INPUT_HELP)


def pt_menu(member_id):

    while True:
        print("\n--- Personal Training ---")
        print("1. View upcoming sessions")
        print("2. Book a session")
        print("3. Reschedule a session")
        print("4. Cancel a session")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                show_sessions(member_id)

            elif choice == "2":
                show_trainer_availability()
                trainer_id = read_int("Trainer ID: ")

                show_rooms()
                room_id = read_int("Room ID: ")

                start_time = read_time("Start (YYYY-MM-DD HH:MM): ")
                end_time = read_time("End (YYYY-MM-DD HH:MM): ")

                print(book_pt_session(
                    member_id, trainer_id, room_id, start_time, end_time
                ))

            elif choice == "3":
                show_sessions(member_id)
                session_id = read_int("Session ID: ")

                start_time = read_time("New start (YYYY-MM-DD HH:MM): ")
                end_time = read_time("New end (YYYY-MM-DD HH:MM): ")

                show_rooms()
                room_id = read_optional_int("New room ID (blank = same room): ")

                print(reschedule_pt_session(
                    member_id, session_id, start_time, end_time, room_id
                ))

            elif choice == "4":
                show_sessions(member_id)
                session_id = read_int("Session ID: ")

                print(cancel_pt_session(member_id, session_id))

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print(INPUT_HELP)


def member_home_menu(member_id):

    while True:
        print("\n--- Member Home ---")
        print("1. Profile")
        print("2. Fitness Goals")
        print("3. Health Metrics")
        print("4. Personal Training")
        print("0. Log out")

        choice = input("Enter choice: ").strip()

        if choice == "1":
            profile_menu(member_id)

        elif choice == "2":
            goals_menu(member_id)

        elif choice == "3":
            health_menu(member_id)

        elif choice == "4":
            pt_menu(member_id)

        elif choice == "0":
            return

        else:
            print("Invalid choice.")


def member_menu():

    while True:
        print("\n================================")
        print("          MEMBER MENU")
        print("================================")
        print("1. Register")
        print("2. Log in")
        print("0. Exit")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                register_flow()

            elif choice == "2":
                login_flow()

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print(INPUT_HELP)


if __name__ == "__main__":
    member_menu()
