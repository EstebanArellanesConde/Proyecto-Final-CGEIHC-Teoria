"""Run from project root: python -m scripts.smoke_gui (requires a display)."""
import tkinter as tk
from time import monotonic, sleep
from viewer.gui import Viewer, DEFAULT
from viewer.animation import FRAME_COUNT


def main():
    root = tk.Tk()
    view = Viewer(root, backend='auto')

    def until(predicate, timeout=90):
        start = monotonic()
        while not predicate():
            root.update()
            sleep(.008)
            if monotonic() - start > timeout:
                raise AssertionError(view.status.get())

    try:
        until(lambda: view.current is not None)
        view.mode.set('Gouraud')
        view.invalidate()
        until(lambda: view.current is not None)
        view.toggle_play()
        until(lambda: view.playing and len(view.frames) == FRAME_COUNT)
        until(lambda: view.frame_index > 3)
        view.toggle_play()
        assert not view.playing
        view.seek('60')
        assert view.frame_index == 60
        view.stop()
        assert view.frame_index == 0
        view.set_model(DEFAULT.with_name('cube.obj'))
        until(lambda: view.current is not None)
        assert len(view.renderer.mesh.faces) == 12
        view.backend.set('reference')
        view.change_backend()
        until(lambda: view.current is not None)
        assert view.renderer.backend == 'reference'
    finally:
        view.close()
    print('GUI smoke OK')


if __name__ == '__main__':
    main()
