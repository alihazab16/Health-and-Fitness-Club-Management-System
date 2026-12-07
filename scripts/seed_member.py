
from datetime import date, datetime, timedelta

from sqlalchemy import select

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.class_registration import ClassRegistration
from app.models.fitness_class import FitnessClass
from app.models.member import Member
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability
from app.member import (
    register_member,
    set_fitness_goal,
    update_fitness_goal,
    view_fitness_goals,
    log_health_metric,
    book_pt_session,
    register_for_class,
    cancel_class_registration
)

# Sample data for the member part. Rows are added through the member
# functions, so every row passes the same checks as real input.
# Dates are relative to today, so booked sessions are always upcoming.

MEMBERS = [
    ("Ana", "Lee", "ana.lee@example.com", date(2000, 5, 1), "Female", "613-555-0101"),
    ("Ben", "Cho", "ben.cho@example.com", date(1995, 8, 20), "Male", None),
    ("Priya", "Sharma", "priya.sharma@example.com", date(1988, 3, 14), "Female", "613-555-0103"),
    ("Marcus", "Smith", "marcus.smith@example.com", date(1979, 11, 2), "Male", "613-555-0104"),
    ("Jordan", "Smithers", "jordan.smithers@example.com", date(2003, 7, 9), "Other", None),
]

# Trainers and rooms used for the sample PT sessions
TRAINERS = [("Maya", "Chen"), ("Leo", "Martin")]
ROOMS = [("PT Studio 1", 4), ("PT Studio 2", 4)]


def get_or_create_trainer(db, first_name: str, last_name: str) -> Trainer:
    # Reuse a trainer with this name if one already exists
    trainer = db.scalars(
        select(Trainer).where(
            Trainer.first_name == first_name,
            Trainer.last_name == last_name
        )
    ).first()

    if trainer is None:
        trainer = Trainer(first_name=first_name, last_name=last_name)
        db.add(trainer)
        db.flush()

    return trainer


def get_or_create_room(db, room_name: str, capacity: int) -> Room:
    # Reuse a room with this name if one already exists
    room = db.scalars(
        select(Room).where(Room.room_name == room_name)
    ).first()

    if room is None:
        room = Room(room_name=room_name, capacity=capacity)
        db.add(room)
        db.flush()

    return room


def add_availability(db, trainer_id: int, start_time: datetime, end_time: datetime):
    # Add the slot only if it does not overlap one the trainer already has
    overlap = db.scalar(
        select(TrainerAvailability.availability_id).where(
            TrainerAvailability.trainer_id == trainer_id,
            TrainerAvailability.start_time < end_time,
            TrainerAvailability.end_time > start_time
        ).limit(1)
    )

    if overlap is None:
        db.add(TrainerAvailability(
            trainer_id=trainer_id,
            start_time=start_time,
            end_time=end_time
        ))


def member_id_for(email: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Member.member_id).where(Member.email == email))


def seed_member_data():

    today = date.today()

    def on_day(days_from_today: int, hour: int) -> datetime:
        day = today + timedelta(days=days_from_today)
        return datetime(day.year, day.month, day.day, hour)

    # Stop if the sample members are already there
    if member_id_for(MEMBERS[0][2]) is not None:
        print("Member demonstration data already exists.")
        return

    # Trainers, rooms and 08:00-18:00 availability for the next 10 days
    with SessionLocal() as db:
        trainers = [get_or_create_trainer(db, *t) for t in TRAINERS]
        rooms = [get_or_create_room(db, *r) for r in ROOMS]

        for trainer in trainers:
            for days in range(1, 11):
                add_availability(db, trainer.trainer_id, on_day(days, 8), on_day(days, 18))

        db.commit()

        maya, leo = (t.trainer_id for t in trainers)
        studio1, studio2 = (r.room_id for r in rooms)

    # Members
    for member in MEMBERS:
        print(register_member(*member))

    ana, ben, priya, marcus, jordan = (member_id_for(m[2]) for m in MEMBERS)

    # Fitness goals
    print(set_fitness_goal(ana, "Weight", 63, "kg", today + timedelta(days=90)))
    print(set_fitness_goal(ana, "Body Fat", 22, "%"))
    print(set_fitness_goal(ben, "5K Run Time", 25, "min", today + timedelta(days=60)))
    print(set_fitness_goal(priya, "Resting Heart Rate", 60, "bpm"))
    print(set_fitness_goal(marcus, "Weight", 85, "kg", today + timedelta(days=120)))
    print(set_fitness_goal(jordan, "Body Fat", 18, "%", today + timedelta(days=180)))

    # Mark Ana's body fat goal as achieved
    body_fat_goal = next(g for g in view_fitness_goals(ana) if g.goal_type == "Body Fat")
    print(update_fitness_goal(ana, body_fat_goal.goal_id, status="Achieved"))

    # Health metrics: back-dated readings to show a history
    def days_ago(days: int) -> datetime:
        return on_day(-days, 8)

    print(log_health_metric(ana, weight_kg=68.4, height_cm=167, recorded_at=days_ago(60)))
    print(log_health_metric(ana, weight_kg=67.1, body_fat_pct=24.5, recorded_at=days_ago(30)))
    print(log_health_metric(ana, weight_kg=66.0, heart_rate_bpm=68, body_fat_pct=21.8, recorded_at=days_ago(2)))
    print(log_health_metric(ben, weight_kg=78.2, height_cm=180, heart_rate_bpm=64, recorded_at=days_ago(21)))
    print(log_health_metric(ben, weight_kg=77.5, heart_rate_bpm=61, recorded_at=days_ago(3)))
    print(log_health_metric(priya, height_cm=160, heart_rate_bpm=72, recorded_at=days_ago(14)))
    print(log_health_metric(priya, heart_rate_bpm=69, notes="after yoga", recorded_at=days_ago(1)))
    print(log_health_metric(marcus, weight_kg=92.3, height_cm=178, body_fat_pct=27.0, recorded_at=days_ago(45)))
    print(log_health_metric(marcus, weight_kg=90.1, recorded_at=days_ago(15)))
    print(log_health_metric(marcus, weight_kg=88.7, body_fat_pct=25.4, recorded_at=days_ago(1)))
    print(log_health_metric(jordan, weight_kg=61.0, height_cm=172, body_fat_pct=21.0, recorded_at=days_ago(5)))

    # Upcoming PT sessions (booked with all the booking checks)
    print(book_pt_session(ana, maya, studio1, on_day(2, 10), on_day(2, 11)))
    print(book_pt_session(ben, leo, studio2, on_day(2, 10), on_day(2, 11)))
    print(book_pt_session(marcus, maya, studio1, on_day(3, 15), on_day(3, 16)))
    print(book_pt_session(priya, leo, studio2, on_day(5, 9), on_day(5, 10)))

    print("Member demonstration data created successfully.")


