-- Query Examples: Riot Match Data
-- Real examples using imported match data
-- Session 1999: NA1_5508849601 (3/8/26 Flex 5s - 25 min WIN)
-- Session 2000: NA1_5508872714 (3/8/26 game 2)

-- ============================================================================
-- BASIC QUERIES - Native Columns (Fast)
-- ============================================================================

-- 1. See all players in a match
SELECT 
    player_id,
    champion_name,
    kills,
    deaths,
    assists,
    ROUND((kills + assists)::numeric / NULLIF(deaths, 0), 2) as kda_ratio,
    win,
    gold_earned
FROM app.riot_match_stats
WHERE session_id = 1999
ORDER BY team_id, player_id;


-- 2. Who carried? (highest kills)
SELECT 
    player_id,
    champion_name,
    kills,
    deaths,
    assists,
    total_damage_dealt_to_champions as damage
FROM app.riot_match_stats
WHERE session_id = 1999
ORDER BY kills DESC;


-- 3. Overall squad performance (all matches)
SELECT 
    player_id,
    COUNT(*) as games_played,
    SUM(CASE WHEN win THEN 1 ELSE 0 END) as wins,
    ROUND(100.0 * SUM(CASE WHEN win THEN 1 ELSE 0 END) / COUNT(*), 1) as win_rate,
    ROUND(AVG(kills), 1) as avg_kills,
    ROUND(AVG(deaths), 1) as avg_deaths,
    ROUND(AVG(assists), 1) as avg_assists
FROM app.riot_match_stats
GROUP BY player_id
ORDER BY win_rate DESC;


-- 4. Champion pool for each player
SELECT 
    player_id,
    champion_name,
    COUNT(*) as games,
    SUM(CASE WHEN win THEN 1 ELSE 0 END) as wins
FROM app.riot_match_stats
GROUP BY player_id, champion_name
ORDER BY player_id, games DESC;


-- ============================================================================
-- JSONB QUERIES - Advanced Stats (Flexible)
-- ============================================================================

-- 5. Gold and damage efficiency (one match)
SELECT 
    player_id,
    champion_name,
    kills, deaths, assists,
    
    -- JSONB fields
    (extended_stats->'challenges'->>'goldPerMinute')::numeric as gpm,
    (extended_stats->'challenges'->>'damagePerMinute')::numeric as dpm,
    (extended_stats->'challenges'->>'killParticipation')::numeric * 100 as kp_percent
    
FROM app.riot_match_stats
WHERE session_id = 1999
ORDER BY dpm DESC;


-- 6. Vision control comparison
SELECT 
    player_id,
    champion_name,
    vision_score,
    wards_placed,
    wards_killed,
    
    -- Advanced vision from JSONB
    (extended_stats->>'detectorWardsPlaced')::integer as control_wards,
    (extended_stats->'challenges'->>'visionScorePerMinute')::numeric as vspm
    
FROM app.riot_match_stats
WHERE session_id = 1999
ORDER BY vision_score DESC;


-- 7. Farm efficiency (CS and gold)
SELECT 
    player_id,
    champion_name,
    total_minions_killed as cs,
    gold_earned,
    
    -- JSONB economics
    (extended_stats->'challenges'->>'goldPerMinute')::numeric as gpm,
    (extended_stats->>'goldSpent')::integer as gold_spent,
    (extended_stats->>'totalMinionsKilled')::integer + 
        COALESCE((extended_stats->>'neutralMinionsKilled')::integer, 0) as total_cs
    
FROM app.riot_match_stats
WHERE session_id = 1999
ORDER BY gpm DESC;


-- 8. Team damage contribution
SELECT 
    player_id,
    champion_name,
    total_damage_dealt_to_champions,
    
    -- How much of team's total damage?
    (extended_stats->'challenges'->>'teamDamagePercentage')::numeric * 100 as team_dmg_pct,
    
    -- How much damage tanked?
    (extended_stats->'challenges'->>'damageTakenOnTeamPercentage')::numeric * 100 as team_tank_pct
    
FROM app.riot_match_stats
WHERE session_id = 1999
ORDER BY team_dmg_pct DESC;


-- ============================================================================
-- MULTI-MATCH ANALYSIS
-- ============================================================================

-- 9. Compare performance across both matches
SELECT 
    session_id,
    player_id,
    champion_name,
    kills, deaths, assists,
    (extended_stats->'challenges'->>'goldPerMinute')::numeric as gpm,
    (extended_stats->'challenges'->>'damagePerMinute')::numeric as dpm,
    win
FROM app.riot_match_stats
WHERE session_id IN (1999, 2000)
ORDER BY session_id, player_id;


-- 10. Best individual performances (across all matches)
SELECT 
    session_id,
    player_id,
    champion_name,
    kills,
    deaths,
    assists,
    ROUND((kills + assists)::numeric / NULLIF(deaths, 0), 2) as kda,
    (extended_stats->'challenges'->>'damagePerMinute')::numeric as dpm
