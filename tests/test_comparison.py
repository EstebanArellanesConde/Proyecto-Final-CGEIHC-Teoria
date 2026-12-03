from pathlib import Path
from viewer.comparison import render_comparison, comparison_image, difference
from viewer.mesh import load_obj
from viewer.renderer import Renderer, MODES


def test_comparison():
    mesh = load_obj(Path(__file__).parents[1] / 'assets' / 'bottle.obj')
    renderer = Renderer(mesh, 96, 96)
    results = render_comparison(renderer, (15, 30, 0))
    assert tuple(mode for mode, _, _ in results) == MODES
    assert all(frame.shape == (96, 96, 3) for _, frame, _ in results)
    assert difference(results[3][1], results[3][1]) == 0
    assert difference(results[1][1], results[3][1]) > 0
    assert comparison_image(results).size == (900, 732)
    assert not render_comparison(renderer, (0, 0, 0), lambda: True)


def test_zoom_and_wireframe():
    import numpy as np
    import pytest
    r = Renderer(load_obj(Path(__file__).parents[1] / 'assets' / 'bottle.obj'), 120, 120)
    a = r.render((0, 0, 0), 'Wireframe')
    b = r.render((0, 0, 0), 'Wireframe', 1.3)
    assert not np.array_equal(a, b)
    assert np.any(r.render((25, 35, 40), 'Wireframe', 2.5) != [18, 25, 36])
    assert np.array_equal(a, r.render((0, 0, 0), 'Wireframe', 1.0))
    with pytest.raises(ValueError):
        r.render(zoom=0)
