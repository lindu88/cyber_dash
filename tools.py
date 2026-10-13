"""Small drawing helpers and image/GIF loading."""
from pathlib import Path
import pygame
from PIL import Image, ImageSequence


class PILGifPlayer:
    def __init__(self, filename: Path | str, size: tuple[int, int] | None = None) -> None:
        self.frames: list[pygame.Surface] = []
        self.delays: list[int] = []
        self.current_frame = 0
        self.time_acc = 0.0
        with Image.open(filename) as image:
            for frame in ImageSequence.Iterator(image):
                rgba = frame.convert("RGBA")
                if size is not None:
                    rgba.thumbnail(size, Image.Resampling.LANCZOS)
                self.frames.append(pygame.image.frombytes(rgba.tobytes(), rgba.size, "RGBA"))
                self.delays.append(max(20, int(frame.info.get("duration", 100))))

    def update(self, dt_ms: float) -> None:
        if len(self.frames) <= 1:
            return
        self.time_acc += max(0.0, dt_ms)
        while self.time_acc >= self.delays[self.current_frame]:
            self.time_acc -= self.delays[self.current_frame]
            self.current_frame = (self.current_frame + 1) % len(self.frames)

    def get_surface(self) -> pygame.Surface:
        return self.frames[self.current_frame]


def load_art(path: Path | None, size: tuple[int, int]) -> PILGifPlayer | None:
    if path is None:
        return None
    try:
        return PILGifPlayer(path, size)
    except (OSError, ValueError):
        print("Artwork unavailable: " + str(path))
        return None


def draw_text(surface: pygame.Surface, font: pygame.font.Font, text: str,
              x: int, y: int, color: pygame.Color | tuple[int, int, int],
              max_width: int = 0) -> None:
    text = "".join(c if c.isprintable() else " " for c in text)
    while max_width > 0 and len(text) > 1 and font.size(text)[0] > max_width:
        text = text[:-2] + "~"
    surface.blit(font.render(text, True, color), (x, y))
