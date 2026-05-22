import gif_pygame as gif_pg
import pygame
class DefaultScreen:
    def __init__(self, surface, gif_path):
        self.surface = surface
        self.gif_path = gif_path
        self.gif = gif_pg.load(gif_path)
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 11)
        surface.fill((0, 0, 0))

    def draw_rect(self, x, y, w, h, color, text):
        temp_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(surface=temp_surf, color=color, rect=(0, 0, w, h))

        text_surf = self.font.render(text, True, (255, 255, 255))
        text_y = (h // 2) - (text_surf.get_height() // 2)
        temp_surf.blit(text_surf, (8, text_y))

        self.surface.blit(temp_surf, (x, y))

    def render_gif(self, wifi_strings, alert_ssids):
        self.gif.render(self.surface, (0, 0))
        start_y = 10
        rect_h = 36
        spacing = 8
        rect_w = 220
        x_pos = 10
        for i in range(5):
            y_pos = start_y + (i * (rect_h + spacing))
            text_str = wifi_strings[i]
            color = (0, 100, 220, 120)
            if any(element in text_str for element in alert_ssids):
                color = (200, 0, 0, 160)
            self.draw_rect(x_pos, y_pos, rect_w, rect_h, color, text_str)

        pygame.display.flip()
