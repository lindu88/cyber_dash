"""Read-only Kismet device views; mock records use the same JSON/parser path."""
import json
import math
import threading
import time
import requests
from models import Aircraft, Position, Snapshot, WiFiNetwork
from settings import Settings
from mocks import MockKismet

FIELDS = ["kismet.device.base.macaddr", "kismet.device.base.channel",
          "kismet.device.base.crypt", "kismet.device.base.signal",
          "kismet.device.base.packets.total", "kismet.device.base.last_time",
          "kismet.device.base.location", "dot11.device", "adsb.device"]


def number(value: object, default: float = 0.0) -> float:
    try:
        result = float(value)
        if math.isfinite(result):
            return result
    except (TypeError, ValueError, OverflowError):
        pass
    return default


def dictionary(value: object) -> dict:
    if isinstance(value, dict):
        return value
    return {}


def last_location(record: dict) -> dict:
    location = dictionary(record.get("kismet.device.base.location"))
    # Current Kismet uses .last; older captures may use .last_loc.
    return dictionary(location.get("kismet.common.location.last",
                                   location.get("kismet.common.location.last_loc")))


def parse_position(location: dict) -> Position:
    point = location.get("kismet.common.location.geopoint", [])
    fix = number(location.get("kismet.common.location.fix"))
    if not isinstance(point, list) or len(point) < 2 or fix < 2:
        return Position()
    lon = number(point[0], math.nan)
    lat = number(point[1], math.nan)
    if not math.isfinite(lon) or not math.isfinite(lat):
        return Position()
    if not -180 <= lon <= 180 or not -90 <= lat <= 90:
        return Position()
    return Position(lat, lon, True)


def signal_strength(record: dict) -> tuple[int, bool]:
    signal = dictionary(record.get("kismet.device.base.signal"))
    # 2025+ uses last_signal + explicit type. Never label RSSI units as dBm.
    if signal.get("kismet.common.signal.type") == "dbm":
        value = number(signal.get("kismet.common.signal.last_signal"))
    else:
        value = number(signal.get("kismet.common.signal.last_signal_dbm"))
    if value < 0:
        return int(value), True
    return -100, False


def optional_number(record: dict, key: str) -> float | None:
    if key not in record:
        return None
    value = number(record[key], math.nan)
    if not math.isfinite(value):
        return None
    return value


def network_order(network: WiFiNetwork) -> int:
    if not network.signal_valid:
        return -999
    return network.signal_dbm


def parse_networks(records: list[dict], now: float, stale_seconds: float) -> list[WiFiNetwork]:
    result: list[WiFiNetwork] = []
    for record in records:
        seen = number(record.get("kismet.device.base.last_time"))
        if seen <= 0 or now - seen > stale_seconds:
            continue
        dot11 = dictionary(record.get("dot11.device"))
        ssids = dot11.get("dot11.device.advertised_ssid_map", [])
        if isinstance(ssids, dict):
            ssids = list(ssids.values())
        if not isinstance(ssids, list):
            continue
        signal, valid = signal_strength(record)
        for entry in ssids:
            if not isinstance(entry, dict):
                continue
            ssid = str(entry.get("dot11.advertisedssid.ssid", ""))
            if ssid == "":
                ssid = "<Hidden SSID>"
            result.append(WiFiNetwork(str(record.get("kismet.device.base.macaddr", "?")),
                                      ssid, str(record.get("kismet.device.base.channel", "?")),
                                      str(record.get("kismet.device.base.crypt", "Unknown")),
                                      signal, valid,
                                      int(number(record.get("kismet.device.base.packets.total")))))
    result.sort(key=network_order, reverse=True)
    return result


def parse_aircraft(records: list[dict], now: float, stale_seconds: float) -> list[Aircraft]:
    result: list[Aircraft] = []
    for record in records:
        adsb = dictionary(record.get("adsb.device"))
        seen = number(record.get("kismet.device.base.last_time"))
        location = last_location(record)
        fix_time = number(location.get("kismet.common.location.time_sec"))
        position = parse_position(location)
        if not adsb or not position.valid or seen <= 0 or fix_time <= 0:
            continue
        if now - seen > stale_seconds or now - fix_time > stale_seconds:
            continue
        icao = str(adsb.get("adsb.device.icao", ""))
        callsign = str(adsb.get("adsb.device.callsign", "")).strip()
        if callsign == "":
            callsign = icao or "UNKNOWN"
        result.append(Aircraft(icao, callsign, position,
                               optional_number(location, "kismet.common.location.alt"),
                               optional_number(location, "kismet.common.location.heading")))
    return result


class KismetClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.session = requests.Session()
        if settings.username:
            self.session.auth = (settings.username, settings.password)

    def fetch(self, view: str) -> list[dict]:
        # Form-encoded JSON is Kismet's documented command format (not json=).
        response = self.session.post(self.settings.host + "/devices/views/" + view +
                                     "/last-time/-" + str(max(1, int(self.settings.stale_seconds))) + "/devices.json",
                                     data={"json": json.dumps({"fields": FIELDS})},
                                     timeout=self.settings.timeout_seconds)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise ValueError("Kismet device view did not return device records")
        return data

    def close(self) -> None:
        self.session.close()


class KismetFeed:
    """One polling thread keeps HTTP requests out of the render loop."""
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.mock = MockKismet()
        self.client = KismetClient(settings)
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.snapshot = Snapshot(status=settings.mode.upper() + " / STARTING")
        self.thread = threading.Thread(target=self.run, daemon=True)

    def start(self) -> None:
        self.thread.start()

    def read(self) -> Snapshot:
        with self.lock:
            return self.snapshot

    def poll(self) -> Snapshot:
        now = time.time()
        snapshot = Snapshot(status=self.settings.mode.upper(), updated_at=now)
        if self.settings.wifi:
            records = self.records("phydot11_accesspoints", now, snapshot)
            snapshot.networks = parse_networks(records, now, self.settings.stale_seconds)
        if self.settings.aircraft:
            records = self.records("phy/ADSB", now, snapshot)
            snapshot.aircraft = parse_aircraft(records, now, self.settings.stale_seconds)
        return snapshot

    def records(self, view: str, now: float, snapshot: Snapshot) -> list[dict]:
        try:
            if self.settings.mode == "mock":
                return self.mock.records(now)
            return self.client.fetch(view)
        except (requests.RequestException, ValueError) as error:
            snapshot.status = "LIVE / ERROR"
            # Keep the other view working, and never expose exception URLs/credentials.
            category = type(error).__name__
            if isinstance(error, requests.HTTPError) and error.response is not None:
                category = "HTTP " + str(error.response.status_code)
            component = "WIFI" if view == "phydot11_accesspoints" else "ADSB"
            snapshot.error += component + " " + category + "; "
            return []

    def run(self) -> None:
        while not self.stop_event.is_set():
            snapshot = self.poll()
            with self.lock:
                self.snapshot = snapshot
            self.stop_event.wait(self.settings.poll_seconds)
        self.client.close()

    def close(self) -> None:
        self.stop_event.set()
        if self.thread.is_alive():
            self.thread.join(timeout=2 * self.settings.timeout_seconds + 1)
        else:
            self.client.close()
