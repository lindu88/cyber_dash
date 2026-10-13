"""Cached offline city map, circular mask, and geographic ADS-B overlays."""
import gzip
import json
import math
import pygame
from models import Aircraft
from settings import Settings
from tools import draw_text

ROAD_STYLES = {
    "motorway": ((112, 57, 99), 3), "trunk": ((112, 57, 99), 3),
    "primary": ((57, 111, 123), 2), "secondary": ((57, 111, 123), 2),
    "river": ((32, 112, 150), 4), "drainage": ((24, 72, 100), 1),
    "rail": ((91, 75, 96), 1),
}


class Radar:
    def __init__(self, settings: Settings, size: int = 444) -> None:
        self.settings = settings
        self.size = size
        self.radius_km = settings.radius_km
        self.accent = pygame.Color(settings.accent)
        self.cyan = pygame.Color(settings.secondary)
        self.small_font = pygame.font.SysFont("DejaVu Sans Mono", 10)
        self.label_font = pygame.font.SysFont("DejaVu Sans Mono", 12, bold=True)
        self.features: list[dict] = []
        self.bounds: list[float] = []
        self.map_status = "MAP NOT INSTALLED"
        self.attribution = "MAP DATA UNAVAILABLE"
        self.load_map()
        self.map_surface = pygame.Surface((size, size), pygame.SRCALPHA)
        self.mask = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.mask, (255, 255, 255, 255), (size // 2, size // 2), size // 2 - 7)
        self.rebuild_map()

    def load_map(self) -> None:
        try:
            opener = gzip.open if self.settings.map_file.suffix == ".gz" else open
            with opener(self.settings.map_file, "rt") as stream:
                data = json.load(stream)
            bounds = data["bounds"]
            features = data["features"]
            if data["version"] != 1 or not features or len(bounds) != 4:
                raise ValueError("Invalid map extract")
            if not all(math.isfinite(v) for v in bounds) or bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
                raise ValueError("Invalid map bounds")
            for feature in features:
                if not isinstance(feature["kind"], str) or len(feature["points"]) < 2:
                    raise ValueError("Invalid map feature")
                for lon, lat in feature["points"]:
                    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                        raise ValueError("Invalid map coordinate")
            self.features = features
            self.bounds = bounds
            self.map_status = "OFFLINE / " + data.get("label", "ABQ")
            self.attribution = data.get("attribution", "MAP DATA / SEE SOURCE METADATA")
        except (OSError, ValueError, KeyError, TypeError) as error:
            print("Map unavailable: " + type(error).__name__)
            self.features = []

    def project(self, latitude: float, longitude: float) -> tuple[int, int]:
        km_x = (longitude - self.settings.longitude) * 111.32 * math.cos(math.radians(self.settings.latitude))
        km_y = (latitude - self.settings.latitude) * 111.32
        pixels_per_km = (self.size / 2 - 10) / self.radius_km
        return (round(self.size / 2 + km_x * pixels_per_km),
                round(self.size / 2 - km_y * pixels_per_km))

    def zoom(self, factor: float) -> None:
        self.radius_km = max(1.0, min(100.0, self.radius_km * factor))
        self.rebuild_map()

    def rebuild_map(self) -> None:
        self.map_surface.fill((7, 13, 25, 255))
        for x in range(0, self.size, 24):
            pygame.draw.line(self.map_surface, (13, 27, 39), (x, 0), (x, self.size))
            pygame.draw.line(self.map_surface, (13, 27, 39), (0, x), (self.size, x))
        # Render filled areas before roads, independent of Overpass element order.
        for pass_number in range(2):
            for feature in self.features:
                kind = feature["kind"]
                area = kind in ("park", "water")
                if area != (pass_number == 0):
                    continue
                points: list[tuple[int, int]] = []
                for lon, lat in feature["points"]:
                    points.append(self.project(lat, lon))
                if len(points) < 2:
                    continue
                if area and len(points) >= 3:
                    color = (12, 36, 36) if kind == "park" else (12, 45, 67)
                    pygame.draw.polygon(self.map_surface, color, points)
                else:
                    color, width = ROAD_STYLES.get(kind, ((34, 56, 70), 1))
                    pygame.draw.lines(self.map_surface, color, False, points, width)
        if self.features:
            labels = [("DOWNTOWN", 35.0844, -106.6504), ("NOB HILL", 35.0794, -106.6018),
                      ("SUNPORT", 35.0402, -106.6092), ("OLD TOWN", 35.0965, -106.6698),
                      ("RIO GRANDE", 35.1450, -106.6830)]
            for name, lat, lon in labels:
                x, y = self.project(lat, lon)
                draw_text(self.map_surface, self.small_font, name, x + 4, y + 4, (103, 132, 148))
        else:
            draw_text(self.map_surface, self.label_font, "MAP NOT INSTALLED", 148, 160, self.accent)

    def inside(self, point: tuple[int, int]) -> bool:
        dx = point[0] - self.size / 2
        dy = point[1] - self.size / 2
        return dx * dx + dy * dy < (self.size / 2 - 16) ** 2

    def draw_aircraft(self, layer: pygame.Surface, plane: Aircraft) -> None:
        x, y = self.project(plane.position.latitude, plane.position.longitude)
        if not self.inside((x, y)):
            return
        angle = 0.0
        shape = [(0, -7), (7, 0), (0, 7), (-7, 0)]
        if plane.heading_deg is not None:
            angle = math.radians(plane.heading_deg)
            shape = [(0, -10), (7, 7), (0, 3), (-7, 7)]
        points: list[tuple[int, int]] = []
        for px, py in shape:
            points.append((round(x + px * math.cos(angle) - py * math.sin(angle)),
                           round(y + px * math.sin(angle) + py * math.cos(angle))))
        pygame.draw.circle(layer, (28, 66, 71), (x, y), 15, 1)
        pygame.draw.polygon(layer, self.cyan, points)
        draw_text(layer, self.small_font, plane.callsign, x + 13, y - 10, self.cyan, 90)
        altitude = "ALT ?" if plane.altitude_m is None else str(round(plane.altitude_m)) + "m"
        draw_text(layer, self.small_font, altitude, x + 13, y + 3,
                  (136, 164, 179), 90)

    def draw(self, surface: pygame.Surface, origin: tuple[int, int],
             aircraft: list[Aircraft], elapsed: float) -> None:
        layer = self.map_surface.copy()
        center = self.size // 2
        for radius in (self.size // 6, self.size // 3):
            pygame.draw.circle(layer, (30, 59, 72), (center, center), radius, 1)
        pygame.draw.line(layer, (26, 47, 60), (center, 0), (center, self.size))
        pygame.draw.line(layer, (26, 47, 60), (0, center), (self.size, center))
        if self.settings.scan_sweep:
            angle = elapsed * 0.5
            end = (round(center + math.sin(angle) * (center - 12)),
                   round(center - math.cos(angle) * (center - 12)))
            pygame.draw.line(layer, (26, 88, 83), (center, center), end, 2)
        for plane in aircraft:
            self.draw_aircraft(layer, plane)
        pygame.draw.circle(layer, self.accent, (center, center), 4)
        pygame.draw.circle(layer, self.accent, (center, center), 9, 1)
        # A fixed configured observer point; deliberately not presented as live GPS.
        draw_text(layer, self.small_font, "RX", center - 7, center + 13, self.accent)
        if self.features:
            west, south, east, north = self.bounds
            corners = [self.project(north, west), self.project(north, east),
                       self.project(south, east), self.project(south, west)]
            pygame.draw.lines(layer, (140, 70, 88), True, corners, 1)
        layer.blit(self.mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(layer, origin)
        cx = origin[0] + center
        cy = origin[1] + center
        pygame.draw.circle(surface, self.accent, (cx, cy), center - 4, 2)
        pygame.draw.circle(surface, (58, 86, 99), (cx, cy), center - 9, 1)
        draw_text(surface, self.label_font, "N", cx - 4, origin[1] + 12, self.cyan)
        draw_text(surface, self.small_font, "S", cx - 3, origin[1] + self.size - 25, self.cyan)
        draw_text(surface, self.small_font, "W", origin[0] + 14, cy - 5, self.cyan)
        draw_text(surface, self.small_font, "E", origin[0] + self.size - 22, cy - 5, self.cyan)
