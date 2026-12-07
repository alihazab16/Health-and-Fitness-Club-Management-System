
from datetime import date, datetime, timedelta

from sqlalchemy import delete, or_, select

from app.database import SessionLocal
from app.models.admin_staff import AdminStaff
from app.models.fitness_class import FitnessClass
from app.models.member import Member
from app.models.PTSession import PTSession
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability
from app.member import (
    register_member,
    update_member_profile,
    set_fitness_goal,
    update_fitness_goal,
    view_fitness_goals,
    log_health_metric,
    view_health_history,
    get_latest_health_metric,
    book_pt_session,
    reschedule_pt_session,
    cancel_pt_session,
    view_my_pt_sessions,
    view_available_classes,
    register_for_class,
    cancel_class_registration,
    view_my_classes,
    get_dashboard
)
from app.models.class_registration import ClassRegistration


# Every test member uses this email domain so they can be removed afterwards
TEST_DOMAIN = "@test.member"

# Test trainers and rooms are marked by these names
TEST_TRAINER_LAST_NAME = "MemberTest"
TEST_ROOM_PREFIX = "Member Test Room"


def clean_up():
    with SessionLocal() as db:
        test_members = select(Member.member_id).where(
            Member.email.like("%" + TEST_DOMAIN)
        )
        test_trainers = select(Trainer.trainer_id).where(
            Trainer.last_name == TEST_TRAINER_LAST_NAME
        )
        test_rooms = select(Room.room_id).where(
            Room.room_name.like(TEST_ROOM_PREFIX + "%")
        )

        # PT sessions first: they reference members, trainers and rooms
        db.execute(delete(PTSession).where(or_(
            PTSession.member_id.in_(test_members),
            PTSession.trainer_id.in_(test_trainers),
            PTSession.room_id.in_(test_rooms)
        )))
        # Classes next: they reference trainers, rooms and admins
        db.execute(delete(FitnessClass).where(or_(
            FitnessClass.trainer_id.in_(test_trainers),
            FitnessClass.room_id.in_(test_rooms)
        )))
        db.execute(delete(TrainerAvailability).where(
            TrainerAvailability.trainer_id.in_(test_trainers)
        ))
        db.execute(delete(Trainer).where(Trainer.last_name == TEST_TRAINER_LAST_NAME))
        db.execute(delete(Room).where(Room.room_name.like(TEST_ROOM_PREFIX + "%")))
        db.execute(delete(AdminStaff).where(AdminStaff.email.like("%" + TEST_DOMAIN)))

        # Test members; their goals and metrics go too (ON DELETE CASCADE)
        db.execute(delete(Member).where(Member.email.like("%" + TEST_DOMAIN)))
        db.commit()


def member_id_for(email: str) -> int:
    # Find a test member's id from their email
    with SessionLocal() as db:
        return db.scalar(select(Member.member_id).where(Member.email == email))


def show_member(member_id: int):
    # Print the stored profile
    with SessionLocal() as db:
        m = db.get(Member, member_id)
        print(f"   -> {m.full_name}, {m.email}, phone={m.phone}, "
              f"born {m.date_of_birth}, age {m.age}, {m.gender}")


clean_up()


# ---------- User registration ----------

print("\n== Register member ==")

# Success: new member
print(register_member(
    "Ana", "Lee", "ana" + TEST_DOMAIN, date(2000, 5, 1), "Female", "613-555-0101"
))

# Duplicate email (different capitalisation is still the same email)
print(register_member(
    "Ann", "Lee", "ANA" + TEST_DOMAIN, date(1999, 1, 1), "Female"
))

# Missing required field
print(register_member(
    "", "Lee", "noname" + TEST_DOMAIN, date(2000, 5, 1), "Female"
))

# Invalid gender
print(register_member(
    "Sam", "Roy", "sam" + TEST_DOMAIN, date(2000, 5, 1), "X"
))

# Date of birth in the future
print(register_member(
    "Sam", "Roy", "sam" + TEST_DOMAIN, date(2030, 1, 1), "Male"
))


