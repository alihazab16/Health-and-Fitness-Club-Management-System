from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    Index,
    Integer,
    String,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.fitness_goal import FitnessGoal
    from app.models.health_metric import HealthMetric
    from app.models.class_registration import ClassRegistration
    from app.models.fitness_class import FitnessClass


class Member(Base):
    __tablename__ = "member"

    member_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    first_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    last_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

        # Each email can belong to only one member
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True
    )

        # Phone is optional contact info
    phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    date_of_birth: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    gender: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

        # Filled in by PostgreSQL when the member registers
    registered_on: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        server_default=func.current_date()
    )

        # One-to-many Sets relationship: member.goals lists this member's goals
        # passive_deletes lets PostgreSQL's ON DELETE CASCADE remove them
    goals: Mapped[list["FitnessGoal"]] = relationship(
        back_populates="member",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="FitnessGoal.start_date"
    )

        # Identifying Records relationship: member.health_metrics is the
        # member's full history, oldest reading first
    health_metrics: Mapped[list["HealthMetric"]] = relationship(
        back_populates="member",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="HealthMetric.recorded_at"
    )

        # M:N Registers_For through the class_registration table.
        # member.class_registrations gives each registration with its
        # status and time (the relationship's own attributes)
    class_registrations: Mapped[list["ClassRegistration"]] = relationship(
        back_populates="member",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

        # Many-to-many shortcut: member.registered_classes gives the
        # FitnessClass objects directly (read-only; change registrations
        # through class_registrations so reg_status is kept)
    registered_classes: Mapped[list["FitnessClass"]] = relationship(
        secondary="class_registration",
        viewonly=True,
        order_by="FitnessClass.start_time"
    )

    __table_args__ = (
        # Names cannot be empty strings
        CheckConstraint(
            "first_name <> '' AND last_name <> ''",
            name="check_member_names_not_empty"
        ),
        # Basic email shape: something@something
        CheckConstraint(
            "email LIKE '%_@_%'",
            name="check_member_email_format"
        ),
        # Gender limited to a fixed set of values
        CheckConstraint(
            "gender IN ('Male', 'Female', 'Other', 'Prefer not to say')",
            name="check_member_gender"
        ),
        # A member must be born before they register
        CheckConstraint(
            "date_of_birth < registered_on",
            name="check_member_birth_before_registration"
        ),
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

        # Age is a derived attribute: computed from date_of_birth, never stored
    @property
    def age(self) -> int:
        today = date.today()
        birthday_passed = (today.month, today.day) >= (
            self.date_of_birth.month,
            self.date_of_birth.day
        )
        return today.year - self.date_of_birth.year - (0 if birthday_passed else 1)


# Index for the trainer's case-insensitive name search.
# It stores lower(last_name), so a search written as
#   lower(last_name) = lower('Smith')   or   lower(last_name) LIKE 'smi%'
# can find matching members without scanning the whole table.
# text_pattern_ops lets the LIKE 'prefix%' search use it as well.
Index(
    "idx_member_last_name_lower",
    func.lower(Member.last_name).label("lower_last_name"),
    postgresql_ops={"lower_last_name": "text_pattern_ops"}
)
