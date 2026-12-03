# Member Part: ER-to-Relational Mapping and Normalization

This section covers the entities and relationships owned by the Member part of the
ER model: **Member**, **FitnessGoal** (via *Sets*), **HealthMetric** (weak, via *Records*),
**Registers_For** (Member–FitnessClass), and the member side of **Books** (PTSession).
Primary keys are marked **PK**, foreign keys **FK**.

---

## 1. ER-to-relational mapping

| ER element | Mapping rule (Lecture 10) | Relation |
|---|---|---|
| Member (regular entity) | Step 1: regular entity becomes its own relation; simple attributes become columns; *age* is derived, so it is not stored | `member` |
| FitnessGoal + *Sets* (Member 1 : 0..N FitnessGoal) | Step 1 for the entity; Step 4 (binary 1:N, foreign-key approach): Member's key is added to the N side | `fitness_goal` |
| HealthMetric (weak) + identifying *Records* | Step 2: weak entity's PK = owner's PK + partial key; owner's PK is also an FK | `health_metric` |
| *Registers_For* (Member M : N FitnessClass) with attributes *registered_at*, *reg_status* | Step 5 (binary M:N): new relation; PK = both participants' keys; relationship attributes become columns | `class_registration` *(added once FitnessClass is merged)* |
| *Books* (Member 1 : 0..N PTSession) | Step 4: `member_id` FK on the N side (`pt_session`, defined by the Trainer part) | `pt_session.member_id` |

### Relational schemas

```
member(member_id PK, first_name, last_name, email UNIQUE, phone,
       date_of_birth, gender, registered_on)

fitness_goal(goal_id PK, member_id FK → member, goal_type, target_value,
             unit, status, start_date, target_date)

health_metric(member_id FK → member, recorded_at,
              weight_kg, height_cm, heart_rate_bpm, body_fat_pct, notes)
              PK (member_id, recorded_at)

class_registration(member_id FK → member, class_id FK → fitness_class,
                   registered_at, reg_status)
                   PK (member_id, class_id)

pt_session(session_id PK, member_id FK → member, trainer_id FK → trainer,
           room_id FK → room, start_time, end_time, status)
```

### Keys, constraints and referential actions (Lecture 4)

| Relation | Constraints |
|---|---|
| `member` | PK `member_id`; `email` NOT NULL UNIQUE; names, date_of_birth, gender NOT NULL; `registered_on` DEFAULT CURRENT_DATE; CHECK names not empty; CHECK `email LIKE '%_@_%'`; CHECK gender IN ('Male','Female','Other','Prefer not to say'); CHECK `date_of_birth < registered_on` |
| `fitness_goal` | PK `goal_id`; FK `member_id` **ON DELETE CASCADE**; CHECK `target_value > 0`; CHECK status IN ('Active','Achieved','Abandoned'), DEFAULT 'Active'; CHECK `target_date >= start_date`; `start_date` DEFAULT CURRENT_DATE |
| `health_metric` | PK `(member_id, recorded_at)`; FK `member_id` **ON DELETE CASCADE** (a weak entity cannot outlive its owner); `recorded_at` DEFAULT LOCALTIMESTAMP; CHECK weight/height > 0; CHECK heart rate BETWEEN 20 AND 250; CHECK body fat between 0 and 100; CHECK at least one measurement is present |
| `class_registration` *(planned)* | PK `(member_id, class_id)` (one registration per member per class); FK `member_id` ON DELETE CASCADE; FK `class_id`; CHECK reg_status IN ('Registered','Cancelled') |

### Index (Lectures 8, 17–19)

`idx_member_last_name_lower ON member (lower(last_name) text_pattern_ops)`. This supports the
trainer's case-insensitive member search (`lower(last_name) = lower(:name)` and
`lower(last_name) LIKE 'prefix%'`). With 5,000 members, `EXPLAIN ANALYZE` shows an
*Index Scan* (about 0.03 ms) instead of a *Seq Scan* (about 4 ms).

### ORM mapping (SQLAlchemy)

Each relation is an entity class in `app/models/` (`Member`, `FitnessGoal`, `HealthMetric`).
Columns, keys, CHECK constraints and the index are declared in the classes, and
`Base.metadata.create_all()` (`scripts/create_member_db.py`) generates the DDL in
foreign-key order. The 1:N relationships are mapped with `relationship()`:
`Member.goals` ↔ `FitnessGoal.member` and `Member.health_metrics` ↔ `HealthMetric.member`,
using `cascade="all, delete-orphan"` and `passive_deletes=True` so PostgreSQL's
ON DELETE CASCADE does the deleting. Collections are lazy-loaded (the default
`lazy="select"`): a member's goals are only queried when `member.goals` is first used.
Inserts, updates and queries in `app/member/member.py` go through the ORM, with values
passed as bound parameters (no SQL built from strings).

