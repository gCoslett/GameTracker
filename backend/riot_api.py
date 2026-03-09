#Handles communication with Riot League API
import os
import httpx
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

logger = logging.getLogger("riot-api")

#Riot API base URLs
RIOT_API_REGIONS = {
    "na1": "https://na1.api.riotgames.com",
    "americas": "https://americas.api.riotgames.com"
}

class RiotAPIClient:
    """Client for interacting with Riot Games API"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("RIOT_API_KEY")
        if not self.api_key:
            raise ValueError("RIOT_API_KEY must be set in environment or passed to constructor")
        
        self.headers = {
            "X-Riot-Token": self.api_key
        }
        self.timeout = 10.0
        
    async def _get(self, url: str) -> Dict[str, Any]:
#Make GET request to Riot API
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    url, 
                    headers=self.headers,
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error {e.response.status_code}: {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"Request failed: {str(e)}")
                raise
    
#Summoner name endpoint
    
    async def get_summoner_by_name(
        self, 
        game_name: str, 
        tag_line: str, 
        region: str = "americas"
    ) -> Dict[str, Any]:
        """
        Get summoner account info by Riot ID (game_name#tag_line)
        
        Args:
            game_name: The summoner's game name
            tag_line: The summoner's tag line (after #)
            region: Regional routing (americas, asia, europe, sea)
        
        Returns:
            Account data including puuid
        """
        base_url = RIOT_API_REGIONS.get(region)
        if not base_url:
            raise ValueError(f"Invalid region: {region}")
        
        url = f"{base_url}/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
        return await self._get(url)
    
    async def get_summoner_by_puuid(
        self, 
        puuid: str,
        platform: str = "na1"
    ) -> Dict[str, Any]:
        """
        Get summoner data by PUUID
        
        Args:
            puuid: Player's unique identifier
            platform: Platform routing (na1, euw1, kr, etc.)
        
        Returns:
            Summoner data including level, profile icon, etc.
        """
        base_url = RIOT_API_REGIONS.get(platform)
        if not base_url:
            raise ValueError(f"Invalid platform: {platform}")
        
        url = f"{base_url}/lol/summoner/v4/summoners/by-puuid/{puuid}"
        return await self._get(url)
    
#Match endpoint
    
    async def get_match_ids_by_puuid(
        self,
        puuid: str,
        region: str = "americas",
        start: int = 0,
        count: int = 20,
        queue: Optional[int] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None
    ) -> List[str]:
        """
        Get list of match IDs for a player
        
        Args:
            puuid: Player's unique identifier
            region: Regional routing
            start: Starting index (for pagination)
            count: Number of matches to return (max 100)
            queue: Filter by queue ID (450=ARAM, 420=Ranked Solo, etc.)
            start_time: Epoch timestamp in seconds
            end_time: Epoch timestamp in seconds
        
        Returns:
            List of match IDs
        """
        base_url = RIOT_API_REGIONS.get(region)
        if not base_url:
            raise ValueError(f"Invalid region: {region}")
        
        url = f"{base_url}/lol/match/v5/matches/by-puuid/{puuid}/ids"
        
#Build query parameters
        params = [f"start={start}", f"count={count}"]
        if queue:
            params.append(f"queue={queue}")
        if start_time:
            params.append(f"startTime={start_time}")
        if end_time:
            params.append(f"endTime={end_time}")
        
        if params:
            url += "?" + "&".join(params)
        
        return await self._get(url)
    
    async def get_match_details(
        self,
        match_id: str,
        region: str = "americas"
    ) -> Dict[str, Any]:
        """
        Get detailed match data
        
        Args:
            match_id: The match ID (format: NA1_1234567890)
            region: Regional routing
        
        Returns:
            Complete match data including all participants, timelines, etc.
        """
        base_url = RIOT_API_REGIONS.get(region)
        if not base_url:
            raise ValueError(f"Invalid region: {region}")
        
        url = f"{base_url}/lol/match/v5/matches/{match_id}"
        return await self._get(url)
    
    async def get_match_timeline(
        self,
        match_id: str,
        region: str = "americas"
    ) -> Dict[str, Any]:
        """
        Get match timeline data (events, positions every minute)
        
        Args:
            match_id: The match ID
            region: Regional routing
        
        Returns:
            Timeline data with frames and events
        """
        base_url = RIOT_API_REGIONS.get(region)
        if not base_url:
            raise ValueError(f"Invalid region: {region}")
        
        url = f"{base_url}/lol/match/v5/matches/{match_id}/timeline"
        return await self._get(url)


#Queue Id Ref
QUEUE_IDS = {
    420: "Ranked Solo/Duo",
    440: "Ranked Flex",
    450: "ARAM",
    400: "Normal Draft",
    430: "Normal Blind",
    900: "URF",
    1020: "One for All",
    1300: "Nexus Blitz",
    1400: "Ultimate Spellbook",
    1900: "URF (Pick URF)",
}


def get_queue_name(queue_id: int) -> str:
    """Get human-readable queue name"""
    return QUEUE_IDS.get(queue_id, f"Unknown Queue ({queue_id})")


#Helper functions

def format_match_basic(match_data: Dict[str, Any], target_puuid: str) -> Dict[str, Any]:
    """
    Extract basic info from a match for display
    
    Args:
        match_data: Full match data from get_match_details
        target_puuid: PUUID of the player we're interested in
    
    Returns:
        Simplified match summary
    """
    info = match_data["info"]
    metadata = match_data["metadata"]
    
#Find the target players data
    participant = None
    for p in info["participants"]:
        if p["puuid"] == target_puuid:
            participant = p
            break
    
    if not participant:
        raise ValueError(f"PUUID {target_puuid} not found in match")
    
#Calculate game duration in minutes
    duration_minutes = info["gameDuration"] / 60
    
#Determine win/loss
    result = "win" if participant["win"] else "loss"
    
    return {
        "match_id": metadata["matchId"],
        "game_mode": info["gameMode"],
        "queue_name": get_queue_name(info["queueId"]),
        "queue_id": info["queueId"],
        "game_duration_minutes": round(duration_minutes, 1),
        "game_creation": datetime.fromtimestamp(info["gameCreation"] / 1000).isoformat(),
        "result": result,
        "champion": participant["championName"],
        "kills": participant["kills"],
        "deaths": participant["deaths"],
        "assists": participant["assists"],
        "kda": f"{participant['kills']}/{participant['deaths']}/{participant['assists']}",
        "team": "blue" if participant["teamId"] == 100 else "red",
        "position": participant.get("teamPosition", "N/A"),
    }
  

   





















