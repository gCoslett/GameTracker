#Database functions for Riot API match data
#Handles import and querying of League of Legends match statistics

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

from config import DB_DSN, PUUID_TO_PLAYER

logger = logging.getLogger("riot-db")


def get_conn():
    """Get database connection with dict row factory"""
    return psycopg.connect(DB_DSN, row_factory=dict_row)


def create_session_for_match(
    match_id: str,
    game_creation: datetime,
    game_type_id: Optional[int] = None,
    result: Optional[str] = None
) -> int:
    """
    Create a session record for a Riot match
    
    Args:
        match_id: Riot match ID (e.g., "NA1_5508849601")
        game_creation: When the game was created
        game_type_id: Optional game type (ARAM, Ranked, etc.)
        result: Optional win/loss/remake
    
    Returns:
        session_id of the created/existing session
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO app.session (
                    game_id, 
                    played_on, 
                    source, 
                    external_ref,
                    game_type_id,
                    result,
                    notes
                )
                VALUES (1, %s, 'riot_api', %s, %s, %s, %s)
                ON CONFLICT (source, external_ref) 
                DO UPDATE SET 
                    game_type_id = EXCLUDED.game_type_id,
                    result = EXCLUDED.result
                RETURNING session_id
                """,
                (
                    game_creation.date(),
                    match_id,
                    game_type_id,
                    result,
                    f"Imported from Riot API: {match_id}"
                )
            )
            session_id = cur.fetchone()['session_id']
            conn.commit()
            
    logger.info(f"Created session {session_id} for match {match_id}")
    return session_id


def save_participant_stats(
    session_id: int,
    player_id: int,
    participant_data: Dict[str, Any],
    riot_match_id: str,
    game_duration: int,
    game_creation: datetime
) -> int:
    """
    Save a single participant's match stats
    
    Args:
        session_id: Session ID this belongs to
        player_id: Player ID (boy_id)
        participant_data: Full participant object from Riot
        riot_match_id: Match ID
        game_duration: Game duration in seconds
        game_creation: Game creation timestamp
    
    Returns:
        stats_id of created record
    """
#Extract frequently-queried fields (hot path)
    hot_fields = [
        'puuid', 'championName', 'championId', 'teamId', 'teamPosition',
        'kills', 'deaths', 'assists', 'win',
        'goldEarned', 'totalMinionsKilled',
        'totalDamageDealtToChampions', 'totalDamageTaken',
        'visionScore', 'wardsPlaced', 'wardsKilled'
    ]
    
#Everything else goes to JSONB
    extended_stats = {
        k: v for k, v in participant_data.items()
        if k not in hot_fields
    }
    
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO app.riot_match_stats (
                    session_id, player_id, puuid, riot_match_id,
                    champion_name, champion_id, team_id, team_position,
                    kills, deaths, assists, win,
                    gold_earned, total_minions_killed,
                    total_damage_dealt_to_champions, total_damage_taken,
                    vision_score, wards_placed, wards_killed,
                    game_duration, game_creation,
                    extended_stats
                )
                VALUES (
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s,
                    %s, %s,
                    %s, %s, %s,
                    %s, %s,
                    %s
                )
                ON CONFLICT (session_id, player_id) 
                DO UPDATE SET
                    extended_stats = EXCLUDED.extended_stats,
                    updated_at = NOW()
                RETURNING stats_id
                """,
                (
                    session_id,
                    player_id,
                    participant_data['puuid'],
                    riot_match_id,
                    participant_data['championName'],
                    participant_data['championId'],
                    participant_data['teamId'],
                    participant_data.get('teamPosition', ''),
                    participant_data['kills'],
                    participant_data['deaths'],
                    participant_data['assists'],
                    participant_data['win'],
                    participant_data['goldEarned'],
                    participant_data['totalMinionsKilled'],
                    participant_data['totalDamageDealtToChampions'],
                    participant_data['totalDamageTaken'],
                    participant_data.get('visionScore', 0),
                    participant_data.get('wardsPlaced', 0),
                    participant_data.get('wardsKilled', 0),
                    game_duration,
                    game_creation,
                    Json(extended_stats)
                )
            )
            stats_id = cur.fetchone()['stats_id']
            conn.commit()
    
    logger.info(f"Saved stats for player {player_id} (stats_id: {stats_id})")
    return stats_id


def import_match(match_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Import a complete Riot match
    
    Args:
        match_data: Full match JSON from Riot API
    
    Returns:
        Dict with import summary
    """
    riot_match_id = match_data['metadata']['matchId']
    game_info = match_data['info']
    
#Extract game metadata
    game_duration = game_info['gameDuration']
    game_creation = datetime.fromtimestamp(game_info['gameCreation'] / 1000)
    
#Determine results
    your_boys_results = []
    for p in game_info['participants']:
        if p['puuid'] in PUUID_TO_PLAYER:
            your_boys_results.append(p['win'])
    
#Set result if all boys had same outcome
    result = None
    if your_boys_results and all(your_boys_results):
        result = 'win'
    elif your_boys_results and not any(your_boys_results):
        result = 'loss'
    
#Create session
#going forward prob need to separate out legacy matches? Depends on historical game data available still
    session_id = create_session_for_match(
        match_id=riot_match_id,
        game_creation=game_creation,
        result=result
    )
    
#Import each participant that's in your squad
#need to change this to actually import all match data? db to store based on game data then link to boys
    imported = []
    skipped = []
    
    for participant in game_info['participants']:
        puuid = participant['puuid']
        
        if puuid in PUUID_TO_PLAYER:
            player_info = PUUID_TO_PLAYER[puuid]
            player_id = player_info['boy_id']
            player_name = player_info['name']
            
            stats_id = save_participant_stats(
                session_id=session_id,
                player_id=player_id,
                participant_data=participant,
                riot_match_id=riot_match_id,
                game_duration=game_duration,
                game_creation=game_creation
            )
            
            imported.append({
                'player_name': player_name,
                'player_id': player_id,
                'champion': participant['championName'],
                'stats_id': stats_id
            })
        else:
            skipped.append({
                'champion': participant['championName'],
                'team': 'blue' if participant['teamId'] == 100 else 'red'
            })
    
    return {
        'session_id': session_id,
        'riot_match_id': riot_match_id,
        'game_creation': game_creation.isoformat(),
        'duration_minutes': game_duration // 60,
        'imported_count': len(imported),
        'skipped_count': len(skipped),
        'imported': imported,
        'skipped': skipped
    }


def get_match_stats(session_id: int) -> List[Dict[str, Any]]:
    """Get all stats for a session"""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT 
                    stats_id,
                    player_id,
                    champion_name,
                    kills, deaths, assists,
                    win,
                    gold_earned,
                    total_damage_dealt_to_champions,
                    vision_score,
                    extended_stats
                FROM app.riot_match_stats
                WHERE session_id = %s
                ORDER BY team_id, player_id
                """,
                (session_id,)
            )
            return cur.fetchall()
