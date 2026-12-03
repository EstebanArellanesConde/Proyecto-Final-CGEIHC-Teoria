import numpy as np

def object_space(vertices):
    """Centra el modelo, ajusta su extensión máxima a 2 y añade w=1."""
    low,high=vertices.min(axis=0),vertices.max(axis=0)
    extent=np.max(high-low)
    if extent <= 1e-12: raise ValueError('Modelo sin extensión')
    p=(vertices-(low+high)/2)*(2/extent)
    return np.column_stack((p,np.ones(len(p))))
