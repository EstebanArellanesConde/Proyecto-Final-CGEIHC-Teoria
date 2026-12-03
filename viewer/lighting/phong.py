import numpy as np
from .common import vectors,diffuse,color,SHININESS

def shade(position,normal):
    n,l,v=vectors(position,normal)
    d=diffuse(n,l)
    r=2*np.sum(n*l,axis=-1,keepdims=True)*n-l
    s=np.where(d>0,np.maximum(np.sum(r*v,axis=-1),0)**SHININESS,0)
    return color(d,s)
