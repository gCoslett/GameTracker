import os
import psycopg
from typing import Any, Dict, List, Optional, Tuple
from psycopg.rows import dict_row
from psycopg.types.json import Json
from datetime import date

DSN = os.getenv(
        "DB_DSN",
        "dbname=gametracker user=app_owner password=password host=localhost",
)

#returns a new postgres conection, so query returns are cleanly serialized to JSON
def get_conn():
    return psycopg.connect(DSN, row_factory=dict_row)


#returns total number of app.session rows for pagination, pages/has_next? 
def count_sessions(
    result: Optional[str] = None,
    game_type_id: Optional[int] = None,
    played_from: Optional[date] = None,
    played_to: Optional[date] = None,
) -> int:
    where = []
    params: List[Any] = []

    if result is not None:
        where.append("result = %s")
        params.append(result)
    if game_type_id is not None:
        where.append("game_type_id = %s")
        params.append(game_type_id)
    if played_from is not None:
        where.append("played_on >= %s")
        params.append(played_from)
    if played_to is not None:
        where.append("played_on <= %s")
        params.append(played_to)

#only using WHERE if the query asks for it, additional streamlining
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS n FROM app.session {where_sql}", tuple(params))
        return cur.fetchone()["n"]


#returns sessions ordered by played_on desc then session_id desc, with additional optional filters
def list_sessions(
    offset: int,
    limit: int,
    result: Optional[str] = None,
    game_type_id: Optional[int] = None,
    played_from: Optional[date] = None,
    played_to: Optional[date] = None,

) -> List[Dict[str, Any]]:
    where = []
    params: List[Any] = []

    if result is not None:
        where.append("s.result = %s")
        params.append(result)
    if game_type_id is not None:
        where.append("s.game_type_id = %s")
        params.append(game_type_id)
    if played_from is not None:
        where.append("s.played_on >= %s")
        params.append(played_from)
    if played_to is not None:
        where.append("s.played_on <= %s")
        params.append(played_to)

#only using WHERE if the query asks for it, additional streamlining 
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    params.extend([offset, limit])

    sql = f"""
        SELECT s.session_id, s.game_id, s.played_on, s.result
        FROM app.session AS s
        {where_sql}
        ORDER BY s.played_on DESC, s.session_id DESC
        OFFSET %s LIMIT %s
        """

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


#returns single session row by its ID
def get_session(session_id: int) -> Optional[Dict[str, Any]]:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT session_id, game_id, played_on, result
            FROM app.session
            WHERE session_id = %s
            """,
            (session_id,),
        )
        return cur.fetchone()


#returns result table rows for a given session
def list_results_for_session(session_id: int) -> List[Dict[str, Any]]:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT player_id, score, placement, team, metrics
            FROM app.result
            WHERE session_id = %s
            """,
            (session_id,),
        )
        return cur.fetchall()


#calculate stack winrate, uses GIN indexed boys
#optionally filter by played_on date range
def stack_winrate(
        player_ids: List[int],
        exact: bool = False,
        played_from: Optional[date] = None,
        played_to: Optional[date] = None,
) -> Dict[str, Any]:
    if not player_ids:
        raise ValueError("player_ids cannot be empty")
    where = []
    params: List[Any] = []
#Array predicate
#order-insensitive exact match
    if exact:
        where.append("roster = %s::int[]")
        params.append(sorted(player_ids))
#roster contains all
    else:
        where.append("roster @> %s::int[]")
        params.append(sorted(player_ids))
#date filters
    if played_from is not None:
        where.append("played_on >= %s")
        params.append(played_from)
    if played_to is not None:
        where.append("played_on <= %s")
        params.append(played_to)

    where_sql = "WHERE " + " AND ".join(where)
    
    sql = f"""
        SELECT COUNT(*) AS games,
            SUM(CASE WHEN result='win' THEN 1 ELSE 0 END) AS wins,
            SUM(CASE WHEN result='loss' THEN 1 ELSE 0 END) AS losses
        FROM app.mv_team_roster
        {where_sql}
        """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        row = cur.fetchone()

    games = row["games"] or 0
    wins = row["wins"] or 0
    losses = row["losses"] or 0
    win_rate_pct = round(100.0 * wins / games, 2) if games else 0.0
    return {"games": games, "wins": wins, "losses": losses, "win_rate_pct": win_rate_pct}


#refreshes the materialized view app.mv_team_roster 
def refresh_team_roster_mv(concurrently: bool = True) -> None:
    sql = (
        "REFRESH MATERIALIZED VIEW CONCURRENTLY app.mv_team_roster"
        if concurrently 
        else "REFRESH MATERIALIZED VIEW app.mv_team_roster"
    ) 
    with get_conn() as conn, conn.cursor() as cur: 
        try: 
            cur.execute(sql) 
        except psycopg.Error: 
            cur.execute("REFRESH MATERIALIZED VIEW app.mv_team_roster")


#Returns sessions from app.mv_team_roster matching the given player_ids, w/ date filters and pagination
def list_stack_games(
        player_ids: List[int],
        exact: bool = False,
        played_from: Optional[date] = None,
        played_to: Optional[date] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
    if not player_ids:
        raise ValueError("player_ids cannot be empty")

    where = []
    params: List[Any] = []

#array predicate    
    if exact:
        where.append("roster = %s::int[]")
        params.append (sorted(player_ids))
    else:
        where.append("roster @> %s::int[]")
        params.append(sorted(player_ids))

    if played_from is not None:
        where.append("played_on >= %s")
        params.append(played_from)
    if played_to is not None:
        where.append("played_on <= %s")
        params.append(played_to)

    where_sql = "WHERE " + " AND ".join(where)

    sql = f"""
    SELECT session_id, team, played_on, result, roster
    FROM app.mv_team_roster
    {where_sql}
    ORDER BY played_on DESC, session_id DESC
    OFFSET %s LIMIT %s
    """
    params.extend([offset, limit])

    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


def create_session_with_results(
        game_id: int,
        played_on: date,
        players: List[Dict[str, Any]],
        game_type_id: Optional[int] = None,
        result: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> int:
    """
    Insert a session and its player results in one trasaction.
    Returns the new session_id.
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            #Insert session
            cur.execute(
                    """
                    INSERT INTO app.session (game_id, game_type_id, played_on, result, notes, source)
                    VALUES (%s, %s, %s, %s, %s, 'manual')
                    RETURNING session_id
                    """,
                    (game_id, game_type_id, played_on, result, notes)
            )
            session_id = cur.fetchone()["session_id"]

            #Insert all player results
            for player in players:
                cur.execute(
                    """
                    INSERT INTO app.result (session_id, player_id, team, score, placement, metrics)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        session_id,
                        player["player_id"],
                        player.get("team"),
                        player.get("score"),
                        player.get("placement"),
                        Json(player.get("metrics")) if player.get("metrics") else None
                    )
                )
            conn.commit()

    #Refresh materialized view
    refresh_team_roster_mv()

    return session_id













