import numpy as np

def projection_matrix(fov=45, aspect=1, near=.1, far=30):
    f=1/np.tan(np.radians(fov)/2)
    return np.array([[f/aspect,0,0,0],[0,f,0,0],[0,0,(far+near)/(near-far),2*far*near/(near-far)],[0,0,-1,0]])

def clip_space(vertices, matrix):
    return vertices @ matrix.T

PLANES=np.array([[1,0,0,1],[-1,0,0,1],[0,1,0,1],[0,-1,0,1],[0,0,1,1],[0,0,-1,1]])

def clip_polygon(poly):
    """Sutherland-Hodgman homogéneo. Las primeras 4 columnas son clip xyzw;
    el resto son atributos interpolados en los cruces de los planos."""
    distances=poly[:,:4]@PLANES.T
    if np.all(distances>=0): return poly
    if np.any(np.all(distances<0,axis=0)): return np.empty((0,poly.shape[1]))
    for plane in PLANES:
        if not len(poly): break
        out=[]; prev=poly[-1]; dp=prev[:4]@plane
        for cur in poly:
            dc=cur[:4]@plane
            if (dp>=0)!=(dc>=0): out.append(prev+(cur-prev)*(dp/(dp-dc)))
            if dc>=0: out.append(cur)
            prev,dp=cur,dc
        poly=np.asarray(out).reshape(-1,poly.shape[1])
    return poly