---

## 2. Functional dependencies and normal forms (Lecture 14)

A relation is in **3NF** when every non-trivial FD X → A has X a superkey or A part of a
candidate key. It is in **BCNF** when every determinant X is a superkey. Each relation
below is in **BCNF**, and therefore also in 3NF.

### member

- **FDs:** `member_id → first_name, last_name, email, phone, date_of_birth, gender, registered_on`; and `email → member_id` (email is UNIQUE, so it is also a candidate key).
- **Candidate keys:** {member_id}, {email}.
- **1NF:** all attributes are atomic. The name is split into first and last name, and phone is a single value.
- **2NF:** every key is a single attribute, so there can be no partial dependency.
- **3NF / BCNF:** the only determinants (`member_id`, `email`) are candidate keys.
- **Design note:** *age* is not stored. If it were, `date_of_birth → age` would be a transitive dependency (member_id → date_of_birth → age), which breaks 3NF and would go stale every birthday. It is computed by the `Member.age` property instead.

### fitness_goal

- **FD:** `goal_id → member_id, goal_type, target_value, unit, status, start_date, target_date`.
- **Candidate key:** {goal_id}.
- **3NF / BCNF:** no non-key attribute determines another.
- **Design note:** we assume `goal_type` does **not** determine `unit`. A weight goal may be in kg or lb, and a run goal in minutes or km. If the club fixed one unit per goal type, `goal_type → unit` would be transitive, and `unit` should move to a separate `goal_type(goal_type, unit)` relation.

### health_metric

- **FD:** `(member_id, recorded_at) → weight_kg, height_cm, heart_rate_bpm, body_fat_pct, notes`.
- **Candidate key:** {member_id, recorded_at}.
- **2NF:** no attribute depends on only part of the key. Each measurement belongs to one reading at one time, not to the member in general (height is re-measured and can change).
- **3NF / BCNF:** no non-key attribute determines another.
- **Design note:** BMI is derivable (weight / height²) and is not stored, for the same reason as age.

### class_registration *(planned)*

- **FD:** `(member_id, class_id) → registered_at, reg_status`.
- **Candidate key:** {member_id, class_id}.
- **BCNF:** the only determinant is the key. Class details (time, room, capacity) stay in `fitness_class`, and member details stay in `member`, so nothing is repeated per registration.

### pt_session (member side)

- **FD:** `session_id → member_id, trainer_id, room_id, start_time, end_time, status`.
- **BCNF:** the only determinant is the key. Trainer and room names are not copied into the session row; they are joined in when needed.

---

## 3. Main queries in relational algebra and tuple relational calculus (Lectures 2–3)

Let *m* be the logged-in member and *now* the current time.

**Health history** (`view_health_history`):

- RA: σ<sub>member_id = m</sub>(health_metric), presented sorted by `recorded_at`.
- TRC: { t | t ∈ health_metric ∧ t.member_id = m }

**Latest health metric** (`get_latest_health_metric`, SQL `ORDER BY recorded_at DESC LIMIT 1`):

- TRC: { t | t ∈ health_metric ∧ t.member_id = m ∧ ¬∃u ( u ∈ health_metric ∧ u.member_id = m ∧ u.recorded_at > t.recorded_at ) }
- RA:
  - H ← σ<sub>member_id = m</sub>(health_metric)
  - Older ← π<sub>H1.*</sub>( ρ<sub>H1</sub>(H) ⋈<sub>H1.recorded_at < H2.recorded_at</sub> ρ<sub>H2</sub>(H) )
  - Latest ← H − Older

**Upcoming PT sessions** (`view_my_pt_sessions`):

- RA: π<sub>session_id, start_time, end_time, first_name, last_name, room_name</sub>( σ<sub>member_id = m ∧ status = 'Scheduled' ∧ start_time > now</sub>(pt_session) ⋈<sub>trainer_id</sub> trainer ⋈<sub>room_id</sub> room )

**PT booking clash check** (`validate_pt_booking`, for a new session [s, e) with trainer *t*): the
booking is rejected if this set is non-empty:

- σ<sub>trainer_id = t ∧ status = 'Scheduled' ∧ start_time < e ∧ end_time > s</sub>(pt_session)

The same set is checked with `room_id = r` and with `member_id = m`.
