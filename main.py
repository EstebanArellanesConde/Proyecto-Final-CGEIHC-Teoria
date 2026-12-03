import argparse
import sys
from pathlib import Path

from viewer.mesh import load_obj
from viewer.renderer import MODES, Renderer


def main():
    parser = argparse.ArgumentParser(description="Visualizador 3D híbrido")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--render", type=Path, help="Exporta un cuadro PNG")
    output.add_argument("--diagnostics", type=Path, help="Guarda diagnóstico de backends en JSON")
    output.add_argument("--gif", type=Path, help="Exporta la animación en bucle")
    parser.add_argument("--obj", type=Path, default=Path(__file__).parent / "assets/bottle.obj")
    parser.add_argument("--color", help="Material RGB hexadecimal para exportaciones, por ejemplo EB8C00")
    parser.add_argument("--mode", choices=MODES, default="Phong")
    parser.add_argument("--angles", type=float, nargs=3, default=(15, 25, 10))
    parser.add_argument("--backend", choices=("reference", "native", "cuda", "auto"), default=None)
    parser.add_argument("--width", type=int, default=360)
    parser.add_argument("--height", type=int, default=360)
    args = parser.parse_args()
    if args.width <= 0 or args.height <= 0:
        parser.error("La resolución debe ser positiva")
    args.backend = args.backend or ("auto" if getattr(sys, "frozen", False) and not (args.render or args.gif) else "reference")
    if args.diagnostics:
        from viewer.diagnostics import write_diagnostics
        write_diagnostics(args.diagnostics)
        return
    if args.color and not (args.render or args.gif):
        parser.error("--color requiere --render o --gif")
    base = None
    if args.color:
        color = args.color.removeprefix("#")
        if len(color) != 6 or any(c not in "0123456789abcdefABCDEF" for c in color):
            parser.error("--color requiere seis dígitos hexadecimales")
        base = tuple(int(color[i:i+2], 16)/255 for i in (0, 2, 4))
    if args.render or args.gif:
        renderer = Renderer(load_obj(args.obj), args.width, args.height, args.backend, base)
        if args.gif:
            from viewer.export import export_gif

            export_gif(renderer, args.gif, args.mode)
        else:
            from PIL import Image

            args.render.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(renderer.render(args.angles, args.mode)).save(args.render)
    else:
        from viewer.gui import main as run_gui

        run_gui(args.obj, args.mode, args.backend, args.width, args.height)


if __name__ == "__main__":
    main()
