"""A fixed portrait canvas, fitted to the Pi's display without stretching."""
import pygame

CANVAS_SIZE = (480, 800)


class Display:
    def __init__(self, fullscreen: bool) -> None:
        size = (0, 0) if fullscreen else CANVAS_SIZE
        flags = pygame.FULLSCREEN if fullscreen else 0
        self.window = pygame.display.set_mode(size, flags)
        self.canvas = pygame.Surface(CANVAS_SIZE)
        width, height = self.window.get_size()
        scale = min(width / CANVAS_SIZE[0], height / CANVAS_SIZE[1])
        self.size = (round(CANVAS_SIZE[0] * scale), round(CANVAS_SIZE[1] * scale))
        self.offset = ((width - self.size[0]) // 2, (height - self.size[1]) // 2)
        self.scaled = pygame.Surface(self.size)
        pygame.mouse.set_visible(not fullscreen)

    def present(self) -> None:
        self.window.fill((5, 9, 19))
        pygame.transform.scale(self.canvas, self.size, self.scaled)
        self.window.blit(self.scaled, self.offset)
        pygame.display.flip()
