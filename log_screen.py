"""Compact Wi-Fi list; observed networks are never treated as Kismet alerts."""
import pygame
from models import WiFiNetwork
from settings import Settings
from tools import draw_text


class WiFiPanel:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.accent = pygame.Color(settings.accent)
        self.cyan = pygame.Color(settings.secondary)
        self.font = pygame.font.SysFont("DejaVu Sans Mono", 12, bold=True)
        self.small_font = pygame.font.SysFont("DejaVu Sans Mono", 10)

    def draw(self, surface: pygame.Surface, networks: list[WiFiNetwork]) -> None:
        pygame.draw.rect(surface, (9, 17, 30), (18, 600, 444, 164), border_radius=8)
        if not self.settings.wifi:
            draw_text(surface, self.font, "WI-FI DISABLED", 32, 625, (127, 150, 166))
            return
        if not networks:
            draw_text(surface, self.font, "NO RECENT ACCESS POINTS", 32, 625, (127, 150, 166))
            return
        for i in range(min(5, len(networks))):
            network = networks[i]
            y = 603 + i * 32
            color = self.cyan
            if network.ssid in self.settings.alert_ssids:
                color = self.accent
            draw_text(surface, self.small_font, format(i + 1, "02"), 28, y + 3, (99, 118, 141))
            draw_text(surface, self.font, network.ssid, 52, y + 2, color, 250)
            detail = network.security + " / CH " + network.channel + " / " + str(network.packets) + " PKT"
            draw_text(surface, self.small_font, detail, 52, y + 17, (139, 154, 173), 315)
            signal = str(network.signal_dbm) + " dBm" if network.signal_valid else "UNKNOWN"
            draw_text(surface, self.small_font, signal, 377, y + 3, color, 76)
            strength = max(0, min(5, (network.signal_dbm + 100) // 12))
            if not network.signal_valid:
                strength = 0
            for bar in range(5):
                height = 3 + bar * 2
                bar_color = color if bar < strength else (30, 43, 56)
                pygame.draw.rect(surface, bar_color, (382 + bar * 12, y + 27 - height, 7, height))
