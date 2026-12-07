# Trainer Part: ER-to-Relational Mapping and Normalization

This section covers the entities and relationships associated with the Trainer part of the system: Trainer, TrainerAvailability and the trainer side of PTSession. It also explains how trainers manage their availability, view their personal training schedules and look up member information.

Primary keys are marked **PK**, and foreign keys are marked **FK**.

## 1. ER-to-relational mapping

| ER element | Mapping rule | Relation |
|---|---|---|
| Trainer (regular entity) | Step 1: regular entity becomes its own relation; simple attributes become columns | `trainer` |
| TrainerAvailability (regular entity) | Step 1: regular entity becomes its own relation | `trainer_availability` |
| Trainer 1:N TrainerAvailability | Step 4: add the trainer's primary key as a foreign key on the N side | `trainer_availability.trainer_id` |
| Trainer 1:N PTSession | Step 4: add trainer_id as a foreign key on the N side | `pt_session.trainer_id` |
| Member 1:N PTSession | Step 4: add member_id as a foreign key on the N side | `pt_session.member_id` |
| Room 1:N PTSession | Step 4: add room_id as a foreign key on the N side | `pt_session.room_id` |

### Relational schemas

- `trainer(trainer_id PK, first_name, last_name)`
- `trainer_availability(availability_id PK, trainer_id FK → trainer, start_time, end_time)`
- `pt_session(session_id PK, member_id FK → member, trainer_id FK → trainer, room_id FK → room, start_time, end_time, status)`

### Keys and constraints 

| Relation | Constraints |
|---|---|
| `trainer` | PK `trainer_id`; `first_name` and `last_name` are NOT NULL |
| `trainer_availability` | PK `availability_id`; FK `trainer_id`; `start_time` and `end_time` are NOT NULL; CHECK `start_time < end_time` |
| `pt_session` | PK `session_id`; FKs `member_id`, `trainer_id` and `room_id`; `start_time` and `end_time` are NOT NULL; CHECK `start_time < end_time` |

Additional validation is implemented in the application. When setting availability, the system checks that the trainer exists, that the start time is before the end time, and that the new availability does not overlap an existing availability slot. Adjacent availability slots are allowed.

## 2. Functional dependencies and normalization

### trainer

- **FD:** `trainer_id → first_name, last_name`
- **Candidate key:** `{trainer_id}`
- **1NF:** All attributes contain atomic values. The trainer's name is separated into `first_name` and `last_name`.
- **2NF:** The primary key contains one attribute, so there are no partial dependencies.
- **3NF / BCNF:** All non-key attributes depend on `trainer_id`, with no assumed dependencies between non-key attributes.

The trainer's full name is calculated using `first_name` and `last_name` rather than being stored separately. This avoids storing duplicate name information.

### trainer_availability

- **FD:** `availability_id → trainer_id, start_time, end_time`
- **Candidate key:** `{availability_id}`
- **1NF:** All attributes contain atomic values. Each availability record represents one time slot.
- **2NF:** The primary key contains one attribute, so there are no partial dependencies.
- **3NF / BCNF:** All non-key attributes depend on `availability_id`, with no assumed dependencies between non-key attributes.

The trainer's name is not stored in this relation. Only `trainer_id` is stored as a foreign key, allowing the trainer's details to be retrieved from the `trainer` relation. A trainer can have multiple availability records without repeating their personal information.

### pt_session (trainer side)

- **FD:** `session_id → member_id, trainer_id, room_id, start_time, end_time, status`
- **Candidate key:** `{session_id}`
- **1NF:** All attributes contain atomic values. Each row represents one personal training session.
- **2NF:** The primary key contains one attribute, so there are no partial dependencies.
- **3NF / BCNF:** All non-key attributes depend on `session_id`, with no assumed dependencies between non-key attributes.

Member, trainer and room details are stored in their own relations. The PTSession relation only stores their foreign keys instead of repeating names or room information. This reduces duplicated data and keeps the database consistent.

Under the functional dependencies identified above, all three relations satisfy BCNF and therefore also satisfy 3NF.

## 3. Main queries in relational algebra and tuple relational calculus 

Let `t` represent a trainer ID, and let `s` and `e` represent a requested start and end time.

### Set trainer availability (`set_availability`)

The application checks whether the new availability overlaps an existing slot for the same trainer.

- **RA:** `σ(trainer_id = t ∧ start_time < e ∧ end_time > s)(trainer_availability)`
- **TRC:** `{ a | a ∈ trainer_availability ∧ a.trainer_id = t ∧ a.start_time < e ∧ a.end_time > s }`

If the result contains a record, the requested availability overlaps an existing slot and is rejected. If no record is found, the new availability can be saved, provided the trainer exists and the time range is valid.

### View trainer schedule (`view_schedule`)

The application retrieves all PT sessions belonging to a specific trainer and orders them by start time.

- **RA:** `τ_start_time(σ(trainer_id = t)(pt_session))`
- **TRC:** `{ p | p ∈ pt_session ∧ p.trainer_id = t }`

The results are displayed in ascending order of `start_time`, so the trainer can see their sessions in chronological order.

### Look up a member (`lookup_member`)

The application searches for members using their last name, ignoring capitalization.

- **RA:** `σ(lower(last_name) = lower(name))(member)`
- **TRC:** `{ m | m ∈ member ∧ lower(m.last_name) = lower(name) }`

The results are ordered by `first_name`. An empty search is rejected by returning an empty list.

## 4. ORM mapping (SQLAlchemy)

Each trainer-related relation is represented by a Python class in `app/models/`:

- `Trainer` — `app/models/trainer.py`
- `TrainerAvailability` — `app/models/trainer_availability.py`
- `PTSession` — `app/models/PTSession.py`

The classes inherit from `Base` and use `mapped_column()` to define attributes, data types, primary keys and foreign keys. `CheckConstraint` is used to ensure that availability and PT session end times are later than their start times.

The models are registered in `app/models/__init__.py`, allowing `Base.metadata.create_all()` in `scripts/create_db.py` to generate the database tables.

The trainer functions in `app/trainer/trainer.py` use SQLAlchemy sessions to retrieve and insert records. Changes to trainer availability are saved using `db.commit()`. Queries use SQLAlchemy's `select()` to retrieve schedules and search for members.

## 5. Implemented trainer operations

### Trainer availability

Trainers can set their available time slots. The application checks for invalid time ranges, nonexistent trainers and overlapping availability slots before saving a new record.

### View personal training schedule

Trainers can view their personal training sessions. The schedule is filtered using the trainer's ID and sorted by start time.

### Member lookup

Trainers can search for members using their last name. The search is case-insensitive and results are ordered by the member's first name.

## 6. Testing

The trainer functionality was tested using `tests/testTrainer.py`.

The tests covered:

- Successfully saving a valid availability slot.
- Rejecting overlapping availability slots.
- Rejecting invalid availability time ranges.
- Handling a trainer ID that does not exist.
- Allowing adjacent availability slots.
- Viewing an empty trainer schedule.
- Handling a nonexistent trainer's schedule.
- Retrieving multiple PT sessions.
- Ordering PT sessions by start time.
- Successfully looking up a member by last name.
- Case-insensitive member searches.
- Handling empty searches.
- Handling searches for members that do not exist.

All trainer tests passed, and temporary test records were removed after testing.