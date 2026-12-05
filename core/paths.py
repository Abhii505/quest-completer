import sys
from pathlib import Path


def base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def data_dir():
    path = base_dir() / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def assets_dir():
    return base_dir() / "assets"


def games_dir():
    path = base_dir() / "games"
    path.mkdir(parents=True, exist_ok=True)
    return path


def sleeper_path():
    return data_dir() / "sleeper.exe"


def cache_path():
    return data_dir() / "games_cache.json"
