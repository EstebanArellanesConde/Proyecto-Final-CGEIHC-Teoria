import numpy as np
from .common import BASE,vectors,diffuse,color,SHININESS,normalize

def shade(position,normal,base=BASE):
    n,l,v=vectors(position,normal)
    d=diffuse(n,l)
    h=normalize(l+v)
    s=np.where(d>0,np.maximum(np.sum(n*h,axis=-1),0)**(4*SHININESS),0)
    return color(d,s,base=base)
