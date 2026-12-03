from .common import vectors,diffuse,color

def shade(position,normal):
    n,l,_=vectors(position,normal)
    return color(diffuse(n,l))
