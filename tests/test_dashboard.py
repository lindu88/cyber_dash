import copy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from urllib.parse import parse_qs

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
from kismet_interface import KismetFeed, parse_aircraft, parse_networks, parse_position
from mocks import MockKismet
from main import Dashboard
from display import Display
from plane_radar import Radar
from settings import ROOT, load_settings
from tools import PILGifPlayer


class ParserTests(unittest.TestCase):
    def setUp(self) -> None:
        self.now = 1800000000.0
        self.mock = MockKismet()
        self.mock.started_at = self.now
        self.records = self.mock.records(self.now)

    def test_realistic_mock_and_stable_identities(self) -> None:
        networks = parse_networks(self.records, self.now, 60)
        planes = parse_aircraft(self.records, self.now, 60)
        self.assertEqual(len(networks), 6)
        self.assertEqual(len(planes), 3)
        self.assertEqual(networks[3].ssid, "<Hidden SSID>")
        later = self.mock.records(self.now + 10)
        next_networks = parse_networks(later, self.now + 10, 60)
        next_planes = parse_aircraft(later, self.now + 10, 60)
        self.assertEqual(networks[0].mac, next_networks[0].mac)
        self.assertGreater(next_networks[0].packets, networks[0].packets)
        self.assertNotEqual(planes[0].position.latitude, next_planes[0].position.latitude)
        self.assertEqual(planes[0].icao, next_planes[0].icao)
        self.assertTrue(all(network.signal_dbm < 0 for network in networks))

    def test_longitude_first_and_invalid_fix(self) -> None:
        position = parse_position({"kismet.common.location.geopoint": [-106.65, 35.08],
                                   "kismet.common.location.fix": 3})
        self.assertAlmostEqual(position.latitude, 35.08)
        self.assertAlmostEqual(position.longitude, -106.65)
        self.assertFalse(parse_position({"kismet.common.location.geopoint": [0, 0]}).valid)
        self.assertFalse(parse_position({"kismet.common.location.geopoint": [999, 35],
                                         "kismet.common.location.fix": 3}).valid)

    def test_legacy_signal_and_ssid_dictionary(self) -> None:
        record = copy.deepcopy(self.records[0])
        record["kismet.device.base.signal"] = {"kismet.common.signal.last_signal_dbm": -57}
        record["dot11.device"]["dot11.device.advertised_ssid_map"] = {
            "checksum": {"dot11.advertisedssid.ssid": "legacy"}}
        network = parse_networks([record], self.now, 60)[0]
        self.assertEqual(network.signal_dbm, -57)
        self.assertEqual(network.ssid, "legacy")

    def test_rssi_and_zero_are_not_dbm(self) -> None:
        for signal in ({"kismet.common.signal.type": "rssi", "kismet.common.signal.last_signal": 45},
                       {"kismet.common.signal.type": "dbm", "kismet.common.signal.last_signal": 0}):
            record = copy.deepcopy(self.records[0])
            record["kismet.device.base.signal"] = signal
            self.assertFalse(parse_networks([record], self.now, 60)[0].signal_valid)

    def test_missing_aircraft_telemetry_stays_unknown(self) -> None:
        plane = copy.deepcopy(self.records[-1])
        location = plane["kismet.device.base.location"]["kismet.common.location.last"]
        for key in ("alt", "heading", "speed"):
            del location["kismet.common.location." + key]
        result = parse_aircraft([plane], self.now, 60)[0]
        self.assertIsNone(result.altitude_m)
        self.assertIsNone(result.heading_deg)

    def test_stale_aircraft_location_and_stale_networks(self) -> None:
        self.assertEqual(parse_networks(self.records, self.now + 61, 60), [])
        plane = copy.deepcopy(self.records[-1])
        plane["kismet.device.base.location"]["kismet.common.location.last"][
            "kismet.common.location.time_sec"] = self.now - 61
        self.assertEqual(parse_aircraft([plane], self.now, 60), [])


class FakeKismet(BaseHTTPRequestHandler):
    paths: list[str] = []
    bad_reply = False
    wifi_down = False

    def do_POST(self) -> None:
        FakeKismet.paths.append(self.path)
        if FakeKismet.wifi_down and "phydot11_accesspoints" in self.path:
            self.send_error(503)
            return
        body = self.rfile.read(int(self.headers["Content-Length"]))
        command = json.loads(parse_qs(body.decode())["json"][0])
        if "kismet.device.base.signal" not in command["fields"]:
            self.send_error(400)
            return
        if self.headers.get("Authorization") != "Basic dGVzdDphZG1pbg==":
            self.send_error(401)
            return
        if "phydot11_accesspoints" not in self.path and "phy/ADSB" not in self.path:
            self.send_error(404)
            return
        data = MockKismet().records(time.time())
        if FakeKismet.bad_reply:
            data = {"unexpected": "container"}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, format: str, *args: object) -> None:
        pass


