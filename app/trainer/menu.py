
from datetime import datetime

from sqlalchemy import select

from app.database import SessionLocal
from app.models.trainer import Trainer
from app.trainer.trainer import (
    set_availability,
    view_schedule,
    view_trainer_classes,
    lookup_member
)
from app.member.member import (
    view_fitness_goals,
    get_latest_health_metric
)


def read_int(message):
    return int(input(message).strip())


def read_time(message):
    return datetime.strptime(
        input(message).strip(), "%Y-%m-%d %H:%M"
    )


def choose_trainer():
    """Display trainers and let the user select the trainer using the menu."""
    with SessionLocal() as db:
        trainers = db.scalars(
            select(Trainer).order_by(Trainer.trainer_id)
        ).all()

        print("\nAvailable trainers:")

        if not trainers:
            print("No trainers found. Add a trainer before using this menu.")
            return None

        for trainer in trainers:
            print(f"{trainer.trainer_id}. {trainer.full_name}")

        try:
            trainer_id = read_int("\nEnter your trainer ID: ")
        except ValueError:
            print("Error: enter a valid trainer ID.")
            return None

        trainer = db.get(Trainer, trainer_id)

        if trainer is None:
            print("Error: trainer not found.")
            return None

        return trainer.trainer_id, trainer.full_name


def display_schedule(trainer_id):
    sessions = view_schedule(trainer_id)
    classes = view_trainer_classes(trainer_id)

    print("\n--- Your Personal Training Sessions ---")

    if not sessions:
        print("No personal training sessions found.")

    for session in sessions:
        print(
            f"\nSession ID: {session.session_id}"
            f"\nMember ID: {session.member_id}"
            f"\nRoom ID: {session.room_id}"
            f"\nStart: {session.start_time:%Y-%m-%d %H:%M}"
            f"\nEnd: {session.end_time:%Y-%m-%d %H:%M}"
            f"\nStatus: {session.status}"
        )

    print("\n--- Your Fitness Classes ---")

    if not classes:
        print("No assigned fitness classes found.")

    for fitness_class in classes:
        print(
            f"\nClass ID: {fitness_class.class_id}"
            f"\nClass name: {fitness_class.class_name}"
            f"\nRoom ID: {fitness_class.room_id}"
            f"\nStart: {fitness_class.start_time:%Y-%m-%d %H:%M}"
            f"\nEnd: {fitness_class.end_time:%Y-%m-%d %H:%M}"
            f"\nCapacity: {fitness_class.capacity}"
            f"\nStatus: {fitness_class.status}"
        )


def availability_menu(trainer_id):
    print("\n--- Set Availability ---")
    print("Enter dates and times using YYYY-MM-DD HH:MM.")

    start_time = read_time("Start time: ")
    end_time = read_time("End time: ")

    print(set_availability(trainer_id, start_time, end_time))


def member_lookup_menu():
    last_name = input("\nEnter the member's last name: ").strip()

    if not last_name:
        print("Please enter a last name.")
        return

    members = lookup_member(last_name)

    print("\n--- Member Search Results ---")

    if not members:
        print("No members found with that last name.")
        return

    for member in members:
        print(
            f"\nMember ID: {member.member_id}"
            f"\nName: {member.full_name}"
            f"\nEmail: {member.email}"
            f"\nPhone: {member.phone or 'Not provided'}"
        )

        # Get the member's fitness goals
        goals = view_fitness_goals(member.member_id)

        # Find the active goal
        active_goal = next(
            (goal for goal in goals if goal.status == "Active"),
            None
        )

        print("\nCurrent Fitness Goal:")

        if active_goal:
            print(
                f"{active_goal.goal_type}: "
                f"{active_goal.target_value} {active_goal.unit}"
            )
        else:
            print("No active fitness goal found.")

        # Get the member's latest health measurement
        latest_metric = get_latest_health_metric(member.member_id)

        print("\nLatest Health Metric:")

        if latest_metric:
            print(f"Recorded at: {latest_metric.recorded_at}")

            if latest_metric.weight_kg is not None:
                print(f"Weight: {latest_metric.weight_kg} kg")

            if latest_metric.height_cm is not None:
                print(f"Height: {latest_metric.height_cm} cm")

            if latest_metric.heart_rate_bpm is not None:
                print(f"Heart rate: {latest_metric.heart_rate_bpm} bpm")

            if latest_metric.body_fat_pct is not None:
                print(f"Body fat: {latest_metric.body_fat_pct}%")

            if latest_metric.notes:
                print(f"Notes: {latest_metric.notes}")

        else:
            print("No health measurements found.")


def trainer_menu():
    selected = choose_trainer()

    if selected is None:
        return

    trainer_id, trainer_name = selected
    print(f"\nWelcome, {trainer_name}!")

    while True:
        print("\n================================")
        print("          TRAINER MENU")
        print("================================")
        print("1. Set availability")
        print("2. View my schedule")
        print("3. Look up a member")
        print("0. Back to main menu")

        choice = input("Enter choice: ").strip()

        try:
            if choice == "1":
                availability_menu(trainer_id)

            elif choice == "2":
                display_schedule(trainer_id)

            elif choice == "3":
                member_lookup_menu()

            elif choice == "0":
                return

            else:
                print("Invalid choice.")

        except ValueError:
            print("Error: check that your ID and date/time format are valid.")
            print("Date/time format: YYYY-MM-DD HH:MM")


if __name__ == "__main__":
    trainer_menu()
