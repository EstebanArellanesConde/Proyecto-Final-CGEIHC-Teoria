"""Independent mathematical invariants and an end-to-end GIF smoke test."""
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from viewer.animation import FRAME_COUNT, pose
from viewer.export import export_gif, gif_delays
from viewer.lighting import lambert
from viewer.lighting.common import BASE, KA, KD, LIGHT
from viewer.mesh import load_obj, normalize
from viewer.renderer import MODES, Renderer
from viewer.transforms.world_space import model_matrix

ROOT = Path(__file__).resolve().parents[1]


def test_cube_triangulation():
    mesh = load_obj(ROOT / "assets/cube.obj")
    assert mesh.vertices.shape == (8, 3)
    assert mesh.faces.shape == (12, 3)


@pytest.mark.parametrize("mode", MODES)
def test_cube_smoke(mode):
    renderer = Renderer(load_obj(ROOT / "assets/cube.obj"), 100, 100)
    frame = renderer.render((15, 25, 10), mode)
    assert frame.shape == (100, 100, 3)
    assert np.any(np.any(frame != [18, 25, 36], axis=-1))


def test_lambert_ambient_and_diffuse():
    point = np.zeros((1, 3))
    direction = normalize(LIGHT[None, :])
    np.testing.assert_allclose(lambert.shade(point, direction), (BASE * (KA + KD))[None, :])
    np.testing.assert_allclose(lambert.shade(point, -direction), (BASE * KA)[None, :])


def test_loop_gif_delays():
    assert len(gif_delays()) == FRAME_COUNT == 120
    assert set(gif_delays()) == {40, 50}
    assert sum(gif_delays()) == 5000
    np.testing.assert_allclose(model_matrix(pose(120)), model_matrix(pose(0)), atol=1e-12)
    np.testing.assert_allclose(np.array(pose(119)) + [3, 6, 3], [360, 720, 360])


def test_export_gif(tmp_path):
    # Small fake renderer verifies exporter independently of expensive geometry.
    class FrameSource:
        def render(self, angles, mode):
            return np.full((8, 8, 3), round(angles[0] / 3), dtype=np.uint8)

    path = tmp_path / "animation.gif"
    export_gif(FrameSource(), path)
    with Image.open(path) as image:
        assert image.info["loop"] == 0
        assert image.n_frames == 120
        durations = []
        for i in range(image.n_frames):
            image.seek(i)
            durations.append(image.info["duration"])
        assert sum(durations) == 5000
