#Configuration for Riot API integration and PUUID to player_id mappings of friends

PUUID_TO_PLAYER = {
    "79qrC41zghEX5BpsyDACc-eklv7YeI1UHImbxiv36z_jh5zqme45Dj9M11c2GQHH-l84cbyeL-Nmug": {
        "boy_id": 1,
        "name": "garrett"
    },
    
    "qHhxcMFQsNZ0RcAtUJQQ6rUqhPU8uHnGvxazaHUcm60CL7V4ZL6aulg54UdsLrYTy8YJnQrmuwN3Mw": {
        "boy_id": 2,
        "name": "john"
    },
    
    "OYRzSPtB4VBXrylHP_qVcfTdQ7rUzyxYdstiNj3NKfmc_bsptW_WyOb88NR2TfgjWpCTH7KGArrCPQ": {
        "boy_id": 3,
        "name": "moon"
    },
    
    "tiHq24r_NUk1BXXoa3ON5ZUNVf7zspUN8BJmoF4YS5z44OZtaF9Tl0-Q82x6Kek81bEicX2dVDjNaA": {
        "boy_id": 4,
        "name": "vincent"
    },
    
    "OqRYqTY-mDc6A9Y_G55kbhp_e-iZu-jxwt8xb2tGnP3_C0exzQ1_qnhohOtf1hy8TQ4y9S5Kzp8D-Q": {
        "boy_id": 5,
        "name": "shan"
    }
}

# Reverse mapping for convenience (boy_id -> PUUID)
#this would be used when searching sessions based on boy_id
PLAYER_TO_PUUID = {
    v["boy_id"]: puuid 
    for puuid, v in PUUID_TO_PLAYER.items()
}

#Database connection
import os
DB_DSN = os.getenv(
    "DB_DSN",
    "dbname=gametracker user=app_owner password=password host=localhost"
)

#Riot API configuration
RIOT_API_KEY = os.getenv("RIOT_API_KEY")
RIOT_REGION = "americas"
RIOT_PLATFORM = "na1"     




