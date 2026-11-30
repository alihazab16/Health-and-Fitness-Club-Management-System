
from app.database import Base, engine

from app.models.admin_staff import AdminStaff
from app.models.room import Room
from app.models.trainer import Trainer
from app.models.trainer_availability import TrainerAvailability
from app.models.equipment import Equipment
from app.models.maintenance_record import MaintenanceRecord
from app.models.fitness_class import FitnessClass


def create_admin_tables():

    Base.metadata.create_all(
        bind=engine,
        tables=[
            AdminStaff.__table__,
            Room.__table__,
            Trainer.__table__,
            TrainerAvailability.__table__,
            Equipment.__table__,
            MaintenanceRecord.__table__,
            FitnessClass.__table__
        ]
    )

    print("Admin database tables created successfully.")


if __name__ == "__main__":
    create_admin_tables()
