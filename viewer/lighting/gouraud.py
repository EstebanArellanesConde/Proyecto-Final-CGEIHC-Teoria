from .phong import shade
from .common import BASE

def vertex_colors(positions,normals,base=BASE):
    """Iluminación Phong evaluada por vértice, no por píxel."""
    return shade(positions,normals,base)
