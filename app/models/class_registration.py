from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DDL,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    event,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.fitness_class import FitnessClass
    from app.models.member import Member


class ClassRegistration(Base):
    __tablename__ = "class_registration"

        # M:N Registers_For relationship between Member and FitnessClass.
        # Primary key = both participants' keys, so a member can register
        # for a given class only once.
    member_id: Mapped[int] = mapped_column(
        ForeignKey("member.member_id", ondelete="CASCADE"),
        primary_key=True
    )

    class_id: Mapped[int] = mapped_column(
        ForeignKey("fitness_class.class_id", ondelete="CASCADE"),
        primary_key=True
    )

        # Relationship attributes from the ERD
    registered_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.localtimestamp()
    )

    reg_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="Registered"
    )

        # ORM navigation: registration.member and registration.fitness_class
    member: Mapped["Member"] = relationship(
        back_populates="class_registrations"
    )

    fitness_class: Mapped["FitnessClass"] = relationship()

    __table_args__ = (
        # Status limited to a fixed set of values
        CheckConstraint(
            "reg_status IN ('Registered', 'Cancelled')",
            name="check_registration_status"
        ),
        # The capacity check counts registrations per class; the primary key
        # starts with member_id, so it cannot help a search by class_id
        Index("idx_class_registration_class", "class_id"),
    )


# ---------- Capacity trigger (database-level business rule) ----------

# Trigger function: before a registration becomes active, count the active
# registrations for that class and reject the row if the class is full.
# The class row is locked (FOR UPDATE) so two members registering at the
# same moment cannot both take the last seat.
CAPACITY_FUNCTION = DDL("""
CREATE OR REPLACE FUNCTION check_class_capacity()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    class_capacity INTEGER;
    seats_taken INTEGER;
BEGIN
    -- Only an active registration takes a seat
    IF NEW.reg_status <> 'Registered' THEN
        RETURN NEW;
    END IF;

    -- Already active in this class: no new seat needed
    IF TG_OP = 'UPDATE'
       AND OLD.reg_status = 'Registered'
       AND OLD.class_id = NEW.class_id THEN
        RETURN NEW;
    END IF;

    SELECT capacity INTO class_capacity
    FROM fitness_class
    WHERE class_id = NEW.class_id
    FOR UPDATE;

    SELECT COUNT(*) INTO seats_taken
    FROM class_registration
    WHERE class_id = NEW.class_id
      AND reg_status = 'Registered';

    IF seats_taken >= class_capacity THEN
        RAISE EXCEPTION 'This class is full'
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;
""")

# Trigger: run the check for every new registration and every status change
CAPACITY_TRIGGER = DDL("""
CREATE OR REPLACE TRIGGER class_capacity_trigger
BEFORE INSERT OR UPDATE OF reg_status, class_id
ON class_registration
FOR EACH ROW
EXECUTE FUNCTION check_class_capacity();
""")

CAPACITY_DDL = [CAPACITY_FUNCTION, CAPACITY_TRIGGER]

# Attach to the ORM: create_all builds the trigger right after the table
for statement in CAPACITY_DDL:
    event.listen(ClassRegistration.__table__, "after_create", statement)
