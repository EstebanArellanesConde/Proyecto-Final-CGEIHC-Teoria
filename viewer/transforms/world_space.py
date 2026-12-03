import numpy as np

def model_matrix(angles, translation=(0,0,0), scale=(1,1,1)):
    x,y,z=np.radians(angles)
    cx,cy,cz=np.cos([x,y,z]); sx,sy,sz=np.sin([x,y,z])
    rx=np.array([[1,0,0,0],[0,cx,-sx,0],[0,sx,cx,0],[0,0,0,1]])
    ry=np.array([[cy,0,sy,0],[0,1,0,0],[-sy,0,cy,0],[0,0,0,1]])
    rz=np.array([[cz,-sz,0,0],[sz,cz,0,0],[0,0,1,0],[0,0,0,1]])
    t=np.eye(4); t[:3,3]=translation
    return t @ rz @ ry @ rx @ np.diag([*scale,1])

def world_space(vertices, matrix):
    return vertices @ matrix.T

def normal_matrix(matrix):
    return np.linalg.inv(matrix[:3,:3]).T
