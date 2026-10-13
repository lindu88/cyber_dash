"""ONI: offline Albuquerque map and a mock/live read-only Kismet dashboard."""
import argparse
from pathlib import Path
import time
import pygame
from kismet_interface import KismetFeed
from log_screen import WiFiPanel
from models import Snapshot
from plane_radar import Radar
from settings import DEFAULT_CONFIG, Settings, load_settings
from display import Display
from tools import draw_text, load_art


class Dashboard:
    def __init__(self, surface: pygame.Surface, settings: Settings) -> None:
        self.surface = surface
        self.settings = settings
        self.radar = Radar(settings)
        self.wifi = WiFiPanel(settings)
        self.accent = pygame.Color(settings.accent)
        self.cyan = pygame.Color(settings.secondary)
        self.font = pygame.font.SysFont("DejaVu Sans Mono", 18, bold=True)
        self.small_font = pygame.font.SysFont("DejaVu Sans Mono", 10)
        self.mascot = load_art(settings.mascot, (270, 180))
        self.started_at = time.monotonic()

    def draw(self, snapshot: Snapshot, dt_ms: float) -> None:
        s = self.surface
        s.fill((5, 9, 19))
        # The mascot is replaceable and confined to the header so it cannot hide data.
        if self.mascot is not None:
            self.mascot.update(dt_ms)
            s.set_clip((210, 0, 270, 110))
            s.blit(self.mascot.get_surface(), (210, -25))
            s.set_clip(None)
        draw_text(s, self.small_font, "ABQ // " + format(self.settings.latitude, ".4f") + " N / " +
                  format(abs(self.settings.longitude), ".4f") + " W", 20, 16, self.cyan, 255)
        draw_text(s, self.font, self.settings.title, 20, 37, (245, 229, 242), 285)
        draw_text(s, self.small_font, "PASSIVE RF / AIRSPACE MONITOR", 20, 65, (148, 153, 180))
        pygame.draw.rect(s, (52, 21, 43), (20, 84, 200, 20), border_radius=3)
        draw_text(s, self.small_font, snapshot.status, 28, 88, self.accent, 182)
        pygame.draw.line(s, self.accent, (20, 112), (460, 112))
        self.radar.draw(s, (18, 118), snapshot.aircraft, time.monotonic() - self.started_at)
        draw_text(s, self.small_font, self.radar.map_status + " / " +
                  format(self.radar.radius_km, ".1f") + "km", 20, 566, self.cyan)
        draw_text(s, self.small_font, "AIR " + str(len(snapshot.aircraft)) + " / NORTH UP",
                  318, 566, (147, 160, 181), 145)
        draw_text(s, self.small_font, self.radar.attribution, 20, 580,
                  (108, 123, 146))
        self.wifi.draw(s, snapshot.networks)
        if snapshot.error:
            footer = snapshot.error
            color = self.accent
        else:
            age = max(0.0, time.time() - snapshot.updated_at) if snapshot.updated_at else 0.0
            footer = "RX: CONFIGURED / UPDATE " + str(int(age)) + "s / +/- ZOOM / ESC EXIT"
            color = (122, 146, 161)
        draw_text(s, self.small_font, footer, 20, 781, color, 440)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", type=Path, default=DEFAULT_CONFIG)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--windowed", action="store_true", help="Use a 480x800 window instead of fullscreen")
    mode.add_argument("--fullscreen", action="store_true", help="Also exercise fullscreen in headless mode")
    parser.add_argument("--headless", action="store_true", help="Use SDL's dummy display/audio drivers")
    parser.add_argument("--frames", type=int, default=0, help="Exit after N rendered frames (0 = interactive)")
    parser.add_argument("--screenshot", type=Path, help="Save the last rendered frame")
    args = parser.parse_args()
    if args.frames < 0:
        parser.error("--frames cannot be negative")
    if args.headless:
        import os
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    settings = load_settings(args.settings)
    pygame.display.init()
    pygame.font.init()
    feed = KismetFeed(settings)
    try:
        display = Display(args.fullscreen or not (args.headless or args.windowed))
        pygame.display.set_caption(settings.title)
        dashboard = Dashboard(display.canvas, settings)
        clock = pygame.time.Clock()
        feed.start()
        running = True
        frames = 0
        while running:
            dt = clock.tick(30)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                        dashboard.radar.zoom(0.8)
                    elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                        dashboard.radar.zoom(1.25)
            snapshot = feed.read()
            # Remove stale targets even when the background poll is still blocked.
            if snapshot.updated_at and time.time() - snapshot.updated_at > settings.stale_seconds:
                snapshot = Snapshot(status=settings.mode.upper() + " / STALE", error="Feed stale",
                                    updated_at=snapshot.updated_at)
            dashboard.draw(snapshot, dt)
            display.present()
            frames += 1
            if args.frames and frames >= args.frames:
                running = False
        if args.screenshot:
            pygame.image.save(display.window, str(args.screenshot))
        return 0
    finally:
        feed.close()
        pygame.quit()


if __name__ == "__main__":
    raise SystemExit(main())
