import pygame
from tools import PILGifPlayer
class DefaultScreen:
    def __init__(self, surface, gif_path):
        self.surface = surface
        self.gif_path = gif_path
        self.gif_p = PILGifPlayer(gif_path)
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 11)
        surface.fill((0, 0, 0))

    def draw_rect(self, s, x, y, w, h, color, text):
        temp_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(surface=temp_surf, color=color, rect=(0, 0, w, h))

        text_surf = self.font.render(text, True, (255, 255, 255))
        text_y = (h // 2) - (text_surf.get_height() // 2)
        temp_surf.blit(text_surf, (8, text_y))

        s.blit(temp_surf, (x, y))

    def render_gif(self, center, wifi_strings, alert_ssids):
        frame_surface = pygame.Surface((240, 240), pygame.SRCALPHA)

        self.gif_p.update(8)
        frame_surface.blit(self.gif_p.get_surface(), (0, 0))

        start_y = 28
        rect_h = 32
        spacing = 6
        rect_w = 150
        x_pos = 45

        for i in range(5):
            y_pos = start_y + (i * (rect_h + spacing))
            text_str = wifi_strings[i]
            color = (0, 100, 220, 120)
            if any(element in text_str for element in alert_ssids):
                color = (200, 0, 0, 160)

            self.draw_rect(frame_surface, x_pos, y_pos, rect_w, rect_h, color, text_str)

        mask = pygame.Surface((240, 240), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (120, 120), 120)

        mask.blit(frame_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        #self.surface.fill((0, 0, 0))
        self.gif_p.update(1)
        self.surface.blit(mask, center)
        #pygame.display.flip()
