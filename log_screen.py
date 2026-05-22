import gif_pygame as pg
import pygame
class log_screen:
    def __init__(self, surface, gif_path):
        self.surface = surface
        self.gif_path = gif_path
        self.gif = pg.load(gif_path)
        surface.render(self.gif)
    def draw_rect(self, x, y, w, h, color, text):
        r = pygame.Rect(x,y,w,h)
        pygame.draw.rect(surface=self.surface, color=color, rect=r)