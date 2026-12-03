import numpy as np
from viewer.mesh import normalize
BASE=np.array([0.16,0.65,0.87])
LIGHT=np.array([2.5,3.0,4.0])
EYE=np.array([0.,0.,3.6])
KA=.17
KD=.78
KS=.48
SHININESS=32

def vectors(position, normal):
    return normalize(normal), normalize(LIGHT-position), normalize(EYE-position)

def diffuse(n,l):
    return np.maximum(np.sum(n*l,axis=-1),0)

def color(d,s=0,base=BASE):
    return np.clip(np.asarray(base)*(KA+KD*np.asarray(d)[...,None])+KS*np.asarray(s)[...,None],0,1)
