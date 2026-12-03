import numpy as np
from viewer.mesh import normalize

def view_matrix(eye=(0,0,3.6), target=(0,0,0), up=(0,1,0)):
    eye=np.asarray(eye,dtype=float)
    forward=normalize(np.asarray(target)-eye)
    right=normalize(np.cross(forward,up))
    upward=np.cross(right,forward)
    v=np.eye(4); v[:3,:3]=[right,upward,-forward]
    v[:3,3]=-v[:3,:3]@eye
    return v

def camera_space(vertices, matrix):
    return vertices @ matrix.T