# ---------- Profile management ----------

print("\n== Update profile ==")

# A second member, so we can try to steal their email
print(register_member(
    "Ben", "Cho", "ben" + TEST_DOMAIN, date(1995, 8, 20), "Male"
))

ana_id = member_id_for("ana" + TEST_DOMAIN)

# Success: change last name and phone
print(update_member_profile(ana_id, last_name="Lee-Park", phone="613-555-0199"))
show_member(ana_id)

# Success: clear the phone number
print(update_member_profile(ana_id, phone=""))
show_member(ana_id)

# Email already used by another member
print(update_member_profile(ana_id, email="ben" + TEST_DOMAIN))

# Member does not exist
print(update_member_profile(999999, first_name="Ghost"))

# Empty first name
print(update_member_profile(ana_id, first_name="   "))

# Invalid gender
print(update_member_profile(ana_id, gender="X"))

# Nothing to change
print(update_member_profile(ana_id))


# ---------- Fitness goals ----------

print("\n== Fitness goals ==")

ben_id = member_id_for("ben" + TEST_DOMAIN)

# Success: two goals for Ana, one for Ben
print(set_fitness_goal(ana_id, "Weight", 65.5, "kg", date.today() + timedelta(days=90)))
print(set_fitness_goal(ana_id, "Body Fat", "22", "%"))
print(set_fitness_goal(ben_id, "5K Run Time", 25, "min"))

# Goal for a member who does not exist
print(set_fitness_goal(999999, "Weight", 70, "kg"))

# Target value not positive
print(set_fitness_goal(ana_id, "Weight", -3, "kg"))

# Target date in the past
print(set_fitness_goal(ana_id, "Weight", 60, "kg", date(2020, 1, 1)))

weight_goal, fat_goal = sorted(
    (g for g in view_fitness_goals(ana_id)), key=lambda g: g.goal_id
)
ben_goal = view_fitness_goals(ben_id)[0]

# Success: change the target, then mark a goal achieved
print(update_fitness_goal(ana_id, weight_goal.goal_id, target_value=63))
print(update_fitness_goal(ana_id, fat_goal.goal_id, status="Achieved"))

# Changing a goal that is no longer active
print(update_fitness_goal(ana_id, fat_goal.goal_id, target_value=20))

# Changing another member's goal
print(update_fitness_goal(ana_id, ben_goal.goal_id, status="Abandoned"))

# Invalid status
print(update_fitness_goal(ana_id, weight_goal.goal_id, status="Done"))

# View goals: active first
for g in view_fitness_goals(ana_id):
    print(f"   -> #{g.goal_id} {g.goal_type}: {g.target_value} {g.unit}, "
          f"{g.status}, {g.start_date} to {g.target_date}")


# ---------- Health history ----------

print("\n== Health history ==")

# Success: two back-dated readings and one taken now
print(log_health_metric(ana_id, weight_kg=68.4, height_cm=167, recorded_at=datetime(2026, 10, 1, 8, 0)))
print(log_health_metric(ana_id, weight_kg=67.1, body_fat_pct=24.5, recorded_at=datetime(2026, 11, 1, 8, 0)))
print(log_health_metric(ana_id, weight_kg=66.0, heart_rate_bpm=68, notes="after warm-up"))

# Same member, same time: rejected by the weak entity's primary key
print(log_health_metric(ana_id, weight_kg=99, recorded_at=datetime(2026, 11, 1, 8, 0)))

# No measurements
print(log_health_metric(ana_id, notes="forgot to weigh in"))

# Out-of-range values
print(log_health_metric(ana_id, heart_rate_bpm=400))
print(log_health_metric(ana_id, weight_kg="heavy"))

# Reading time in the future
print(log_health_metric(ana_id, weight_kg=65, recorded_at=datetime.now() + timedelta(days=1)))

# Member does not exist
print(log_health_metric(999999, weight_kg=70))

