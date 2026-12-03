
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_record"

    maintenance_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    equipment_id: Mapped[int] = mapped_column(
        ForeignKey("equipment.equipment_id"),
        nullable=False
    )

    logged_by: Mapped[int] = mapped_column(
        ForeignKey("admin_staff.admin_id"),
        nullable=False
    )

    assigned_to: Mapped[int | None] = mapped_column(
        ForeignKey("admin_staff.admin_id"),
        nullable=True
    )

    issue_description: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    reported_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )
