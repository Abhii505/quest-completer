import json
import time
import urllib.request

API_URL = "https://discord.com/api/v9/applications/detectable"
CACHE_MAX_AGE = 60 * 60 * 24 * 3


class GameFetchError(Exception):
    pass


def fetch_detectable(timeout=45):
    request = urllib.request.Request(API_URL, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except Exception as exc:
        raise GameFetchError(str(exc)) from exc


def normalize(apps):
    games = []
    for app in apps:
        windows = [
            entry
            for entry in app.get("executables") or []
            if entry.get("os") == "win32" and entry.get("name")
        ]
        windows.sort(key=lambda entry: bool(entry.get("is_launcher")))
        seen = []
        for entry in windows:
            name = entry["name"]
            if name.lower() not in [existing.lower() for existing in seen]:
                seen.append(name)
        if not seen:
            continue
        games.append(
            {
                "id": str(app.get("id")),
                "name": app.get("name") or str(app.get("id")),
                "executables": seen,
                "aliases": app.get("aliases") or [],
            }
        )
    games.sort(key=lambda game: game["name"].lower())
    return games


def load_cache(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        games = payload.get("games")
        if isinstance(games, list):
            return games, float(payload.get("fetched_at", 0))
    except (OSError, ValueError):
        pass
    return None, 0.0


def save_cache(path, games):
    payload = {"fetched_at": time.time(), "games": games}
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
    except OSError:
        pass


def get_games(path, force=False):
    cached, fetched_at = load_cache(path)
    fresh = cached is not None and (time.time() - fetched_at) < CACHE_MAX_AGE
    if cached is not None and fresh and not force:
        return cached
    try:
        games = normalize(fetch_detectable())
    except GameFetchError:
        if cached is not None:
            return cached
        raise
    save_cache(path, games)
    return games
