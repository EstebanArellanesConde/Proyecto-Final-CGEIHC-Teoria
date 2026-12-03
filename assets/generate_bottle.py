"""Genera una botella de revolución, con tapa y hombros, en OBJ simple."""
from math import sin,cos,tau
from pathlib import Path

def generate(path,segments=20):
    profile=[(-1,.27),(-.96,.33),(-.82,.34),(-.72,.32),(-.62,.34),(.32,.34),(.42,.32),(.52,.34),(.70,.21),(.77,.13),(.82,.13),(.83,.17),(.98,.17),(1,.15)]
    lines=['# Botella de agua de prueba; eje vertical Y']
    for y,r in profile:
        for j in range(segments):
            theta=tau*j/segments
            lines.append(f'v {r*cos(theta):.7f} {y:.7f} {r*sin(theta):.7f}')
    for i in range(len(profile)-1):
        for j in range(segments):
            a=i*segments+j+1; b=i*segments+(j+1)%segments+1
            c=a+segments; d=b+segments
            lines.extend([f'f {a} {c} {b}',f'f {b} {c} {d}'])
    lines.extend(['v 0 -1 0','v 0 1 0'])
    bottom=len(profile)*segments+1; top=bottom+1
    for j in range(segments):
        a=j+1; b=(j+1)%segments+1
        lines.extend([f'f {bottom} {a} {b}',f'f {top} {b+(len(profile)-1)*segments} {a+(len(profile)-1)*segments}'])
    Path(path).write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__': generate(Path(__file__).with_name('bottle.obj'))
