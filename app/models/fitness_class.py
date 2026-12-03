
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.room import Room


class FitnessClass(Base):
    __tablename__ = "fitness_class"

    class_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    class_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainer.trainer_id"),
        nullable=False
    )

    room_id: Mapped[int] = mapped_column(
        ForeignKey(Room.room_id),
        nullable=False
    )

    admin_id: Mapped[int] = mapped_column(
        ForeignKey("admin_staff.admin_id"),
        nullable=False
    )

    start_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    end_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    capacity: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "start_time < end_time",
            name="check_valid_class_times"
        ),
        CheckConstraint(
            "capacity > 0",
            name="check_valid_class_capacity"
        ),
    )
