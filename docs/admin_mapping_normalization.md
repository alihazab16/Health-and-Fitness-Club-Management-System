# Admin Part: ER-to-Relational Mapping and Normalization

This section covers the entities and relationships associated with the Admin part of the system: AdminStaff, Equipment, MaintenanceRecord and FitnessClass. It also covers room booking for fitness classes and personal training sessions.

Primary keys are marked **PK**, and foreign keys are marked **FK**.

## 1. ER-to-relational mapping

| ER element | Mapping rule (Lecture 10) | Relation |
|---|---|---|
| AdminStaff (regular entity) | Step 1: regular entity becomes its own relation | admin_staff |
| Equipment (regular entity) | Step 1: regular entity becomes its own relation | equipment |
| MaintenanceRecord (regular entity) | Step 1: regular entity becomes its own relation | maintenance_record |
| FitnessClass (regular entity) | Step 1: regular entity becomes its own relation | fitness_class |
| Room 1:N Equipment | Step 4: add the room's primary key as a foreign key on the N side | equipment.room_id |
| Equipment 1:N MaintenanceRecord | Step 4: add equipment_id as a foreign key | maintenance_record.equipment_id |
| AdminStaff logs maintenance records (1:N) | Step 4: add admin_id as a foreign key | maintenance_record.logged_by |
| AdminStaff is assigned maintenance records (1:N) | Step 4: add a nullable foreign key because a record may not be assigned yet | maintenance_record.assigned_to |
| Trainer 1:N FitnessClass | Step 4: add trainer_id as a foreign key | fitness_class.trainer_id |
| Room 1:N FitnessClass | Step 4: add room_id as a foreign key | fitness_class.room_id |
| AdminStaff 1:N FitnessClass | Step 4: add admin_id as a foreign key | fitness_class.admin_id |
| Room 1:N PTSession | Step 4: add room_id as a foreign key | pt_session.room_id |

### Relational schemas

- admin_staff(admin_id PK, first_name, last_name, email)
- equipment(equipment_id PK, equipment_name, status, room_id FK → room)
- maintenance_record(maintenance_id PK, equipment_id FK → equipment, logged_by FK → admin_staff, assigned_to FK → admin_staff, issue_description, reported_at, status, resolved_at)
- fitness_class(class_id PK, class_name, trainer_id FK → trainer, room_id FK → room, admin_id FK → admin_staff, start_time, end_time, capacity, status)

### Keys and constraints (Lecture 4)

| Relation | Constraints |
|---|---|
| admin_staff | PK admin_id; first_name, last_name and email are NOT NULL |
| equipment | PK equipment_id; FK room_id; all non-key attributes are NOT NULL |
| maintenance_record | PK maintenance_id; FKs equipment_id, logged_by and assigned_to; assigned_to and resolved_at can be NULL |
| fitness_class | PK class_id; FKs trainer_id, room_id and admin_id; CHECK start_time < end_time; CHECK capacity > 0; all non-key attributes are NOT NULL |

Additional validation is implemented in the application. This includes checking that the class capacity does not exceed the room capacity, checking trainer availability, and preventing overlapping room and trainer bookings when creating or updating fitness classes.

## 2. Functional dependencies and normalization (Lecture 14)

### admin_staff

- **FD:** admin_id → first_name, last_name, email
- **Candidate key:** {admin_id}
- **1NF:** All attributes contain atomic values.
- **2NF:** The primary key contains one attribute, so there are no partial dependencies.
- **3NF / BCNF:** All non-key attributes depend on admin_id, and there are no assumed dependencies between non-key attributes.

The full name is calculated using first_name and last_name rather than being stored separately.

### equipment

- **FD:** equipment_id → equipment_name, status, room_id
- **Candidate key:** {equipment_id}
- **1NF:** All attributes are atomic.
- **2NF:** There are no partial dependencies.
- **3NF / BCNF:** All non-key attributes depend on equipment_id, with no assumed transitive dependencies.

Room details such as room_name and capacity are stored in the room relation instead of being repeated for each piece of equipment.

### maintenance_record

- **FD:** maintenance_id → equipment_id, logged_by, assigned_to, issue_description, reported_at, status, resolved_at
- **Candidate key:** {maintenance_id}
- **1NF:** Each attribute contains a single value.
- **2NF:** There are no partial dependencies.
- **3NF / BCNF:** All non-key attributes depend on maintenance_id, with no assumed transitive dependencies.

