### Video link https://youtube.com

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
