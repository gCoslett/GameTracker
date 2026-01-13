--Indexing groups of boys,
--Allows us to streamline complex pvp metrics for historical games/sessions


--generate our boy variations into one row per session 
CREATE OR REPLACE VIEW app.v_team_roster AS
SELECT
    s.session_id,
    COALESCE(NULLIF(r.team, ''), 'unknown') AS team,
    s.played_on,
    s.result,
    ARRAY_AGG(r.player_id ORDER BY r.player_id) AS roster
FROM app.session s
JOIN app.result r ON r.session_id = s.session_id
WHERE r.player_id IS NOT NULL
GROUP BY s.session_id, COALESCE(NULLIF(r.team, ''), 'unknown'), s.played_on, s.result;


--drop old and create new materialized view
DROP MATERIALIZED VIEW IF EXISTS app.mv_team_roster;
CREATE MATERIALIZED VIEW app.mv_team_roster AS
SELECT * FROM app.v_team_roster;


--making sure intarray ops are available
CREATE EXTENSION IF NOT EXISTS intarray;


--GIN index with the intarray operator class for @>
DROP INDEX IF EXISTS mv_team_roster_roster_gin_idx;
CREATE INDEX mv_team_roster_roster_gin_idx ON app.mv_team_roster USING GIN (roster gin__int_ops);


CREATE INDEX IF NOT EXISTS mv_team_roster_played_on_idx
ON app.mv_team_roster (played_on DESC);


--refresh for new entries
REFRESH MATERIALIZED VIEW app.mv_team_roster;

















