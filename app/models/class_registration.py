from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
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
