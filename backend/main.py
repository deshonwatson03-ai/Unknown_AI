import os
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from nba_api.stats.endpoints import playergamelog
from nba_api.stats.static import players

app = FastAPI(title="UNKNOWN_AI API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "name": "UNKNOWN_AI",
        "status": "backend_online",
        "message": "UNKNOWN_AI backend is running."
    }

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "api_key_configured": bool(os.getenv("STATYX_API_KEY"))
    }

async def statyx_get(path: str, params: dict = None):
    api_key = os.getenv("STATYX_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="STATYX_API_KEY is not configured."
        )

    headers = {"x-api-key": api_key}

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                f"https://api.statyx.io/v1{path}",
                headers=headers,
                params=params or {}
            )

        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail="The Statyx API rejected the request. Check the API documentation, key, and plan."
        )
    except httpx.HTTPError as exc:
        print(f"Statyx connection error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=502,
            detail=f"Could not connect to Statyx: {type(exc).__name__}"
        )

@app.get("/api/nba/players")
async def nba_players(
    search: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    params = {"limit": limit, "offset": offset}
    if search:
        params["search"] = search

    return await statyx_get("/nba/players", params)

@app.get("/api/nba/schedule")
async def nba_schedule(
    season: Optional[int] = None,
    team: Optional[str] = None,
    date: Optional[str] = None
):
    params = {}
    if season is not None:
        params["season"] = season
    if team:
        params["team"] = team
    if date:
        params["date"] = date

    return await statyx_get("/nba/schedule", params)

@app.get("/api/nba/injuries")
async def nba_injuries(team: Optional[str] = None):
    params = {}
    if team:
        params["team"] = team

    return await statyx_get("/nba/injuries", params)

@app.get("/api/nba/standings")
async def nba_standings(season: Optional[int] = None):
    params = {}
    if season is not None:
        params["season"] = season

    return await statyx_get("/nba/standings", params)
    
    from nba_api.stats.endpoints import playergamelog
from nba_api.stats.static import players

@app.get("/api/nba/player-game-logs")
async def player_game_logs(player_name: str, season: str = "2026-27"):
    matches = players.find_players_by_full_name(player_name)

    if not matches:
        raise HTTPException(status_code=404, detail="Player not found.")

    player_id = matches[0]["id"]

    try:
        logs = playergamelog.PlayerGameLog(
    player_id=player_id,
    season=season,
    season_type_all_star="Regular Season",
    timeout=60,
    headers={
        "Host": "stats.nba.com",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nba.com/",
        "Origin": "https://www.nba.com"
    }
)

        data = logs.get_data_frames()[0]
        return {
            "player": player_name,
            "season": season,
            "games": data.to_dict(orient="records")
        }

    except Exception as exc:
        print(f"NBA game log error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=502,
            detail="Could not retrieve NBA game logs."
        )