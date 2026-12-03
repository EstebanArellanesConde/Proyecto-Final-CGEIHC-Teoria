from .common import BASE,vectors,diffuse,color

def shade(position,normal,base=BASE):
    n,l,_=vectors(position,normal)
    return color(diffuse(n,l),base=base)