# Group classes for the member demo: (name, trainer, room, days from today,
# start hour, capacity). Day -3 is a class that already took place.
CLASS_ROOMS = [("Group Studio", 20), ("Spin Room", 6)]

CLASSES = [
    ("Morning Yoga", ("Maya", "Chen"), "Group Studio", -3, 9, 15),
    ("HIIT Blast", ("Leo", "Martin"), "Group Studio", 1, 17, 12),
    ("Spin Express", ("Leo", "Martin"), "Spin Room", 3, 12, 3),
    ("Pilates Core", ("Maya", "Chen"), "Group Studio", 4, 10, 10),
]


def get_class_admin(db) -> AdminStaff:
    # Classes need an admin; reuse an existing one (for example from
    # seed_admin) and only create a coordinator if there is none.
    # sarah@example.com is not used here: seed_admin checks for it.
    admin = db.scalars(select(AdminStaff).order_by(AdminStaff.admin_id)).first()

    if admin is None:
        admin = AdminStaff(
            first_name="Class",
            last_name="Coordinator",
            email="classes@example.com"
        )
        db.add(admin)
        db.flush()

    return admin


def seed_class_data():

    today = date.today()

    def on_day(days_from_today: int, hour: int) -> datetime:
        day = today + timedelta(days=days_from_today)
        return datetime(day.year, day.month, day.day, hour)

    # Needs the sample members
    if member_id_for(MEMBERS[0][2]) is None:
        print("Run the member seed first.")
        return

    # Stop if the sample classes are already there
    with SessionLocal() as db:
        existing = db.scalar(
            select(FitnessClass.class_id).where(FitnessClass.class_name == CLASSES[0][0])
        )

    if existing is not None:
        print("Class demonstration data already exists.")
        return

    # Classes (normally created by the admin; added directly here as demo data)
    with SessionLocal() as db:
        admin = get_class_admin(db)
        rooms = {name: get_or_create_room(db, name, capacity) for name, capacity in CLASS_ROOMS}
        class_ids = {}

        for name, trainer_name, room_name, days, hour, capacity in CLASSES:
            trainer = get_or_create_trainer(db, *trainer_name)
            fitness_class = FitnessClass(
                class_name=name,
                trainer_id=trainer.trainer_id,
                room_id=rooms[room_name].room_id,
                admin_id=admin.admin_id,
                start_time=on_day(days, hour),
                end_time=on_day(days, hour + 1),
                capacity=capacity,
                status="Scheduled"
            )
            db.add(fitness_class)
            db.flush()
            class_ids[name] = fitness_class.class_id

        db.commit()

    ana, ben, priya, marcus, jordan = (member_id_for(m[2]) for m in MEMBERS)

    # Attendance for the class that already took place (inserted directly:
    # register_for_class only accepts upcoming classes)
    with SessionLocal() as db:
        for member_id in (ana, priya, jordan):
            db.add(ClassRegistration(
                member_id=member_id,
                class_id=class_ids["Morning Yoga"],
                registered_at=on_day(-5, 12)
            ))

        db.commit()

    print("Past class attendance recorded.")

    # Upcoming registrations through the member function (all checks apply)
    print(register_for_class(ana, class_ids["HIIT Blast"]))
    print(register_for_class(ben, class_ids["HIIT Blast"]))
    print(register_for_class(marcus, class_ids["HIIT Blast"]))

    # Spin Express: 2 of 3 seats taken, so one more fills it in the demo
    print(register_for_class(ben, class_ids["Spin Express"]))
    print(register_for_class(jordan, class_ids["Spin Express"]))

    print(register_for_class(priya, class_ids["Pilates Core"]))

    # A cancelled registration, kept as history
    print(register_for_class(marcus, class_ids["Pilates Core"]))
    print(cancel_class_registration(marcus, class_ids["Pilates Core"]))

    print("Class demonstration data created successfully.")


if __name__ == "__main__":
    seed_member_data()
    seed_class_data()
