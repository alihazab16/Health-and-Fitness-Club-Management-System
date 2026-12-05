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
| *Registers_For* (Member M : N FitnessClass) with attributes *registered_at*, *reg_status* | Step 5 (binary M:N): new relation; PK = both participants' keys; relationship attributes become columns | `class_registration` |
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
| `class_registration` | PK `(member_id, class_id)` (one registration per member per class); FK `member_id` **ON DELETE CASCADE**; FK `class_id` **ON DELETE CASCADE**; `registered_at` DEFAULT LOCALTIMESTAMP; `reg_status` DEFAULT 'Registered', CHECK IN ('Registered','Cancelled'); class capacity enforced by a trigger (below) |

### Indexes (Lectures 8, 17–19)

- `idx_member_last_name_lower ON member (lower(last_name) text_pattern_ops)` supports the
  trainer's case-insensitive member search (`lower(last_name) = lower(:name)` and
  `lower(last_name) LIKE 'prefix%'`). With 5,000 members, `EXPLAIN ANALYZE` shows an
  *Index Scan* (about 0.03 ms) instead of a *Seq Scan* (about 4 ms).
- `idx_class_registration_class ON class_registration (class_id)`. The primary key index
  starts with `member_id`, so it cannot help "how many members are in this class?". The
  capacity check asks exactly that on every registration.

### View and trigger (Lecture 8)

- **View `member_dashboard`**: one row per member with the latest value of each health
  measurement, the number of active goals, past and upcoming class counts, the number of
  upcoming PT sessions and the next session's start. Each column is a correlated subquery
  (Lecture 7) using `ORDER BY … LIMIT 1`, `COUNT` or `MIN` (Lecture 6). `LOCALTIMESTAMP`
  inside the view makes "past" and "upcoming" relative to the time of the query.
- **Trigger `class_capacity_trigger`** (`BEFORE INSERT OR UPDATE OF reg_status, class_id ON
  class_registration FOR EACH ROW`) calls the plpgsql function `check_class_capacity()`.
  When a registration becomes active, it counts the class's active registrations and raises
  `'This class is full'` if the count has reached `fitness_class.capacity`. This enforces the
  capacity rule in the database even if the application is bypassed. The class row is locked
  (`FOR UPDATE`) so two simultaneous registrations cannot both take the last seat.

### ORM mapping (SQLAlchemy)

Each relation is an entity class in `app/models/` (`Member`, `FitnessGoal`, `HealthMetric`,
`ClassRegistration`). Columns, keys, CHECK constraints and indexes are declared in the
classes, and `Base.metadata.create_all()` generates the DDL in foreign-key order.

**Relationships:**
- *1:N:* `Member.goals` ↔ `FitnessGoal.member` and `Member.health_metrics` ↔ `HealthMetric.member`. They use `cascade="all, delete-orphan"` and `passive_deletes=True`, so PostgreSQL's ON DELETE CASCADE does the deleting.
- *M:N:* `Member.class_registrations` ↔ `ClassRegistration.member` holds the association rows with their own attributes. `Member.registered_classes` (`secondary="class_registration"`, `viewonly=True`) goes straight to the `FitnessClass` objects.

**Loading:** collections are lazy-loaded (the default `lazy="select"`), so a member's goals are only queried when `member.goals` is first used.

**View and trigger:** the ORM cannot express these, so they are `DDL` objects attached with `event.listen(..., "after_create", ...)`, and `create_all` builds them too.
- The trigger is attached to the `class_registration` table.
- The view is attached to the metadata, with `execute_if` so it is only created once all six tables it reads exist. It is dropped in `before_drop`.
- The view is mapped read-only as `MemberDashboard`, so `get_dashboard` reads it with `db.get(MemberDashboard, member_id)`.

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

### class_registration

- **FD:** `(member_id, class_id) → registered_at, reg_status`.
- **Candidate key:** {member_id, class_id}.
- **2NF:** neither attribute depends on only part of the key. The time and status describe *this member's registration in this class*, not the member or the class alone.
- **BCNF:** the only determinant is the key. Class details (time, room, capacity) stay in `fitness_class`, and member details stay in `member`, so nothing is repeated per registration.
- **Design note:** the number of seats taken is not stored on `fitness_class`. It is derived by counting registrations (in the capacity trigger and in `view_available_classes`). A stored count would duplicate information and could disagree with the registration rows.

### member_dashboard (view)

A view stores no data of its own; every column is derived from the base relations each time
it is queried. So it adds no redundancy, and normal forms apply to the tables it reads.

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

The same set is checked with `room_id = r` and with `member_id = m`. Classes are checked the same
way:

- σ<sub>trainer_id = t ∧ status ≠ 'Cancelled' ∧ start_time < e ∧ end_time > s</sub>(fitness_class), and the same with `room_id = r`
- σ<sub>member_id = m ∧ reg_status = 'Registered' ∧ status ≠ 'Cancelled' ∧ start_time < e ∧ end_time > s</sub>(class_registration ⋈<sub>class_id</sub> fitness_class)

**Seats taken per class** (used by `view_available_classes`, SQL `COUNT(*) … GROUP BY class_id`):

- RA: <sub>class_id</sub>𝒢<sub>COUNT(member_id) → seats_taken</sub>( σ<sub>reg_status = 'Registered'</sub>(class_registration) )
- The class list is the left outer join fitness_class ⟕<sub>class_id</sub> (seats taken), so classes with no registrations appear with 0.

**Past class count** (dashboard):

- RA: 𝒢<sub>COUNT(class_id)</sub>( σ<sub>member_id = m ∧ reg_status = 'Registered' ∧ status ≠ 'Cancelled' ∧ end_time < now</sub>( class_registration ⋈<sub>class_id</sub> fitness_class ) )

**Classes the member is registered for** (`view_my_classes`):

- TRC: { c | c ∈ fitness_class ∧ c.start_time > now ∧ ∃r ( r ∈ class_registration ∧ r.class_id = c.class_id ∧ r.member_id = m ∧ r.reg_status = 'Registered' ) }
