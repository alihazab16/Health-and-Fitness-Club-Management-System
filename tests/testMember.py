
from datetime import date, datetime, timedelta

from sqlalchemy import delete, select

from app.database import SessionLocal
from app.models.member import Member
from app.member import (
    register_member,
    update_member_profile,
    set_fitness_goal,
    update_fitness_goal,
    view_fitness_goals,
    log_health_metric,
    view_health_history,
    get_latest_health_metric
)


# Every test member uses this email domain so they can be removed afterwards
TEST_DOMAIN = "@test.member"


def clean_up():
    # Delete test members; their goals and metrics go too (ON DELETE CASCADE)
    with SessionLocal() as db:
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


clean_up()
