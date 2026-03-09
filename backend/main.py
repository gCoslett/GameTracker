import os
import psycopg
import logging
import time

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row
from pydantic import BaseModel
from typing import List, Optional, Any, Dict, Tuple
from datetime import date
from db import(
list_sessions, get_session, list_results_for_session, count_sessions, stack_winrate, 
list_stack_games, create_session_with_results, refresh_team_roster_mv, get_conn)
from enum import Enum

#Import Riot API routes
from riot_routes import router as riot_router

app = FastAPI(title="Game Tracker API", version="1.0.0")

app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

#Include Riot API routes
app.include_router(riot_router)

DSN = os.getenv(
        "DB_DSN",
        "dbname=gametracker user=app_owner password=password host=localhost",
)


#visibility into slow routes?
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("game-tracker")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    dur_ms = int((time.time() - start) * 1000)
    logger.info("%s %s %s (%d ms)", request.method, request.url.path, request.query_params, dur_ms)
    return response



#Pydantic models

class ResultOut(BaseModel):
    player_id: int
    score: Optional[float] = None
    placement: Optional[int] = None
    team: Optional[str] = None
    metrics: Optional[dict] = None

class SessionRow(BaseModel):
    session_id: int
    game_id: int
    played_on: date
    result: Optional[str] = None

class SessionDetail(SessionRow):
    results: List[ResultOut] = []

class ListSessionsResponse(BaseModel):
    page: int
    per_page: int
    total: int
    has_next: bool
    sessions: list[SessionRow]

class SessionResult(str, Enum):
    win = "win"
    loss = "loss"
    remake = "remake"

class StackWinrateResponse(BaseModel):
    games: int
    wins: int
    losses: int
    win_rate_pct: float

class StackGameRow(BaseModel):
    session_id: int
    team: str | None = None
    played_on: date
    result: str | None = None
    roster: list[int]

class StackGamesResponse(BaseModel):
    page: int
    per_page: int
    games: list[StackGameRow]

class PlayerResultInput(BaseModel):
    player_id: int
    team: str | None = None
    score: float | None = None
    placement: int | None = None
    metrics: dict | None = None

class CreateSessionRequest(BaseModel):
    game_id: int
    game_type_id: int | None = None
    played_on: date
    result: SessionResult | None = None
    notes: str | None = None
    players: list[PlayerResultInput]

class CreateSessionResponse(BaseModel):
    session_id: int
    game_id: int
    game_type_id: int | None
    played_on: date
    result: str | None
    players_added: int




#Routes

@app.get("/")
def read_root():
    return {
        "message": "Game Tracker API is running",
        "version": "1.0.0",
        "endpoints": {
            "sessions": "/sessions",
            "metrics": "/metrics/stack-winrate",
            "riot_api": "/riot/health",
            "docs": "/docs"
        }
    }


#returns a filterable paginated(periodical) list of sessions T
@app.get("/sessions", response_model=ListSessionsResponse)
def get_sessions(
        page: int = Query(1, ge=1, description="1-based page number"),
        per_page: int = Query(20, ge=1, le=100, description="items per page"),
        result : SessionResult | None = Query(None, description="Filter by result"),
        game_type_id: int | None = Query(None, ge=1, description="Filter by game_type_id"),
        played_from: date | None = Query(None, description="Played on or after (YYYY-MM-DD)"),
        played_to: date | None = Query(None, description="Played on or before (YYYY-MM-DD)"),
):
    total = count_sessions(
            result=result.value if result else None,
            game_type_id=game_type_id,
            played_from=played_from,
            played_to=played_to,
    )
    offset = (page - 1) * per_page
    rows = list_sessions(
            offset=offset,
            limit=per_page,
            result=result.value if result else None,
            game_type_id=game_type_id,
            played_from=played_from,
            played_to=played_to,
    )
    has_next = (offset + len(rows)) < total
    return{
            "page": page,
            "per_page": per_page,
            "total": total,
            "has_next": has_next,
            "sessions": rows,
    }


#returns one session + its result rows, request -> DB -> JSON
@app.get("/sessions/{session_id}",response_model=SessionDetail)
def get_session_detail(session_id: int):
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    results = list_results_for_session(session_id)
    session["results"] = results
    return session


#reutrns win/loss stats for a given group of boys, by exact roster match or contains given boy
#can also add date range filter
@app.get("/metrics/stack-winrate", response_model=StackWinrateResponse)
def get_stack_winrate(
        players: str = Query(..., description="Comma-separated player IDs (e.g., 1,2,3,4)"),
        exact: bool = Query(False, description="Exact roster match vs 'contains'"),
        played_from: Optional[date] = Query(None),
        played_to: Optional[date] = Query(None),
):
    try:
        player_ids = [int(p.strip()) for p in players.split(",") if p.strip()]
    except ValueError:
        raise HTTPException(status_code=422, detail="players must be comma-separated integers")

    data = stack_winrate(
            player_ids=player_ids,
            exact=exact,
            played_from=played_from,
            played_to=played_to,
            )
    return data


#returns sessions from the mv_team_roster, sessions per given players, using list_stack_games 
@app.get("/metrics/stack-games", response_model=StackGamesResponse)
def get_stack_games(
        players: str = Query(..., description="Comma-separated player IDs (e.g., 1,2,3,4)"),
        exact: bool = Query(False, description="Exact roster match vs 'contains'"),
        played_from: Optional[date] = Query(None),
        played_to: Optional[date] = Query(None),
        page: int = Query(1, ge=1, description="1-based page number"),
        per_page: int = Query(20, ge=1, le=100, description="items per page"),
):
    try:
        player_ids = [int(p.strip()) for p in players.split(",") if p.strip()]
    except ValueError:
        raise HTTPException(status_code=422, detail="players must be comma-separated integers")

    offset = (page - 1) * per_page

    games = list_stack_games(
            player_ids=player_ids,
            exact=exact,
            played_from=played_from,
            played_to=played_to,
            offset=offset,
            limit=per_page,
            )
    return{
            "page": page,
            "per_page": per_page,
            "games": games,
    }


@app.post("/sessions", response_model=CreateSessionResponse, status_code=201)
def create_session(request: CreateSessionRequest):
    """
    Create a new game session with player results
    """
    
    if not request.players:
        raise HTTPException(status_code=422, detail="At least one player required")

    try:
        session_id = create_session_with_results(
            game_id=request.game_id,
            game_type_id=request.game_type_id,
            played_on=request.played_on,
            result=request.result.value if request.result else None,
            notes=request.notes,
            players=[p.model_dump() for p in request.players]
        )

        return {
            "session_id": session_id,
            "game_id": request.game_id,
            "game_type_id": request.game_type_id,
            "played_on": request.played_on,
            "result": request.result.value if request.result else None,
            "players_added": len(request.players)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@app.get("/results/latest")
def get_latest_result():
    """Get the single most recent result row"""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT result_id, session_id, player_id, score, placement, team
                FROM app.result
                ORDER BY result_id DESC
                LIMIT 1
                """
            )
            result = cur.fetchone()
            return result if result else {}





























