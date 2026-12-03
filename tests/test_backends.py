import os
from pathlib import Path
import unittest
import numpy as np
from viewer.renderer import Renderer, MODES
from viewer.mesh import load_obj

ROOT = Path(__file__).resolve().parents[1]

class BackendParity(unittest.TestCase):
    def check_backend(self, name):
        mesh = load_obj(ROOT/'assets/bottle.obj')
        ref = Renderer(mesh, 161, 117)
        try:
            candidate = Renderer(mesh, 161, 117, name)
        except RuntimeError as exc:
            if os.getenv('RENDERER_REQUIRE_' + name.upper()) == '1':
                raise
            self.skipTest(str(exc))
        for mode in MODES:
            for angles in ((15,25,10),(60,120,60),(110,220,110)):
                with self.subTest(mode=mode,angles=angles):
                    a=ref.render(angles,mode).astype(np.int16)
                    b=candidate.render(angles,mode).astype(np.int16)
                    d=np.abs(a-b)
                    self.assertLessEqual(float(d.mean()), .1)
                    self.assertLessEqual(float((d>1).mean()), .001)

    def test_native(self):
        self.check_backend('native')

    def test_cuda(self):
        self.check_backend('cuda')

    def test_auto(self):
        mesh=load_obj(ROOT/'assets/bottle.obj')
        self.assertIn(Renderer(mesh,32,32,'auto').backend,('native','cuda','reference'))
