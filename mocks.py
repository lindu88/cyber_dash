"""Kismet-shaped fixture records with stable identities and moving aircraft."""
import math
import time


class MockKismet:
    """Stable AP identities and simulated aircraft; no RF transmission or login."""
    def __init__(self) -> None:
        self.started_at = time.time()

    def records(self, now: float) -> list[dict]:
        elapsed = max(0.0, now - self.started_at)
        result: list[dict] = []
        networks = [("Route66_Coffee", "6", "WPA2"), ("ABQ_Guest", "1", "Open"),
                    ("Sandia_Lab", "36", "WPA3"), ("", "11", "WPA2"),
                    ("NobHill_5G", "149", "WPA2"), ("Bosque_Mesh", "44", "WPA3")]
        for i, (ssid, channel, security) in enumerate(networks):
            lat = 35.080 + i * 0.008
            lon = -106.675 + i * 0.013
            signal = int(-43 - i * 7 + 3 * math.sin(elapsed / 5 + i))
            record = self.base_record("02:AB:51:00:00:" + format(i + 1, "02X"), "IEEE802.11", now)
            record["kismet.device.base.channel"] = channel
            record["kismet.device.base.crypt"] = security
            record["kismet.device.base.signal"] = {"kismet.common.signal.type": "dbm",
                                                    "kismet.common.signal.last_signal": signal}
            record["kismet.device.base.packets.total"] = 1500 + i * 227 + int(elapsed * (12 + i))
            record["dot11.device"] = {"dot11.device.advertised_ssid_map": [
                {"dot11.advertisedssid.ssid": ssid}]}
            record["kismet.device.base.location"] = self.location(lat, lon, now, 1619.0, 0.0, 0.0)
            result.append(record)
        routes = [(25.0, 245.0), (180.0, 210.0), (310.0, 175.0)]
        for i, (heading, speed) in enumerate(routes):
            # Replay a six-minute route, with consistent heading/speed between resets.
            travel_km = ((elapsed + i * 43) % 360 - 180) * speed / 3600
            angle = math.radians(heading)
            lat = 35.0844 + math.cos(angle) * travel_km / 111.32
            lon = -106.6504 + math.sin(angle) * travel_km / (111.32 * math.cos(math.radians(lat)))
            record = self.base_record("00:00:00:AD:B0:" + format(i, "02X"), "ADSB", now)
            record["adsb.device"] = {"adsb.device.icao": "AD00" + format(i, "02X"),
                                      "adsb.device.callsign": "DEMO" + format(i + 1, "02")}
            record["kismet.device.base.location"] = self.location(lat, lon, now, 2200 + i * 500,
                                                                  heading, speed)
            result.append(record)
        return result

    def base_record(self, mac: str, phy: str, now: float) -> dict:
        return {"kismet.device.base.macaddr": mac,
                "kismet.device.base.phyname": phy, "kismet.device.base.last_time": int(now)}

    def location(self, lat: float, lon: float, now: float, altitude: float,
                 heading: float, speed: float) -> dict:
        return {"kismet.common.location.last": {
            "kismet.common.location.geopoint": [lon, lat],
            "kismet.common.location.fix": 3, "kismet.common.location.time_sec": int(now),
            "kismet.common.location.alt": altitude, "kismet.common.location.heading": heading,
            "kismet.common.location.speed": speed}}


