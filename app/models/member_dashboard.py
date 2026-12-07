from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DDL,
    BigInteger,
    Column,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    SmallInteger,
    String,
    Table,
    event,
    inspect
)
from sqlalchemy.orm import Mapped

from app.database import Base


# ---------- member_dashboard view (Lecture 8) ----------

# One row per member summarising the dashboard. Each column is a
# correlated subquery (Lecture 7) on that member's rows:
#   latest stats: newest non-empty value of each measurement (ORDER BY ... LIMIT 1)
#   counts: aggregates with COUNT / MIN (Lecture 6)
# LOCALTIMESTAMP is evaluated each time the view is queried, so "past"
# and "upcoming" are always relative to now.
DASHBOARD_VIEW = DDL("""
CREATE OR REPLACE VIEW member_dashboard AS
SELECT
    m.member_id,
    m.first_name,
    m.last_name,

    (SELECT MAX(h.recorded_at)
     FROM health_metric h
     WHERE h.member_id = m.member_id) AS latest_recorded_at,

    (SELECT h.weight_kg
     FROM health_metric h
     WHERE h.member_id = m.member_id AND h.weight_kg IS NOT NULL
     ORDER BY h.recorded_at DESC
     LIMIT 1) AS latest_weight_kg,

    (SELECT h.height_cm
     FROM health_metric h
     WHERE h.member_id = m.member_id AND h.height_cm IS NOT NULL
     ORDER BY h.recorded_at DESC
     LIMIT 1) AS latest_height_cm,

    (SELECT h.heart_rate_bpm
     FROM health_metric h
     WHERE h.member_id = m.member_id AND h.heart_rate_bpm IS NOT NULL
     ORDER BY h.recorded_at DESC
     LIMIT 1) AS latest_heart_rate_bpm,

    (SELECT h.body_fat_pct
     FROM health_metric h
     WHERE h.member_id = m.member_id AND h.body_fat_pct IS NOT NULL
     ORDER BY h.recorded_at DESC
     LIMIT 1) AS latest_body_fat_pct,

    (SELECT COUNT(*)
     FROM fitness_goal g
     WHERE g.member_id = m.member_id AND g.status = 'Active') AS active_goal_count,

    (SELECT COUNT(*)
     FROM class_registration r
     JOIN fitness_class c ON c.class_id = r.class_id
     WHERE r.member_id = m.member_id
       AND r.reg_status = 'Registered'
       AND c.status <> 'Cancelled'
       AND c.end_time < LOCALTIMESTAMP) AS past_class_count,

    (SELECT COUNT(*)
     FROM class_registration r
     JOIN fitness_class c ON c.class_id = r.class_id
     WHERE r.member_id = m.member_id
       AND r.reg_status = 'Registered'
       AND c.status <> 'Cancelled'
       AND c.start_time > LOCALTIMESTAMP) AS upcoming_class_count,

    (SELECT COUNT(*)
     FROM pt_session s
     WHERE s.member_id = m.member_id
       AND s.status = 'Scheduled'
       AND s.start_time > LOCALTIMESTAMP) AS upcoming_session_count,

    (SELECT MIN(s.start_time)
     FROM pt_session s
     WHERE s.member_id = m.member_id
       AND s.status = 'Scheduled'
       AND s.start_time > LOCALTIMESTAMP) AS next_session_start

FROM member m;
""")

DROP_DASHBOARD_VIEW = DDL("DROP VIEW IF EXISTS member_dashboard")

# Tables the view reads; it is only created once all of them exist
DASHBOARD_TABLES = (
    "member", "health_metric", "fitness_goal",
    "class_registration", "fitness_class", "pt_session"
)


def dashboard_tables_exist(ddl, target, bind, **kw) -> bool:
    existing = set(inspect(bind).get_table_names())
    return all(name in existing for name in DASHBOARD_TABLES)


# Attach to the ORM: create_all builds the view after the tables (when they
# all exist), and drop_all removes the view first so the tables can be dropped
event.listen(
    Base.metadata,
    "after_create",
    DASHBOARD_VIEW.execute_if(callable_=dashboard_tables_exist)
)
event.listen(Base.metadata, "before_drop", DROP_DASHBOARD_VIEW)


# ---------- Read-only ORM mapping of the view ----------

# The view's columns, kept in their own MetaData so create_all never
# tries to CREATE TABLE member_dashboard
dashboard_view_table = Table(
    "member_dashboard",
    MetaData(),
    Column("member_id", Integer, primary_key=True),
    Column("first_name", String(50)),
    Column("last_name", String(50)),
    Column("latest_recorded_at", DateTime),
    Column("latest_weight_kg", Numeric(5, 2)),
    Column("latest_height_cm", Numeric(4, 1)),
    Column("latest_heart_rate_bpm", SmallInteger),
    Column("latest_body_fat_pct", Numeric(4, 1)),
    Column("active_goal_count", BigInteger),
    Column("past_class_count", BigInteger),
    Column("upcoming_class_count", BigInteger),
    Column("upcoming_session_count", BigInteger),
    Column("next_session_start", DateTime),
)


class MemberDashboard(Base):
    __table__ = dashboard_view_table

    member_id: Mapped[int]
    first_name: Mapped[str]
    last_name: Mapped[str]
    latest_recorded_at: Mapped[datetime | None]
    latest_weight_kg: Mapped[Decimal | None]
    latest_height_cm: Mapped[Decimal | None]
    latest_heart_rate_bpm: Mapped[int | None]
    latest_body_fat_pct: Mapped[Decimal | None]
    active_goal_count: Mapped[int]
    past_class_count: Mapped[int]
    upcoming_class_count: Mapped[int]
    upcoming_session_count: Mapped[int]
    next_session_start: Mapped[datetime | None]
