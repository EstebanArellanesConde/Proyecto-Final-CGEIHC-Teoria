"""GUI workspace smoke test: python -m scripts.smoke_workspace (display required)."""
import tkinter as tk
from time import monotonic,sleep
from types import SimpleNamespace
import numpy as np
from viewer.gui import Viewer

def main():
    root=tk.Tk();view=Viewer(root,backend='auto')
    def until(f,timeout=60):
     t=monotonic()
     while not f():
      root.update();sleep(.01)
      if monotonic()-t>timeout:raise AssertionError(view.status.get())
    try:
     view.compare()
     until(lambda: view.results is not None and not view.live_busy)
     assert len(view.results)==5
     initial={m:f.copy() for m,f,_ in view.results}
     view._drag_start(SimpleNamespace(x_root=100,y_root=100))
     for i in range(1,10):
      view._drag_move(SimpleNamespace(x_root=100+i*8,y_root=100+i*3,state=0));root.update();sleep(.025)
     view._drag_end(SimpleNamespace(x_root=172,y_root=127,state=0))
     until(lambda:not view.live_busy)
     for m,f,_ in view.results:
      assert not np.array_equal(initial[m],f),m
      expected=view.renderer.render(view._angles(view.frame_index),m,view.zoom)
      assert np.array_equal(expected,f),m
     view.set_material('#EB8C00');until(lambda:not view.live_busy)
     assert view.renderer.backend in ('reference','native','cuda') and view.material_hex()=='#EB8C00'
     view.set_material(None);until(lambda:not view.live_busy)
     view.backend.set('auto');view.change_backend();until(lambda:not view.live_busy)
     view._zoom_by(1.1);until(lambda:not view.live_busy)
     assert view.zoom>1
     view.reset_orbit();until(lambda:not view.live_busy)
     root.update();sleep(.2);root.update()
     view.inspect('Phong');until(lambda:not view.live_busy)
     root.update();sleep(.2);root.update()
     view.toggle_play();until(lambda:view.playing);assert len(view.frames)==120
     view.toggle_play();view.compare();until(lambda:not view.live_busy);assert view.workspace=='Compare'
     print('Live synchronized drag, zoom, reset, inspect, animation: OK')
    finally:
     view.close();view.close()

if __name__ == "__main__":
    main()