Equipment names and administrator details are stored in their own relations. This avoids repeating the same information in multiple maintenance records.

Multiple maintenance records can exist for the same equipment, allowing the system to maintain its repair history.

### fitness_class

- **FD:** class_id → class_name, trainer_id, room_id, admin_id, start_time, end_time, capacity, status
- **Candidate key:** {class_id}
- **1NF:** All attributes are atomic.
- **2NF:** There are no partial dependencies.
- **3NF / BCNF:** All non-key attributes depend on class_id, with no assumed transitive dependencies.

Trainer, room and administrator details are stored in separate relations. The class capacity is separate from the room capacity because a class may have a smaller capacity than the room it is assigned to.

Under the functional dependencies identified above, all four admin relations satisfy BCNF and therefore also satisfy 3NF.

## 3. View, trigger and index

### View — open_maintenance

The open_maintenance view joins maintenance_record, equipment and room. It displays maintenance records that have not been resolved, along with the equipment name and room name.

Resolved maintenance records remain in the database for maintenance history but are excluded from the view.

### Trigger — maintenance_resolved_trigger

The trigger executes before inserting a maintenance record or updating its status or resolved_at attribute.

If the status becomes Resolved and resolved_at is NULL, the trigger sets resolved_at to LOCALTIMESTAMP. If the status is not Resolved, resolved_at is set to NULL.

This helps maintain consistency between the maintenance status and resolution timestamp.

### Index — idx_maintenance_equipment

The index is created on maintenance_record(equipment_id).

Its purpose is to improve searches for maintenance records associated with a particular piece of equipment. This is useful when checking whether equipment still has unresolved issues.

## 4. Main queries in relational algebra and tuple relational calculus

### Maintenance records

RA: maintenance_record

TRC: { t | t ∈ maintenance_record }

The application presents these records in descending order of reported_at.

### Unresolved maintenance records

RA: σ(status ≠ 'Resolved')(maintenance_record)

TRC: { t | t ∈ maintenance_record ∧ t.status ≠ 'Resolved' }

The SQL view additionally joins the equipment and room relations to display their names.

### Overlapping fitness classes

Let s and e represent the requested start and end times.

RA: σ(status ≠ 'Cancelled' ∧ start_time < e ∧ end_time > s)(fitness_class)

TRC: { t | t ∈ fitness_class ∧ t.status ≠ 'Cancelled' ∧ t.start_time < e ∧ t.end_time > s }

Additional conditions on room_id or trainer_id are used to detect booking conflicts. The same overlap condition is used when checking scheduled PT sessions.

## 5. ORM mapping (SQLAlchemy)

Each admin relation is represented by a Python class in app/models/:

- AdminStaff
- Equipment
- MaintenanceRecord
- FitnessClass

The classes inherit from Base and use mapped_column() to define attributes, data types, primary keys and foreign keys. CheckConstraint is used to define the fitness class time and capacity constraints.

The models are registered in app/models/__init__.py, allowing Base.metadata.create_all() in scripts/create_db.py to generate the database tables in foreign-key order.

The admin functions use SQLAlchemy sessions to insert, retrieve and update records. Changes are saved using db.commit(). The SQL view, trigger and index are defined in sql/admin_features.sql and installed using scripts/create_admin_features.py.

## 6. Implemented admin operations

### Equipment maintenance

Administrators can report equipment issues, view maintenance records, assign repairs and resolve maintenance records. Equipment is marked as Under Maintenance when an issue is reported. It becomes Available once all unresolved maintenance records for that equipment have been resolved.

### Fitness class management

Administrators can create, view, update and cancel fitness classes. The application validates trainer availability, room capacity, class times and overlapping bookings.

### Room booking

Administrators can change the assigned room for fitness classes and upcoming scheduled PT sessions. The application checks for conflicts with existing fitness classes and scheduled PT sessions before saving the new room assignment.

## 7. Testing

The admin functionality was tested using automated tests and manual interaction with the terminal interface.

The tests covered:

- Primary and foreign key validation.
- Equipment maintenance reporting, assignment and resolution.
- Fitness class creation, updating and cancellation.
- Invalid room capacities.
- Conflicting room and trainer bookings.
- Back-to-back bookings.
- Conflicts between fitness classes and scheduled PT sessions on the admin side.
- Successful and unsuccessful PT session room reassignment.
- SQL view, resolution timestamp trigger and index creation.

The admin regression tests also passed on a fresh PostgreSQL database containing the combined member, trainer and admin schema.