# History: every reading kept, oldest first
for h in view_health_history(ana_id):
    print(f"   -> {h.recorded_at:%Y-%m-%d %H:%M}  weight={h.weight_kg} height={h.height_cm} "
          f"hr={h.heart_rate_bpm} fat={h.body_fat_pct} notes={h.notes}")

# Latest reading only
latest = get_latest_health_metric(ana_id)
print(f"Latest: {latest.recorded_at:%Y-%m-%d %H:%M}, weight {latest.weight_kg} kg")

# Member with no readings
print("Latest for Ben:", get_latest_health_metric(ben_id))


# ---------- PT session booking ----------

print("\n== Book PT session ==")

# Test trainers, rooms and availability (9:00-17:00, one week from today)
day = datetime.combine(date.today() + timedelta(days=7), datetime.min.time())

def at(hour: int, minute: int = 0) -> datetime:
    return day.replace(hour=hour, minute=minute)

with SessionLocal() as db:
    t1 = Trainer(first_name="Tara", last_name=TEST_TRAINER_LAST_NAME)
    t2 = Trainer(first_name="Omar", last_name=TEST_TRAINER_LAST_NAME)
    r1 = Room(room_name=TEST_ROOM_PREFIX + " A", capacity=5)
    r2 = Room(room_name=TEST_ROOM_PREFIX + " B", capacity=5)
    db.add_all([t1, t2, r1, r2])
    db.flush()
    db.add_all([
        TrainerAvailability(trainer_id=t1.trainer_id, start_time=at(9), end_time=at(17)),
        TrainerAvailability(trainer_id=t2.trainer_id, start_time=at(9), end_time=at(17))
    ])
    db.commit()
    t1_id, t2_id, r1_id, r2_id = t1.trainer_id, t2.trainer_id, r1.room_id, r2.room_id

# Success: Ana with Tara in room A, 10:00-11:00
print(book_pt_session(ana_id, t1_id, r1_id, at(10), at(11)))

# Trainer already busy (Tara, overlapping time)
print(book_pt_session(ben_id, t1_id, r2_id, at(10, 30), at(11, 30)))

# Room already booked (room A, overlapping time)
print(book_pt_session(ben_id, t2_id, r1_id, at(10, 30), at(11, 30)))

# Member already busy (Ana, overlapping time)
print(book_pt_session(ana_id, t2_id, r2_id, at(10, 30), at(11, 30)))

# Success: Ben with Omar in room B at the same time (nothing shared)
print(book_pt_session(ben_id, t2_id, r2_id, at(10, 30), at(11, 30)))

# Success: back-to-back session right after Ana's first one
print(book_pt_session(ana_id, t1_id, r1_id, at(11), at(12)))

# Outside the trainer's availability (runs past 17:00)
print(book_pt_session(ana_id, t1_id, r1_id, at(16, 30), at(17, 30)))

# In the past
print(book_pt_session(ana_id, t1_id, r1_id, datetime(2026, 1, 5, 10), datetime(2026, 1, 5, 11)))

# End before start
print(book_pt_session(ana_id, t1_id, r1_id, at(14), at(13)))

# Trainer does not exist
print(book_pt_session(ana_id, 999999, r1_id, at(14), at(15)))


# ---------- PT session reschedule / cancel ----------

print("\n== Reschedule and cancel PT session ==")

def show_sessions(member_id: int):
    for row in view_my_pt_sessions(member_id):
        s = row.PTSession
        print(f"   -> #{s.session_id} {s.start_time:%Y-%m-%d %H:%M}-{s.end_time:%H:%M} "
              f"with {row.Trainer.full_name} in {row.Room.room_name}")

# Ana's two sessions (10:00 and 11:00 with Tara in room A)
first, second = [row.PTSession.session_id for row in view_my_pt_sessions(ana_id)]

# Success: move the 10:00 session to 14:00
print(reschedule_pt_session(ana_id, first, at(14), at(15)))

# Success: shift the 11:00 session by 30 minutes (overlaps only its own old time)
print(reschedule_pt_session(ana_id, second, at(11, 30), at(12, 30)))

