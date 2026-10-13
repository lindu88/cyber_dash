"""Small typed containers shared by mock, live Kismet and the display."""
from dataclasses import dataclass, field


@dataclass
class Position:
    latitude: float = 0.0
    longitude: float = 0.0
    valid: bool = False


@dataclass
class WiFiNetwork:
    mac: str
    ssid: str
    channel: str
    security: str
    signal_dbm: int
    signal_valid: bool
    packets: int


@dataclass
class Aircraft:
    icao: str
    callsign: str
    position: Position
    altitude_m: float | None
    heading_deg: float | None


@dataclass
class Snapshot:
    networks: list[WiFiNetwork] = field(default_factory=list)
    aircraft: list[Aircraft] = field(default_factory=list)
    status: str = "STARTING"
    error: str = ""
    updated_at: float = 0.0
