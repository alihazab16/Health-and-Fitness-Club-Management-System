
from datetime import datetime

from sqlalchemy import select

from app.database import SessionLocal
from app.models.trainer import Trainer

from app.trainer.trainer import (
    set_availability,
    view_schedule,
    lookup_member
)


def read_int(message):
    return int(input(message))


def read_time(message):
    return datetime.strptime(
        input(message).strip(),
        "%Y-%m-%d %H:%M"
    )


def show_trainers():

    with SessionLocal() as db:
        trainers = db.scalars(
            select(Trainer).order_by(Trainer.trainer_id)
        ).all()

        print("\n--- Available Trainers ---")

        if not trainers:
            print("No trainers found.")
            return False

        for trainer in trainers:
            print(
                f"ID: {trainer.trainer_id} | "
                f"Name: {trainer.full_name}"
            )

        return True


def show_schedule(trainer_id):

    sessions = view_schedule(trainer_id)

    print("\n--- Your PT Schedule ---")

    if not sessions:
        print("No sessions found.")
        return

    for session in sessions:
        print(
            f"\nSession ID: {session.session_id}"
            f"\nMember ID: {session.member_id}"
            f"\nRoom ID: {session.room_id}"
            f"\nStart: {session.start_time}"
            f"\nEnd: {session.end_time}"
            f"\nStatus: {session.status}"
        )


def search_member():

    last_name = input("\nEnter member's last name: ").strip()

    members = lookup_member(last_name)

    print("\n--- Member Search Results ---")

    if not members:
        print("No members found.")
        return

    for member in members:
        print(
            f"\nMember ID: {member.member_id}"
            f"\nName: {member.full_name}"
            f"\nEmail: {member.email}"
        )


def set_trainer_availability(trainer_id):

    print("\n--- Set Availability ---")
    print("Enter dates in YYYY-MM-DD HH:MM format.")

    try:
        start_time = read_time("Start time: ")
        end_time = read_time("End time: ")

        result = set_availability(
            trainer_id,
            start_time,
            end_time
        )

        print(result)

    except ValueError:
        print("Error: invalid date or time format.")


def trainer_home_menu(trainer_id, trainer_name):

    while True:
        print("\n================================")
        print(f"       TRAINER MENU")
        print(f"       Welcome, {trainer_name}")
        print("================================")
        print("1. Set availability")
        print("2. View my schedule")
        print("3. Look up a member")
        print("0. Back")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                set_trainer_availability(trainer_id)

            elif choice == "2":
                show_schedule(trainer_id)

            elif choice == "3":
                search_member()

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print("Error: enter a valid number.")


def trainer_menu():

    while True:
        print("\n================================")
        print("          TRAINER LOGIN")
        print("================================")

        if not show_trainers():
            return

        print("\n0. Back")

        try:
            trainer_id = read_int("\nEnter your Trainer ID: ")

            if trainer_id == 0:
                return

            with SessionLocal() as db:
                trainer = db.get(Trainer, trainer_id)

                if trainer is None:
                    print("Error: trainer not found.")
                    continue

                trainer_name = trainer.full_name

            trainer_home_menu(trainer_id, trainer_name)

        except ValueError:
            print("Error: enter a valid Trainer ID.")


if __name__ == "__main__":
    trainer_menu()