class HTTPTests(unittest.TestCase):
    def setUp(self) -> None:
        FakeKismet.paths = []
        FakeKismet.bad_reply = False
        FakeKismet.wifi_down = False
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeKismet)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.settings = load_settings()
        self.settings.mode = "live"
        self.settings.host = "http://127.0.0.1:" + str(self.server.server_port)
        self.feed = KismetFeed(self.settings)

    def tearDown(self) -> None:
        self.feed.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_live_http_auth_form_fields_and_views(self) -> None:
        snapshot = self.feed.poll()
        self.assertEqual(snapshot.status, "LIVE")
        self.assertEqual(snapshot.error, "")
        self.assertEqual(len(snapshot.networks), 6)
        self.assertEqual(len(snapshot.aircraft), 3)
        self.assertIn("/devices/views/phydot11_accesspoints/last-time/-60/devices.json", FakeKismet.paths)
        self.assertIn("/devices/views/phy/ADSB/last-time/-60/devices.json", FakeKismet.paths)

    def test_malformed_reply_reports_error_without_mock_fallback(self) -> None:
        FakeKismet.bad_reply = True
        snapshot = self.feed.poll()
        self.assertEqual(snapshot.status, "LIVE / ERROR")
        self.assertEqual(snapshot.networks, [])
        self.assertEqual(snapshot.aircraft, [])
        self.assertIn("ValueError", snapshot.error)

    def test_wifi_failure_does_not_hide_aircraft(self) -> None:
        FakeKismet.wifi_down = True
        snapshot = self.feed.poll()
        self.assertEqual(snapshot.networks, [])
        self.assertEqual(len(snapshot.aircraft), 3)
        self.assertIn("WIFI HTTP 503", snapshot.error)

    def test_login_failure_is_visible(self) -> None:
        self.feed.client.session.auth = ("incorrect", "incorrect")
        snapshot = self.feed.poll()
        self.assertIn("HTTP 401", snapshot.error)
        self.assertEqual(snapshot.networks, [])

    def test_disabled_features_do_not_request_http(self) -> None:
        self.settings.wifi = False
        self.settings.aircraft = False
        self.feed.poll()
        self.assertEqual(FakeKismet.paths, [])


class DisplayTests(unittest.TestCase):
    def setUp(self) -> None:
        pygame.init()
        self.surface = pygame.display.set_mode((480, 800))
        self.settings = load_settings()

    def tearDown(self) -> None:
        pygame.quit()

    def test_fullscreen_keeps_portrait_aspect_and_hides_cursor(self) -> None:
        display = Display(fullscreen=True)
        self.assertEqual(display.canvas.get_size(), (480, 800))
        self.assertAlmostEqual(display.size[0] / display.size[1], 480 / 800, places=2)
        self.assertFalse(pygame.mouse.get_visible())
        display.canvas.fill((90, 80, 70))
        display.present()
        x, y = display.offset
        self.assertEqual(tuple(display.window.get_at((x + 10, y + 10)))[:3], (90, 80, 70))
        if x > 0:
            self.assertEqual(tuple(display.window.get_at((0, 0)))[:3], (5, 9, 19))

    def test_offline_map_and_geographic_projection(self) -> None:
        radar = Radar(self.settings)
        self.assertGreater(len(radar.features), 100)
        center = radar.project(self.settings.latitude, self.settings.longitude)
        north = radar.project(self.settings.latitude + 0.01, self.settings.longitude)
        east = radar.project(self.settings.latitude, self.settings.longitude + 0.01)
        self.assertLess(north[1], center[1])
        self.assertGreater(east[0], center[0])
        self.assertFalse(radar.inside((999, 999)))
        radar.zoom(0.8)
        self.assertAlmostEqual(radar.radius_km, 11.2)

    def test_rendered_map_mask_and_dashboard(self) -> None:
        feed = KismetFeed(self.settings)
        try:
            snapshot = feed.poll()
            dashboard = Dashboard(self.surface, self.settings)
            for i in range(20):
                dashboard.draw(snapshot, 33.0)
                pygame.display.flip()
            # Circular map must not paint its square corners; interior has actual roads.
            self.assertEqual(tuple(self.surface.get_at((18, 118)))[:3], (5, 9, 19))
            self.assertNotEqual(tuple(self.surface.get_at((240, 350)))[:3], (5, 9, 19))
            self.assertEqual(len(snapshot.networks), 6)
        finally:
            feed.close()

    def test_corrupt_geometry_reports_missing_map(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "map.json"
            path.write_text(json.dumps({"version": 1, "bounds": [-107, 35, -106, 36],
                                       "features": [{"kind": "road", "points": [["bad", 35], [0, 0]]}]}))
            self.settings.map_file = path
            radar = Radar(self.settings)
            self.assertEqual(radar.map_status, "MAP NOT INSTALLED")
            self.assertEqual(radar.features, [])

    def test_zero_gif_delay_cannot_hang(self) -> None:
        player = PILGifPlayer(ROOT / "assets/cpunk.gif")
        self.assertTrue(all(delay >= 20 for delay in player.delays))
        player.update(1000)
        self.assertIsInstance(player.get_surface(), pygame.Surface)

    def test_missing_map_and_optional_art_are_graceful(self) -> None:
        self.settings.map_file = Path("/tmp/nonexistent-oni-map.json")
        self.settings.mascot = None
        dashboard = Dashboard(self.surface, self.settings)
        self.assertEqual(dashboard.radar.map_status, "MAP NOT INSTALLED")
        feed = KismetFeed(self.settings)
        try:
            dashboard.draw(feed.poll(), 33)
        finally:
            feed.close()


class SettingsTests(unittest.TestCase):
    def test_local_login_and_feature_override(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.toml"
            path.write_text((ROOT / "settings.toml").read_text())
            path.with_name("settings.local.toml").write_text('[kismet]\nusername="local"\n[features]\naircraft=false\n')
            settings = load_settings(path)
            self.assertEqual(settings.username, "local")
            self.assertFalse(settings.aircraft)
            self.assertTrue(settings.wifi)

    def test_invalid_mode_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.toml"
            path.write_text((ROOT / "settings.toml").read_text().replace('mode = "mock"', 'mode = "invalid"'))
            with self.assertRaises(ValueError):
                load_settings(path)


if __name__ == "__main__":
    unittest.main()