# Room B is taken by Ben at 10:30
print(reschedule_pt_session(ana_id, second, at(10, 30), at(11, 30), new_room_id=r2_id))

# Outside the trainer's availability
print(reschedule_pt_session(ana_id, first, at(18), at(19)))

# Ben tries to move Ana's session
print(reschedule_pt_session(ben_id, first, at(15), at(16)))

show_sessions(ana_id)

# Success: cancel the 14:00 session
print(cancel_pt_session(ana_id, first))

# Cancel or move it again
print(cancel_pt_session(ana_id, first))
print(reschedule_pt_session(ana_id, first, at(15), at(16)))

# The cancelled slot is free again: Ben books Tara at 14:00 in room A
print(book_pt_session(ben_id, t1_id, r1_id, at(14), at(15)))

# A session that already started cannot be changed
with SessionLocal() as db:
    past = PTSession(member_id=ana_id, trainer_id=t1_id, room_id=r1_id,
                     start_time=datetime.now() - timedelta(hours=1),
                     end_time=datetime.now() + timedelta(hours=1),
                     status="Scheduled")
    db.add(past)
    db.commit()
    past_id = past.session_id
print(cancel_pt_session(ana_id, past_id))

# Upcoming sessions: only the 11:30 one is left for Ana
show_sessions(ana_id)


# ---------- PT booking vs group classes ----------

print("\n== PT booking vs group classes ==")

# A test admin and two classes on the same day: Omar teaches spin in
# room B 13:00-14:00; a yoga class in room A 16:00-17:00 is cancelled
with SessionLocal() as db:
    admin = AdminStaff(first_name="Test", last_name="Admin", email="admin" + TEST_DOMAIN)
    db.add(admin)
    db.flush()
    db.add_all([
        FitnessClass(class_name="Test Spin", trainer_id=t2_id, room_id=r2_id,
                     admin_id=admin.admin_id, start_time=at(13), end_time=at(14),
                     capacity=3, status="Scheduled"),
        FitnessClass(class_name="Test Yoga", trainer_id=t1_id, room_id=r1_id,
                     admin_id=admin.admin_id, start_time=at(16), end_time=at(17),
                     capacity=3, status="Cancelled")
    ])
    db.commit()
    admin_id = admin.admin_id

# Trainer is teaching a class (Omar, 12:30-13:30 overlaps spin)
print(book_pt_session(ana_id, t2_id, r1_id, at(12, 30), at(13, 30)))

# Room is used for a class (room B, 12:30-13:30 overlaps spin)
print(book_pt_session(ana_id, t1_id, r2_id, at(12, 30), at(13, 30)))

# Success: a cancelled class does not block (room A at 16:00)
print(book_pt_session(ana_id, t1_id, r1_id, at(16), at(17)))


# ---------- Group class registration ----------

print("\n== Group class registration ==")

# Three more test classes: Core overlaps Spin, HIIT has only 2 seats,
# and one class has already started
with SessionLocal() as db:
    core = FitnessClass(class_name="Test Core", trainer_id=t1_id, room_id=r1_id,
                        admin_id=admin_id, start_time=at(13, 30), end_time=at(14, 30),
                        capacity=5, status="Scheduled")
    hiit = FitnessClass(class_name="Test HIIT", trainer_id=t2_id, room_id=r2_id,
                        admin_id=admin_id, start_time=at(15), end_time=at(16),
                        capacity=2, status="Scheduled")
    started = FitnessClass(class_name="Test Started", trainer_id=t2_id, room_id=r2_id,
                           admin_id=admin_id, start_time=datetime.now() - timedelta(minutes=30),
                           end_time=datetime.now() + timedelta(minutes=30),
                           capacity=5, status="Scheduled")
    db.add_all([core, hiit, started])
    db.commit()
    core_id, hiit_id, started_id = core.class_id, hiit.class_id, started.class_id

with SessionLocal() as db:
    spin_id = db.scalar(select(FitnessClass.class_id).where(FitnessClass.class_name == "Test Spin"))
    yoga_id = db.scalar(select(FitnessClass.class_id).where(FitnessClass.class_name == "Test Yoga"))

