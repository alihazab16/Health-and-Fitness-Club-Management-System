
from sqlalchemy import text, inspect

from app.database import engine


with engine.connect() as connection:
    transaction = connection.begin()

    try:
        admin_id = connection.execute(text("""
            INSERT INTO admin_staff (first_name, last_name, email)
            VALUES ('Test', 'Admin', 'featuretest@example.com')
            RETURNING admin_id
        """)).scalar_one()

        room_id = connection.execute(text("""
            INSERT INTO room (room_name, capacity)
            VALUES ('Test Gym', 30)
            RETURNING room_id
        """)).scalar_one()

        equipment_id = connection.execute(text("""
            INSERT INTO equipment (equipment_name, status, room_id)
            VALUES ('Test Treadmill', 'Under Maintenance', :room_id)
            RETURNING equipment_id
        """), {"room_id": room_id}).scalar_one()

        maintenance_id = connection.execute(text("""
            INSERT INTO maintenance_record (
                equipment_id, logged_by, issue_description,
                reported_at, status
            )
            VALUES (
                :equipment_id, :admin_id, 'Broken motor',
                LOCALTIMESTAMP, 'Open'
            )
            RETURNING maintenance_id
        """), {
            "equipment_id": equipment_id,
            "admin_id": admin_id
        }).scalar_one()

        # Test the view
        record = connection.execute(text("""
            SELECT *
            FROM open_maintenance
            WHERE maintenance_id = :maintenance_id
        """), {
            "maintenance_id": maintenance_id
        }).mappings().one()

        assert record["equipment_name"] == "Test Treadmill"
        assert record["room_name"] == "Test Gym"
        assert record["status"] == "Open"

        print("Open maintenance view passed")

        # Resolve the record directly using SQL
        connection.execute(text("""
            UPDATE maintenance_record
            SET status = 'Resolved'
            WHERE maintenance_id = :maintenance_id
        """), {"maintenance_id": maintenance_id})

        # Check that the trigger set resolved_at
        resolved_at = connection.execute(text("""
            SELECT resolved_at
            FROM maintenance_record
            WHERE maintenance_id = :maintenance_id
        """), {
            "maintenance_id": maintenance_id
        }).scalar_one()

        assert resolved_at is not None

        print("Resolution timestamp trigger passed")
        print("Resolved at:", resolved_at)

        # Resolved records should disappear from the view
        record = connection.execute(text("""
            SELECT *
            FROM open_maintenance
            WHERE maintenance_id = :maintenance_id
        """), {
            "maintenance_id": maintenance_id
        }).first()

        assert record is None

        print("Resolved record excluded from view")

        # Test resetting the resolution timestamp
        connection.execute(text("""
            UPDATE maintenance_record
            SET status = 'Open'
            WHERE maintenance_id = :maintenance_id
        """), {"maintenance_id": maintenance_id})

        resolved_at = connection.execute(text("""
            SELECT resolved_at
            FROM maintenance_record
            WHERE maintenance_id = :maintenance_id
        """), {
            "maintenance_id": maintenance_id
        }).scalar_one()

        assert resolved_at is None

        print("Resolution timestamp reset passed")

        # Verify the index
        indexes = inspect(connection).get_indexes(
            "maintenance_record"
        )

        assert any(
            index["name"] == "idx_maintenance_equipment"
            and index["column_names"] == ["equipment_id"]
            for index in indexes
        )

        print("Maintenance equipment index verified")

    finally:
        transaction.rollback()
        print("Temporary test data rolled back")

print("All admin database feature tests passed")



