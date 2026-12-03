from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.member import Member


class HealthMetric(Base):
    __tablename__ = "health_metric"

        # Weak entity: identified by its owner (member) through the Records relationship
        # Primary key = owner's key (member_id) + partial key (recorded_at)
        # Deleting the owner deletes its health metrics
    member_id: Mapped[int] = mapped_column(
        ForeignKey("member.member_id", ondelete="CASCADE"),
        primary_key=True
    )

        # Partial key: when the reading was taken, set by PostgreSQL if not given
        # Every reading is a new row, so history is never overwritten
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime,
        primary_key=True,
        server_default=func.localtimestamp()
    )

        # Measurements are optional individually; at least one is required (see checks)
    weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    height_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(4, 1),
        nullable=True
    )

        # Small whole number, so SMALLINT (2 bytes) is enough
    heart_rate_bpm: Mapped[int | None] = mapped_column(
        SmallInteger,
        nullable=True
    )

    body_fat_pct: Mapped[Decimal | None] = mapped_column(
        Numeric(4, 1),
        nullable=True
    )

    notes: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

        # ORM side of the Records relationship: metric.member gives the owner
    member: Mapped["Member"] = relationship(
        back_populates="health_metrics"
    )

    __table_args__ = (
        # Positive body measurements
        CheckConstraint(
            "weight_kg > 0 AND height_cm > 0",
            name="check_metric_positive_body"
        ),
        # Realistic heart rate range
        CheckConstraint(
            "heart_rate_bpm BETWEEN 20 AND 250",
            name="check_metric_heart_rate"
        ),
        # Body fat is a percentage
        CheckConstraint(
            "body_fat_pct > 0 AND body_fat_pct < 100",
            name="check_metric_body_fat"
        ),
        # A reading must record at least one measurement
        CheckConstraint(
            "weight_kg IS NOT NULL OR height_cm IS NOT NULL"
            " OR heart_rate_bpm IS NOT NULL OR body_fat_pct IS NOT NULL",
            name="check_metric_has_value"
        ),
    )
