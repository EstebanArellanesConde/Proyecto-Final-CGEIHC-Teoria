from pathlib import Path
import os
import numpy as np
import pytest
from viewer.renderer import Renderer, MODES
from viewer.mesh import load_obj
from viewer.diagnostics import collect
from viewer.platform_support import enable_dpi_awareness
from types import SimpleNamespace

ROOT = Path(__file__).parents[1]


def test_native_custom_material():
    mesh = load_obj(ROOT/'assets/bottle.obj')
    for base in ((1., .15, .05), (.7, .7, .7)):
        ref = Renderer(mesh, 257, 241, 'reference', base)
        try:
            native = Renderer(mesh, 257, 241, 'native', base)
        except RuntimeError as exc:
            if os.getenv('RENDERER_REQUIRE_NATIVE') == '1':
                raise
            pytest.skip(str(exc))
        for mode in MODES:
            for pose, zoom in (((15,25,10), 1.), ((65,20,90), 2.3)):
                a = ref.render(pose, mode, zoom).astype(np.int16)
                b = native.render(pose, mode, zoom).astype(np.int16)
                d = np.abs(a-b)
                assert d.mean() <= .1
                assert (d > 1).mean() <= .001
        assert Renderer(mesh, 32, 32, 'auto', base).backend == 'native'


def test_runtime_diagnostics():
    report = collect()
    assert report['backends']['reference']['available']
    assert report['backends'][report['auto']]['available']
    if os.getenv('RENDERER_REQUIRE_NATIVE') == '1':
        assert report['backends']['native']['custom_material']
        assert report['auto'] == 'native'


def test_dpi_return_codes():
    calls = []
    fake = SimpleNamespace(shcore=SimpleNamespace(SetProcessDpiAwareness=lambda n: -1),
                           user32=SimpleNamespace(SetProcessDPIAware=lambda: calls.append(1) or 0))
    assert not enable_dpi_awareness('linux', fake)
    assert not calls
    assert not enable_dpi_awareness('win32', fake)
    assert calls == [1]
    fake.shcore.SetProcessDpiAwareness = lambda n: 0
    assert enable_dpi_awareness('win32', fake)
