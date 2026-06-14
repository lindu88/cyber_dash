import pygame
from PIL import Image, ImageSequence
class PILGifPlayer:
    def __init__(self, filename):
        self.frames = []
        self.delays = []
        self.current_frame = 0
        self.time_acc = 0

        with Image.open(filename) as img:
            for frame in ImageSequence.Iterator(img):
                frame_rgba = frame.convert("RGBA")
                size = frame_rgba.size
                data = frame_rgba.tobytes()

                pygame_surface = pygame.image.frombytes(data, size, "RGBA")
                self.frames.append(pygame_surface)

                duration = frame.info.get('duration', 100)
                self.delays.append(duration)

    def update(self, dt):
        if len(self.frames) <= 1:
            return

        self.time_acc += dt
        while self.time_acc >= self.delays[self.current_frame]:
            self.time_acc -= self.delays[self.current_frame]
            self.current_frame = (self.current_frame + 1) % len(self.frames)

    def get_surface(self):
        return self.frames[self.current_frame]