import numpy as np
from viewer.transforms.viewport import viewport
from viewer.lighting import phong,blinn_phong


def triangle(buffer,depth,tri,mode,flat):
    h,w=depth.shape
    p=viewport(tri[:,:4],w,h)
    xmin=max(0,int(np.floor(p[:,0].min()))); xmax=min(w-1,int(np.ceil(p[:,0].max())))
    ymin=max(0,int(np.floor(p[:,1].min()))); ymax=min(h-1,int(np.ceil(p[:,1].max())))
    if xmin>xmax or ymin>ymax: return
    a,b,c=p[:,:2]
    den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-10: return
    yy,xx=np.ogrid[ymin:ymax+1,xmin:xmax+1]; x=xx+.5; y=yy+.5
    l0=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
    l1=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
    l2=1-l0-l1
    z=l0*p[0,2]+l1*p[1,2]+l2*p[2,2]
    db=depth[ymin:ymax+1,xmin:xmax+1]
    mask=(l0>=-1e-9)&(l1>=-1e-9)&(l2>=-1e-9)&(z<db)
    if not mask.any(): return
    db[mask]=z[mask]
    pixels=buffer[ymin:ymax+1,xmin:xmax+1]
    if mode=='Lambert': rgb=flat
    else:
        weights=np.column_stack((l0[mask],l1[mask],l2[mask]))/tri[:,3]
        weights/=weights.sum(axis=1,keepdims=True)
        if mode=='Gouraud': rgb=weights@tri[:,10:13]
        else:
            attrs=weights@tri[:,4:10]
            shader=phong if mode=='Phong' else blinn_phong
            rgb=shader.shade(attrs[:,:3],attrs[:,3:6])
    pixels[mask]=np.rint(np.clip(rgb,0,1)*255).astype(np.uint8)


def wire_polygon(buffer,poly):
    """DDA 2D, aristas de la malla triangulada (incluidas las ocultas)."""
    h,w=buffer.shape[:2]; p=viewport(poly[:,:4],w,h)
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        n=max(1,int(np.ceil(np.max(np.abs(b[:2]-a[:2])))))
        x,y=np.rint(np.linspace(a[:2],b[:2],n+1)).astype(int).T
        mask=(x>=0)&(x<w)&(y>=0)&(y<h)
        buffer[y[mask],x[mask]]=[101,213,239]
