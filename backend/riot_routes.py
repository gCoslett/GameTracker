#Riot API Routes for FastAPI
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, date
import logging

from riot_api import RiotAPIClient, format_match_basic

logger = logging.getLogger("riot-api-routes")
router = APIRouter(prefix="/riot", tags=["Riot API"])

#Initialize the Riot API client (will read from environment variable)
try:
    riot_client = RiotAPIClient()
    logger.info("Riot API client initialized successfully")
except ValueError as e:
    logger.warning(f"Riot API client not initialized: {e}")
    riot_client = None


#Pydantic models

#Summoner lookup
class SummonerLookupResponse(BaseModel):
    game_name: str
    tag_line: str
    puuid: str
    summoner_level: Optional[int] = None
    profile_icon_id: Optional[int] = None

#Match list
class MatchListResponse(BaseModel):
    puuid: str
    match_count: int
    match_ids: List[str]

#Match details
class MatchDetailResponse(BaseModel):
    match_id: str
    game_mode: str
    queue_name: str
    queue_id: int
    game_duration_minutes: float
    game_creation: str
    result: str
    champion: str
    kills: int
    deaths: int
    assists: int
    kda: str
    team: str
    position: str

#API health check response
class RiotHealthResponse(BaseModel):
    riot_api_configured: bool
    message: str


#Routes

@router.get("/health", response_model=RiotHealthResponse)
async def riot_health_check():
    if riot_client is None:
        return {
            "riot_api_configured": False,
            "message": "RIOT_API_KEY not set in environment"
        }
    
    return {
        "riot_api_configured": True,
        "message": "Riot API client ready"
    }


@router.get("/summoner", response_model=SummonerLookupResponse)
async def lookup_summoner(
    game_name: str = Query(..., description="Summoner game name (before #)"),
    tag_line: str = Query(..., description="Summoner tag line (after #)"),
    region: str = Query("americas", description="Region (americas, asia, europe, sea)"),
    platform: str = Query("na1", description="Platform (na1, euw1, kr, etc.)")
):
    """
    Look up a summoner by their Riot ID (game_name#tag_line)
    
    Example: /riot/summoner?game_name=coslett&tag_line=NA1
    """
    if riot_client is None:
        raise HTTPException(status_code=503, detail="Riot API not configured")
    
    try:
#Get account info (includes PUUID)
        account = await riot_client.get_summoner_by_name(
            game_name=game_name,
            tag_line=tag_line,
            region=region
        )
        
        puuid = account["puuid"]
        
#Get summoner details
        summoner = await riot_client.get_summoner_by_puuid(
            puuid=puuid,
            platform=platform
        )
        
        return {
            "game_name": account["gameName"],
            "tag_line": account["tagLine"],
            "puuid": puuid,
            "summoner_level": summoner.get("summonerLevel"),
            "profile_icon_id": summoner.get("profileIconId")
        }
        
    except Exception as e:
        logger.error(f"Error looking up summoner: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to lookup summoner: {str(e)}")


@router.get("/matches", response_model=MatchListResponse)
async def get_match_list(
    puuid: str = Query(..., description="Player PUUID"),
    count: int = Query(20, ge=1, le=100, description="Number of matches to return"),
    queue: Optional[int] = Query(None, description="Queue ID filter (450=ARAM, 420=Ranked, etc.)"),
    region: str = Query("americas", description="Region")
):
    """
    Get list of recent match IDs for a player
    
    Queue IDs:
    - 420: Ranked Solo/Duo
    - 440: Ranked Flex  
    - 450: ARAM
    - 400: Normal Draft
    - 900: URF
    """
    if riot_client is None:
        raise HTTPException(status_code=503, detail="Riot API not configured")
    
    try:
        match_ids = await riot_client.get_match_ids_by_puuid(
            puuid=puuid,
            region=region,
            count=count,
            queue=queue
        )
        
        return {
            "puuid": puuid,
            "match_count": len(match_ids),
            "match_ids": match_ids
        }
        
    except Exception as e:
        logger.error(f"Error fetching match list: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch matches: {str(e)}")


@router.get("/match/{match_id}", response_model=MatchDetailResponse)
async def get_match_detail(
    match_id: str,
    puuid: str = Query(..., description="Player PUUID to focus on"),
    region: str = Query("americas", description="Region")
):
    """
    Get detailed information about a specific match
    
    Example: /riot/match/NA1_1234567890?puuid=abc123...
    """
    if riot_client is None:
        raise HTTPException(status_code=503, detail="Riot API not configured")
    
    try:
#Fetch full match data
        match_data = await riot_client.get_match_details(
            match_id=match_id,
            region=region
        )
        
#Formating
        formatted = format_match_basic(match_data, puuid)
        
        return formatted
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error fetching match details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch match: {str(e)}")


@router.get("/raw-match/{match_id}")
async def get_raw_match(
    match_id: str,
    region: str = Query("americas", description="Region")
):
    """
    Get the complete raw match data from Riot API
    Useful for exploring what data is available
    """
    if riot_client is None:
        raise HTTPException(status_code=503, detail="Riot API not configured")
    
    try:
        match_data = await riot_client.get_match_details(
            match_id=match_id,
            region=region
        )
        return match_data
        
    except Exception as e:
        logger.error(f"Error fetching raw match: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch match: {str(e)}")




