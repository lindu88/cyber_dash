"""TOML configuration, with a gitignored local override for login details."""
from dataclasses import dataclass
from pathlib import Path
import math
import sys
import tomllib

ROOT = Path(__file__).resolve().parent
# In a frozen bundle, __file__ points into _internal; configuration stays editable.
CONFIG_ROOT = Path(sys.executable).parent if getattr(sys, "frozen", False) else ROOT
DEFAULT_CONFIG = CONFIG_ROOT / "settings.toml"
if not DEFAULT_CONFIG.exists():
    DEFAULT_CONFIG = ROOT / "settings.toml"


@dataclass
class Settings:
    mode: str
    host: str
    username: str
    password: str
    poll_seconds: float
    timeout_seconds: float
    stale_seconds: float
    wifi: bool
    aircraft: bool
    scan_sweep: bool
    alert_ssids: list[str]
    map_file: Path
    latitude: float
    longitude: float
    radius_km: float
    title: str
    mascot: Path | None
    accent: str
    secondary: str


def asset_path(value: str, directory: Path) -> Path | None:
    if value == "":
        return None
    path = directory / value
    return path if path.exists() else ROOT / value


def load_settings(path: Path = DEFAULT_CONFIG) -> Settings:
    with path.open("rb") as stream:
        data = tomllib.load(stream)
    local_path = path.with_name("settings.local.toml")
    if path == DEFAULT_CONFIG:
        local_path = CONFIG_ROOT / "settings.local.toml"
    if local_path.exists():
        with local_path.open("rb") as stream:
            overrides = tomllib.load(stream)
        for section, values in overrides.items():
            if section not in data or not isinstance(values, dict):
                raise ValueError("Unknown settings section: " + section)
            data[section].update(values)
    k = data["kismet"]
    f = data["features"]
    m = data["map"]
    a = data["appearance"]
    if k["mode"] not in ("mock", "live"):
        raise ValueError("kismet.mode must be mock or live")
    if not k["host"].startswith(("http://", "https://")):
        raise ValueError("kismet.host must be an HTTP(S) URL")
    for name in ("poll_seconds", "timeout_seconds", "stale_seconds"):
        if not math.isfinite(k[name]) or k[name] <= 0:
            raise ValueError("kismet." + name + " must be positive")
    if not math.isfinite(m["radius_km"]) or not 1 <= m["radius_km"] <= 100:
        raise ValueError("map.radius_km must be between 1 and 100")
    if not -85 <= m["latitude"] <= 85 or not -180 <= m["longitude"] <= 180:
        raise ValueError("Invalid map center")
    return Settings(k["mode"], k["host"].rstrip("/"), k["username"], k["password"],
                    k["poll_seconds"], k["timeout_seconds"], k["stale_seconds"],
                    f["wifi"], f["aircraft"], f["scan_sweep"], f["alert_ssids"],
                    asset_path(m["file"], path.parent), m["latitude"], m["longitude"], m["radius_km"],
                    a["title"], asset_path(a["mascot"], path.parent),
                    a["accent"], a["secondary"])