FROM app.riot_match_stats
ORDER BY (kills + assists)::numeric / NULLIF(deaths, 0) DESC
LIMIT 10;


-- 11. Who plays what champion?
SELECT 
    player_id,
    champion_name,
    COUNT(*) as times_played,
    ROUND(AVG(kills), 1) as avg_kills,
    ROUND(AVG((extended_stats->'challenges'->>'goldPerMinute')::numeric), 1) as avg_gpm
FROM app.riot_match_stats
GROUP BY player_id, champion_name
ORDER BY player_id, times_played DESC;


-- ============================================================================
-- SQUAD ANALYTICS
-- ============================================================================

-- 12. Match history summary
SELECT 
    s.session_id,
    s.played_on,
    s.result,
    s.external_ref as riot_match_id,
    COUNT(r.player_id) as squad_members,
    STRING_AGG(r.champion_name, ', ' ORDER BY r.player_id) as champions
FROM app.session s
JOIN app.riot_match_stats r ON r.session_id = s.session_id
WHERE s.source = 'riot_api'
GROUP BY s.session_id, s.played_on, s.result, s.external_ref
ORDER BY s.played_on DESC;


-- 13. Squad synergy - who plays together most?
SELECT 
    a.player_id as player_1,
    b.player_id as player_2,
    COUNT(*) as games_together,
    SUM(CASE WHEN a.win THEN 1 ELSE 0 END) as wins_together,
    ROUND(100.0 * SUM(CASE WHEN a.win THEN 1 ELSE 0 END) / COUNT(*), 1) as win_rate
FROM app.riot_match_stats a
JOIN app.riot_match_stats b 
    ON a.session_id = b.session_id 
    AND a.player_id < b.player_id
GROUP BY a.player_id, b.player_id
ORDER BY games_together DESC;


-- 14. Objective control by match
SELECT 
    session_id,
    player_id,
    champion_name,
    
    -- Objectives from JSONB
    COALESCE((extended_stats->'challenges'->>'baronTakedowns')::integer, 0) as barons,
    COALESCE((extended_stats->'challenges'->>'dragonTakedowns')::integer, 0) as dragons,
    COALESCE((extended_stats->'challenges'->>'turretTakedowns')::integer, 0) as turrets,
    
    -- Objective damage
    (extended_stats->>'damageDealtToObjectives')::integer as obj_damage
    
FROM app.riot_match_stats
WHERE session_id = 1999
ORDER BY obj_damage DESC;


-- ============================================================================
-- EXPLORATION QUERIES
-- ============================================================================

-- 15. What JSONB fields are available?
SELECT jsonb_object_keys(extended_stats) as top_level_fields
FROM app.riot_match_stats
WHERE session_id = 1999
LIMIT 1;


-- 16. What's in the challenges object?
SELECT jsonb_object_keys(extended_stats->'challenges') as challenge_metrics
FROM app.riot_match_stats
WHERE session_id = 1999
LIMIT 1;


-- 17. See raw JSONB for one player (pretty printed)
SELECT 
    player_id,
    champion_name,
    jsonb_pretty(extended_stats->'challenges') as challenges_data
FROM app.riot_match_stats
WHERE session_id = 1999 AND player_id = 1;


-- ============================================================================
-- PERFORMANCE QUERIES
-- ============================================================================

-- 18. Fastest query (native columns only)
EXPLAIN ANALYZE
SELECT champion_name, AVG(kills)
FROM app.riot_match_stats
GROUP BY champion_name;


-- 19. JSONB query (still fast with GIN index)
EXPLAIN ANALYZE
SELECT champion_name, AVG((extended_stats->'challenges'->>'goldPerMinute')::numeric)
FROM app.riot_match_stats
GROUP BY champion_name;


-- ============================================================================
-- USEFUL TEMPLATES (replace session_id as needed)
-- ============================================================================

-- Template: See one match's stats
SELECT 
    player_id,
    champion_name,
    kills, deaths, assists,
    (extended_stats->'challenges'->>'goldPerMinute')::numeric as gpm,
    win
FROM app.riot_match_stats
WHERE session_id = 1999;


-- Template: Compare player performance
SELECT 
    player_id,
    COUNT(*) as games,
    ROUND(AVG(kills), 1) as avg_kills,
    ROUND(AVG((extended_stats->'challenges'->>'damagePerMinute')::numeric), 0) as avg_dpm
FROM app.riot_match_stats
GROUP BY player_id;


-- Template: Find a specific stat
SELECT 
    player_id,
    champion_name,
    (extended_stats->'challenges'->>'YOUR_STAT_HERE')::numeric as stat_value
FROM app.riot_match_stats
WHERE session_id = 1999;
