
from datetime import date

from sqlalchemy import delete

from app.database import SessionLocal
from app.models.member import Member
from app.member import register_member


# Every test member uses this email domain so they can be removed afterwards
TEST_DOMAIN = "@test.member"


def clean_up():
    # Delete test members; their goals and metrics go too (ON DELETE CASCADE)
    with SessionLocal() as db:
        db.execute(delete(Member).where(Member.email.like("%" + TEST_DOMAIN)))
        db.commit()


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


clean_up()
