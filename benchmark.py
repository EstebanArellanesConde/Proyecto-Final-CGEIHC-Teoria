"""Median wall time, including CPU geometry, binning, and transfers; excluding GUI."""
import argparse
from pathlib import Path
from time import perf_counter
import numpy as np
from viewer.renderer import Renderer, MODES
from viewer.animation import pose
from viewer.mesh import load_obj

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--backend',nargs='+',default=['reference','native'])
    p.add_argument('--width',type=int,default=360)
    p.add_argument('--height',type=int,default=360)
    p.add_argument('--frames',type=int,default=12)
    a=p.parse_args()
    if a.frames<1: p.error('--frames must be positive')
    m=load_obj(Path(__file__).resolve().parent/'assets/bottle.obj')
    for backend in a.backend:
        r=Renderer(m,a.width,a.height,backend)
        for mode in MODES:
            r.render(pose(0),mode)
            times=[]
            for i in range(a.frames):
                t=perf_counter();r.render(pose(i*120//a.frames),mode);times.append((perf_counter()-t)*1000)
            med=np.median(times)
            print(f'{r.backend:10s} {mode:12s} median={med:8.2f} ms  p95={np.percentile(times,95):8.2f} ms  equiv={1000/med:7.2f} FPS')
if __name__=='__main__': main()
