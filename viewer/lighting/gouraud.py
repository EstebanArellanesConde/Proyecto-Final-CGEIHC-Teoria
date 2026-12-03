from .phong import shade

def vertex_colors(positions,normals):
    """Iluminación Phong evaluada por vértice, no por píxel."""
    return shade(positions,normals)
