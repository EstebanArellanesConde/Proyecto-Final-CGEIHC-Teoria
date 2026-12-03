from dataclasses import dataclass
import numpy as np

@dataclass
class Mesh:
    vertices: np.ndarray
    faces: np.ndarray
    normals: np.ndarray  # (caras, 3 esquinas, 3 componentes)


def normalize(v):
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def load_obj(path):
    """OBJ simple: v, vn y f; índices positivos/negativos; polígonos convexos."""
    vertices, normals, faces, normal_ids = [], [], [], []
    def index(s, count):
        i = int(s)
        if not i or not -count <= i <= count:
            raise ValueError(f'Índice OBJ fuera de rango: {i}')
        return i-1 if i > 0 else count+i
    with open(path, encoding='utf-8-sig') as f:
        for line in f:
            fields = line.split('#', 1)[0].split()
            if not fields: continue
            kind, *args = fields
            if kind in ('v', 'vn'):
                if len(args) < 3: raise ValueError('Vértice/normal incompleto')
                (vertices if kind == 'v' else normals).append([float(x) for x in args[:3]])
            elif kind == 'f':
                corners = [s.split('/') for s in args]
                if len(corners) < 3: raise ValueError('Cara incompleta')
                ids = [index(c[0],len(vertices)) for c in corners]
                ns = [index(c[2],len(normals)) if len(c)>2 and c[2] else -1 for c in corners]
                for i in range(1,len(ids)-1):
                    faces.append([ids[0],ids[i],ids[i+1]])
                    normal_ids.append([ns[0],ns[i],ns[i+1]])
    if not vertices or not faces: raise ValueError('OBJ sin geometría válida')
    v, f = np.array(vertices), np.array(faces)
    if not np.isfinite(v).all(): raise ValueError('Coordenadas no finitas')
    cross = np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    good = np.linalg.norm(cross, axis=1)>1e-12
    f,cross,ni = f[good],cross[good],np.array(normal_ids)[good]
    if not len(f): raise ValueError('Todas las caras son degeneradas')
    accum=np.zeros_like(v)
    for i in range(3): np.add.at(accum,f[:,i],cross)
    cn=normalize(accum)[f]
    if normals:
        supplied=np.array(normals)
        if not np.isfinite(supplied).all(): raise ValueError('Normales no finitas')
        mask=ni>=0
        cn[mask]=normalize(supplied)[ni[mask]]
    return Mesh(v,f,cn)
