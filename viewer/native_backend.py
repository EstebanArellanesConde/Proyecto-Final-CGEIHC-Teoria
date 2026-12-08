"""Optional C ABI backend. Geometry/clipping remain in Python; native code owns pixels."""
import ctypes as ct
import os
from pathlib import Path
import sys
import numpy as np
from viewer.transforms.viewport import viewport

ROOT = Path(__file__).resolve().parents[1]
MODES = {'Lambert': 1, 'Gouraud': 2, 'Phong': 3, 'Blinn-Phong': 4}
TILE = 16


def library(backend):
    name = 'renderer_cuda' if backend == 'cuda' else 'renderer_cpu'
    filename = name + '.dll' if sys.platform == 'win32' else 'lib' + name + ('.dylib' if sys.platform == 'darwin' else '.so')
    override = os.getenv('RENDERER_' + ('CUDA' if backend == 'cuda' else 'CPU') + '_LIBRARY')
    paths = [Path(override)] if override else [ROOT / 'native' / filename] + [ROOT / 'build' / kind / 'bin' / 'Release' / filename for kind in ('cuda', 'cpu')]
    if not override and getattr(sys, 'frozen', False):
        exe_dir = Path(sys.executable).resolve().parent
        if getattr(sys, '_MEIPASS', None):
            paths.append(Path(sys._MEIPASS) / 'native' / filename)
        paths.append(exe_dir / filename)
        if sys.platform == 'darwin':
            for directory in ('Frameworks', 'Resources'):
                paths.append(exe_dir.parent / directory / 'native' / filename)
    errors = []
    for p in paths:
        if not p.is_file():
            continue
        try:
            lib = ct.CDLL(str(p.resolve()))
            if backend == 'cuda':
                lib.renderer_device_count.restype = ct.c_int
                lib.renderer_device_count.argtypes = []
                if lib.renderer_device_count() < 1:
                    raise RuntimeError('No hay GPU CUDA accesible')
            lib.render_pixels.restype = ct.c_int
            lib.render_pixels.argtypes = [ct.c_int] * 8 + [ct.c_void_p] * 5
            if hasattr(lib, "render_pixels_v2"):
                lib.render_pixels_v2.restype = ct.c_int
                lib.render_pixels_v2.argtypes = [ct.c_int] * 8 + [ct.c_void_p] * 6
            return lib
        except (OSError, AttributeError, RuntimeError) as exc:
            errors.append(str(exc))
    raise RuntimeError(f'Backend {backend} no disponible: ' + ('; '.join(errors) or 'biblioteca no compilada'))


def choose(requested, custom=False):
    if requested == 'reference':
        return 'reference', None
    if requested == 'auto':
        # Small models often benefit more from the CPU, avoiding transfers to GPU.
        for name in ('native', 'cuda'):
            try:
                lib = library(name)
                if custom and not hasattr(lib, "render_pixels_v2"):
                    continue
                return name, lib
            except RuntimeError:
                pass
        return 'reference', None
    if requested not in ('native', 'cuda'):
        raise ValueError(f'Backend desconocido: {requested}')
    lib = library(requested)
    if custom and not hasattr(lib, "render_pixels_v2"):
        raise RuntimeError("Este backend no admite colores personalizados: recompila C++ o usa Python")
    return requested, lib


def render(lib, width, height, mode, triangles, flats, buffer, base=(.16,.65,.87)):
    tris = np.array(triangles, dtype=np.float64).reshape(-1, 3, 13)
    if len(tris):
        p = viewport(tris.reshape(-1, 13)[:, :4], width, height).reshape(-1, 3, 3)
        tris[:, :, :3] = p
    flat = np.ascontiguousarray(flats, dtype=np.float64).reshape(-1, 3)
    nx, ny = (width+TILE-1)//TILE, (height+TILE-1)//TILE
    bins = [[] for _ in range(nx*ny)]
    if len(tris):
        mins = np.floor(p[:, :, :2].min(axis=1)).astype(int)
        maxs = np.ceil(p[:, :, :2].max(axis=1)).astype(int)
        for i, ((x0,y0),(x1,y1)) in enumerate(zip(mins,maxs)):
            for ty in range(max(0,y0//TILE),min(ny-1,y1//TILE)+1):
                for tx in range(max(0,x0//TILE),min(nx-1,x1//TILE)+1):
                    bins[ty*nx+tx].append(i)
    offsets = np.zeros(len(bins)+1, dtype=np.int32)
    offsets[1:] = np.cumsum([len(b) for b in bins], dtype=np.int64)
    ids = np.array([i for b in bins for i in b], dtype=np.int32)
    ptrs = [ct.c_void_p(a.ctypes.data) for a in (tris,flat,offsets,ids,buffer)]
    args = (width,height,MODES[mode],TILE,nx,ny,len(tris),len(ids),*ptrs)
    if hasattr(lib, "render_pixels_v2"):
        rgb = np.ascontiguousarray(base, dtype=np.float64)
        result = lib.render_pixels_v2(*args, ct.c_void_p(rgb.ctypes.data))
    else:
        result = lib.render_pixels(*args)
    if result:
        raise RuntimeError(f'Error del backend nativo/CUDA: {result}')
