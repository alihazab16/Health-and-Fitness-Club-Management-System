from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.member import Member


class FitnessGoal(Base):
    __tablename__ = "fitness_goal"

    goal_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

        # Foreign key for the 1:N Sets relationship (one member sets many goals)
        # Deleting a member also deletes their goals
    member_id: Mapped[int] = mapped_column(
        ForeignKey("member.member_id", ondelete="CASCADE"),
        nullable=False
    )

        # e.g. "Weight", "Body Fat", "5K Run Time"
    goal_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

        # Exact decimal, up to 99999.99
    target_value: Mapped[Decimal] = mapped_column(
        Numeric(7, 2),
        nullable=False
    )

        # e.g. "kg", "%", "min"
    unit: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="Active"
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        server_default=func.current_date()
    )

        # Optional deadline; NULL means open-ended
    target_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

        # ORM side of the Sets relationship: goal.member gives the Member object
    member: Mapped["Member"] = relationship(
        back_populates="goals"
    )

    __table_args__ = (
        # Goal type and unit cannot be empty strings
        CheckConstraint(
            "goal_type <> '' AND unit <> ''",
            name="check_goal_text_not_empty"
        ),
        # Target must be a positive amount
        CheckConstraint(
            "target_value > 0",
            name="check_goal_positive_target"
        ),
        # Status limited to a fixed set of values
        CheckConstraint(
            "status IN ('Active', 'Achieved', 'Abandoned')",
            name="check_goal_status"
        ),
        # Deadline cannot come before the start
        CheckConstraint(
            "target_date >= start_date",
            name="check_goal_dates"
        ),
    )
