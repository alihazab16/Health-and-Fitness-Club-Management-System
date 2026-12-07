### Video link
https://youtube.com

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
- Register and manage member profiles.
- Set and update fitness goals.
- Record and view health measurements.
- View trainer schedules.
- Book, reschedule, cancel, and view personal training sessions.

### Trainer
- Set trainer availability.
- View scheduled personal training sessions.
- Look up member information.

### Administrative Staff
- View and manage trainers, rooms, equipment, and administrative staff.
- Report and manage equipment maintenance issues.
- Assign and resolve maintenance tasks.
- Manage fitness classes, including creating, updating, viewing, and cancelling classes.
- Change room assignments for fitness classes and personal training sessions.

## Technologies Used

- Python
- PostgreSQL
- SQLAlchemy ORM
- psycopg
- python-dotenv

## Database Design

The system uses PostgreSQL as its relational database. SQLAlchemy ORM is used to define database models and interact with the database through Python. Database relationships and constraints help maintain data consistency and integrity.

The Entity Relationship Diagram (ERD) is included in the `docs` folder.

## Running the Application

Once the environment and database have been configured, run the application from the project root:

```powershell
python -m app.main
```

## Testing

The project includes tests for member, trainer, administrative, and database functionality. Individual test modules can be run from the project root using:

```powershell
python -m tests.testTrainer
python -m tests.testMember
python -m tests.testAdmin
```