print(register_member("Cy", "Moss", "cy" + TEST_DOMAIN, date(1998, 4, 4), "Other"))
cy_id = member_id_for("cy" + TEST_DOMAIN)

# Success: Ana joins Spin (13:00-14:00)
print(register_for_class(ana_id, spin_id))

# Already registered
print(register_for_class(ana_id, spin_id))

# Class was cancelled by the admin
print(register_for_class(ana_id, yoga_id))

# Overlaps another class Ana is in (Core 13:30 vs Spin 13:00)
print(register_for_class(ana_id, core_id))

# Overlaps Ben's PT session (Core 13:30-14:30 vs PT 14:00-15:00)
print(register_for_class(ben_id, core_id))

# Capacity: HIIT has 2 seats
print(register_for_class(ana_id, hiit_id))
print(register_for_class(cy_id, hiit_id))
print(register_for_class(ben_id, hiit_id))

# Cy cancels, freeing a seat for Ben
print(cancel_class_registration(cy_id, hiit_id))
print(register_for_class(ben_id, hiit_id))

# Cy tries to come back, but the class is full again
print(register_for_class(cy_id, hiit_id))

# Class already started / does not exist
print(register_for_class(cy_id, started_id))
print(register_for_class(cy_id, 999999))

# Cancel a class you are not registered for
print(cancel_class_registration(ben_id, spin_id))

# PT booking now also respects class registrations:
# Ana is in HIIT 15:00-16:00, so a PT session then is refused
print(book_pt_session(ana_id, t1_id, r1_id, at(15), at(16)))

# Ana's upcoming classes
for row in view_my_classes(ana_id):
    c = row.FitnessClass
    print(f"   -> {c.class_name} {c.start_time:%H:%M}-{c.end_time:%H:%M} "
          f"with {row.Trainer.full_name} in {row.Room.room_name}")

# Open classes with seats taken (test classes only)
for row in view_available_classes():
    c = row.FitnessClass
    if c.class_name.startswith("Test"):
        print(f"   open: {c.class_name} {c.start_time:%H:%M} "
              f"{row.seats_taken}/{c.capacity} seats taken")


# ---------- Dashboard ----------

print("\n== Dashboard ==")

# A class Ana attended last week (inserted directly: registering for
# a past class is not allowed through register_for_class)
with SessionLocal() as db:
    past_class = FitnessClass(class_name="Test Last Week", trainer_id=t2_id, room_id=r2_id,
                              admin_id=admin_id,
                              start_time=datetime.now() - timedelta(days=7),
                              end_time=datetime.now() - timedelta(days=7) + timedelta(hours=1),
                              capacity=5, status="Scheduled")
    db.add(past_class)
    db.flush()
    db.add(ClassRegistration(member_id=ana_id, class_id=past_class.class_id))
    db.commit()

dashboard = get_dashboard(ana_id)
s = dashboard["summary"]
print(f"{s.first_name} {s.last_name}")
print(f"   latest: weight {s.latest_weight_kg} kg, height {s.latest_height_cm} cm, "
      f"heart rate {s.latest_heart_rate_bpm} bpm, body fat {s.latest_body_fat_pct} % "
      f"(last reading {s.latest_recorded_at:%Y-%m-%d})")
print(f"   active goals: {s.active_goal_count} "
      f"{[g.goal_type for g in dashboard['active_goals']]}")
print(f"   past classes: {s.past_class_count}, upcoming classes: {s.upcoming_class_count}")
print(f"   upcoming PT sessions: {s.upcoming_session_count}, next at {s.next_session_start:%H:%M}")

# Member with nothing logged yet
s = get_dashboard(cy_id)["summary"]
print(f"{s.first_name}: weight {s.latest_weight_kg}, goals {s.active_goal_count}, "
      f"past classes {s.past_class_count}, next session {s.next_session_start}")

# Member does not exist
print("Dashboard for 999999:", get_dashboard(999999))


clean_up()
