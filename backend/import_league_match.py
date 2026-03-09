import sys
import json
import logging
from pathlib import Path

from riot_db_clean import import_match, get_match_stats
from config import PUUID_TO_PLAYER


#Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


#Load JSON game files from C: along with recommended file validation 
def load_match_file(filepath: str) -> dict:
    path = Path(filepath)
    
    if not path.is_absolute():
        RIOT_MATCHES_FOLDER = Path("/mnt/c/Users/garre/Documents/lol_match_imports")
        path = RIOT_MATCHES_FOLDER / filepath
        
    if not path.exists():
        raise FileNotFoundError(f"Match file not found: {filepath}")
    
    with open(path, 'r') as f:
        match_data = json.load(f)
    
#Validate structure
    if 'metadata' not in match_data or 'info' not in match_data:
        raise ValueError("Invalid match file format")
    
    return match_data

#Helpful claude recommendation to preview key fields from game files before approving load
#prob not super needed, can just do a match_Id check only?
def preview_match(match_data: dict):
    """Show match preview before importing"""
    match_id = match_data['metadata']['matchId']
    game_info = match_data['info']
    
    print("\n" + "=" * 70)
    print("MATCH PREVIEW")
    print("=" * 70)
    print(f"\nMatch ID: {match_id}")
    print(f"Duration: {game_info['gameDuration'] // 60} minutes")
    print(f"Mode: {game_info['gameMode']}")
    
    print(f"\nYour squad in this match:")
    your_boys = []
    others = []
    
    for p in game_info['participants']:
        team = 'Blue' if p['teamId'] == 100 else 'Red'
        kda = f"{p['kills']}/{p['deaths']}/{p['assists']}"
        
        if p['puuid'] in PUUID_TO_PLAYER:
            player_info = PUUID_TO_PLAYER[p['puuid']]
            your_boys.append((
                player_info['name'],
                p['championName'],
                team,
                kda,
                p['win']
            ))
        else:
            others.append((p['championName'], team, kda))
    
    for name, champ, team, kda, win in your_boys:
        result = "WIN" if win else "LOSS"
        print(f"  {name:8} | {champ:12} | {team:4} | {kda:7} | {result}")
    
    print(f"\nOther players: {len(others)}")
    print("=" * 70 + "\n")


def main():
    if len(sys.argv) != 2:
        print("Usage: python import_league_match.py <match_file.json>")
        sys.exit(1)
    
    match_file = sys.argv[1]
    
    try:
#Load match data
        logger.info(f"Loading match file: {match_file}")
        match_data = load_match_file(match_file)
        
#Preview
        preview_match(match_data)
        
#Confirm import
        response = input("Import this match? (yes/no): ")
        if response.lower() != 'yes':
            print("Import cancelled.")
            sys.exit(0)
        
#Import
        logger.info("Importing match...")
        result = import_match(match_data)
        
#Show results
        print("\n" + "=" * 70)
        print("IMPORT COMPLETE")
        print("=" * 70)
        print(f"\nSession ID: {result['session_id']}")
        print(f"Match ID: {result['riot_match_id']}")
        print(f"Duration: {result['duration_minutes']} minutes")
        print(f"\nImported {result['imported_count']} players:")
        
        for player in result['imported']:
            print(f"  {player['player_name']:8} | {player['champion']:12} | "
                  f"stats_id: {player['stats_id']}")
        
        if result['skipped_count'] > 0:
            print(f"\nSkipped {result['skipped_count']} other players")
        
#Show quick stats
        print("\n" + "=" * 70)
        print("MATCH STATS")
        print("=" * 70 + "\n")
        
        stats = get_match_stats(result['session_id'])
        for row in stats:
            kda = f"{row['kills']}/{row['deaths']}/{row['assists']}"
            result_str = "WIN" if row['win'] else "LOSS"
            print(f"{row['champion_name']:12} | KDA: {kda:7} | "
                  f"Gold: {row['gold_earned']:6,} | {result_str}")
        
        print("\n" + "=" * 70)
        print(f"\nData saved to session {result['session_id']}")
        print("Query it with:")
        print(f"  SELECT * FROM app.riot_match_stats WHERE session_id = {result['session_id']};")
        print("=" * 70 + "\n")
        
    except FileNotFoundError as e:
        logger.error(str(e))
        sys.exit(1)
    except ValueError as e:
        logger.error(f"Invalid match file: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Import failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
