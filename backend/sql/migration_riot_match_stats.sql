--Riot API match data storage using hot columns + JSONB

--Riot_match_stats table
CREATE TABLE IF NOT EXISTS app.riot_match_stats (
    stats_id SERIAL PRIMARY KEY,
    
    --Foreign keys to existing tables
    session_id INTEGER NOT NULL REFERENCES app.session(session_id) ON DELETE CASCADE,
    player_id INTEGER NOT NULL REFERENCES app.boys(boy_id) ON DELETE RESTRICT,
    
    --Riot identifiers
    puuid TEXT NOT NULL,
    riot_match_id TEXT NOT NULL,
    
    --Hot Path: frequently queried stats (as native columns)
    champion_name TEXT NOT NULL,
    champion_id INTEGER NOT NULL,
    team_id INTEGER NOT NULL,  -- 100 = blue, 200 = red
    team_position TEXT,  -- TOP, JUNGLE, MIDDLE, BOTTOM, UTILITY
    
    --Combat stats
    kills INTEGER NOT NULL,
    deaths INTEGER NOT NULL,
    assists INTEGER NOT NULL,
    win BOOLEAN NOT NULL,
    
    --Eco stats
    gold_earned INTEGER,
    total_minions_killed INTEGER,  -- CS
    
    --Damage
    total_damage_dealt_to_champions INTEGER,
    total_damage_taken INTEGER,
    
    --Vision
    vision_score INTEGER,
    wards_placed INTEGER,
    wards_killed INTEGER,
    
    --Game metadata
    game_duration INTEGER,  -- in seconds
    game_creation TIMESTAMP,
    
    --Cold path: everything else stored as JSONB
    extended_stats JSONB NOT NULL,
    
    --Metadata
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    --Constraints
    UNIQUE(session_id, player_id),
    UNIQUE(riot_match_id, puuid)
);

--Indexes for performance
CREATE INDEX idx_riot_stats_session ON app.riot_match_stats(session_id);
CREATE INDEX idx_riot_stats_player ON app.riot_match_stats(player_id);
CREATE INDEX idx_riot_stats_match_id ON app.riot_match_stats(riot_match_id);
CREATE INDEX idx_riot_stats_champion ON app.riot_match_stats(champion_name);
CREATE INDEX idx_riot_stats_game_creation ON app.riot_match_stats(game_creation DESC);

-- GIN index for JSONB queries so we can query nested fields for metrics
CREATE INDEX idx_riot_stats_extended_gin ON app.riot_match_stats USING GIN (extended_stats);

--Index specific JSONB paths we query often
CREATE INDEX idx_riot_stats_gpm ON app.riot_match_stats 
    ((extended_stats->'challenges'->>'goldPerMinute'));

CREATE INDEX idx_riot_stats_dpm ON app.riot_match_stats 
    ((extended_stats->'challenges'->>'damagePerMinute'));

--Trigger to auto update updated_at
CREATE OR REPLACE FUNCTION app.update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_riot_stats_modtime
    BEFORE UPDATE ON app.riot_match_stats
    FOR EACH ROW
    EXECUTE FUNCTION app.update_modified_column();

--Grant permissions
GRANT SELECT, INSERT, UPDATE, DELETE ON app.riot_match_stats TO app_runtime;
GRANT USAGE, SELECT ON SEQUENCE app.riot_match_stats_stats_id_seq TO app_runtime;

--Add comment explaining the hybrid approach
COMMENT ON TABLE app.riot_match_stats IS 
'Riot API match statistics using hybrid storage: frequently-queried fields as columns, everything else in JSONB extended_stats';

COMMENT ON COLUMN app.riot_match_stats.extended_stats IS 
'JSONB blob containing all participant data not stored in dedicated columns. Query with: extended_stats->''challenges''->>''damagePerMinute''';






