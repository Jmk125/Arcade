"""Settings and statistics, saved next to the game as euchre_save.json."""
import copy
import json
from pathlib import Path

SAVE_FILE = Path(__file__).resolve().parent / "euchre_save.json"

DEFAULT_SETTINGS = {
    "mat": 0, "back": 0,
    "names": ["You", "Walt", "Mabel", "Gus"],                 # South (you), West, North (partner), East
    "styles": ["", "gambler", "analyst", "rock"],              # seat 0 is the human
    "points": 10, "stick": True, "alone": True, "speed": 1, "assist": False,
    "sound": True, "fullscreen": True,
}
DEFAULT_STATS = {
    "games": 0, "wins": 0, "hands": 0, "hands_won": 0,
    "euchres_scored": 0, "euchred": 0, "sweeps": 0, "loners": 0, "loners_made": 0, "reneges": 0,
}


def load():
    settings, stats = copy.deepcopy(DEFAULT_SETTINGS), copy.deepcopy(DEFAULT_STATS)
    try:
        data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
        for k, v in data.get("settings", {}).items():
            if k in settings and type(v) is type(settings[k]):
                settings[k] = v
        for k, v in data.get("stats", {}).items():
            if k in stats and isinstance(v, int):
                stats[k] = v
    except Exception:
        pass
    settings["names"] = (list(settings["names"]) + DEFAULT_SETTINGS["names"])[:4]
    settings["styles"] = (list(settings["styles"]) + DEFAULT_SETTINGS["styles"])[:4]
    return settings, stats


def save(settings, stats):
    try:
        SAVE_FILE.write_text(json.dumps({"settings": settings, "stats": stats}, indent=1), encoding="utf-8")
    except OSError:
        pass
