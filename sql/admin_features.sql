
-- View for unresolved equipment maintenance records
CREATE OR REPLACE VIEW open_maintenance AS
SELECT
    m.maintenance_id,
    e.equipment_name,
    r.room_name,
    m.issue_description,
    m.reported_at,
    m.status,
    m.logged_by,
    m.assigned_to
FROM maintenance_record m
JOIN equipment e ON m.equipment_id = e.equipment_id
JOIN room r ON e.room_id = r.room_id
WHERE m.status <> 'Resolved';


-- Function to maintain the resolution timestamp
CREATE OR REPLACE FUNCTION set_maintenance_resolved_at()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'Resolved' THEN
        IF NEW.resolved_at IS NULL THEN
            NEW.resolved_at := LOCALTIMESTAMP;
        END IF;
    ELSE
        NEW.resolved_at := NULL;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


-- Trigger for maintenance resolution
CREATE OR REPLACE TRIGGER maintenance_resolved_trigger
BEFORE INSERT OR UPDATE OF status, resolved_at
ON maintenance_record
FOR EACH ROW
EXECUTE FUNCTION set_maintenance_resolved_at();


-- Index for equipment maintenance searches
CREATE INDEX IF NOT EXISTS idx_maintenance_equipment
ON maintenance_record(equipment_id);



