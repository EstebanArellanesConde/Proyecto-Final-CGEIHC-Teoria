"""Headless exports. GIF frame delays use centisecond quantization."""
from pathlib import Path

from PIL import Image

from viewer.animation import FPS, FRAME_COUNT, pose


def gif_delays():
    """120 delays of 40/50 ms, with exactly 5000 ms per cycle."""
    boundaries = [round(i * 100 / FPS) * 10 for i in range(FRAME_COUNT + 1)]
    return [b - a for a, b in zip(boundaries, boundaries[1:])]


def export_gif(renderer, path, mode="Phong"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = [Image.fromarray(renderer.render(pose(i), mode)) for i in range(FRAME_COUNT)]
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=gif_delays(),
        loop=0,
        disposal=2,
        optimize=False,
    )
