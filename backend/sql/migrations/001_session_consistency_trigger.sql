--Migration 001: Add session game consistency trigger
-- Ensures game_type_id belongs to the correct parent_game_id

CREATE OR REPLACE FUNCTION app.check_session_game_consistency()
RETURNS TRIGGER AS $$
BEGIN
    -- If game_type_id is provided, verify it matches game_id
    IF NEW.game_type_id IS NOT NULL THEN
        IF NOT EXISTS (
            SELECT 1 
            FROM app.game_type 
            WHERE game_type_id = NEW.game_type_id 
            AND parent_game_id = NEW.game_id
        ) THEN
            RAISE EXCEPTION 'game_type_id % does not belong to game_id %', 
                NEW.game_type_id, NEW.game_id;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER session_game_consistency_check
    BEFORE INSERT OR UPDATE ON app.session
    FOR EACH ROW
    EXECUTE FUNCTION app.check_session_game_consistency();



































