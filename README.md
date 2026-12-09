### Video link [https://youtu.be/hMWlqu-kAsU?si=m0MJmMrSc5fo7X7V](https://youtu.be/DY6L5ldzYrI?si=f2wrWpv-DylzmOOK)

## Compile and run

From the project root, create and activate a virtual environment, then install
the dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root and set `DATABASE_URL` to your
PostgreSQL connection URL:

```text
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/database_name
```

## Set up the database

After creating the PostgreSQL database and configuring your `.env` file, run
the following commands from the project root:

```powershell
python -m scripts.create_db
python -m scripts.create_admin_features
python -m scripts.seed_admin
python -m scripts.seed_member
```

These commands create the database tables, set up the additional administrative
database features, and insert the initial administrative and member data.

## Run the application

```powershell
python -m app.main
```

# Health-and-Fitness-Club-Management-System

The objective of this project is to design and implement a functional Health and Fitness Club
Management System that operates as a centralized, database‑driven platform for managing the
daily activities and operations of a modern fitness center. The center offers both individual
personal training sessions and group fitness classes, and the system must be capable of
supporting both modalities with appropriate scheduling, capacity management, and trainer
coordination. The application will support three distinct categories of users—members, trainers,
and administrative staff—each with specialized access privileges and clearly defined functional
responsibilities. It will rely on a relational database (PostgreSQL) for persistent storage and
retrieval of data, with a focus on ensuring consistency, normalization, and data integrity across all
functional modules.

## Features

### Member
- Manage member profiles.
- View the member dashboard.
- Set and update fitness goals.
- Record and view health measurements.
- Book, reschedule, cancel, and view personal training sessions.
- Register for group fitness classes.

### Trainer
- Set trainer availability.
- View assigned personal training sessions.
- View assigned fitness classes.
- Look up member information, including their current fitness goal and latest health metric.

### Administrative Staff
- Manage trainers, rooms, equipment, and administrative staff.
- Report and manage equipment maintenance issues.
- Create, update, view, and cancel fitness classes.
- Manage room assignments and scheduling.
