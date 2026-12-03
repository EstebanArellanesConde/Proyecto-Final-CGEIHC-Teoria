import numpy as np
from viewer.mesh import normalize
from viewer.transforms.object_space import object_space
from viewer.transforms.world_space import model_matrix,world_space,normal_matrix
from viewer.transforms.camera_space import view_matrix,camera_space
from viewer.transforms.clip_space import projection_matrix,clip_space,clip_polygon
from viewer.lighting import lambert,gouraud
from viewer.lighting.common import BASE
from viewer.rasterizer import triangle,wire_mesh
from viewer import native_backend

MODES=('Wireframe','Lambert','Gouraud','Phong','Blinn-Phong')

class Renderer:
    def __init__(self,mesh,width=360,height=360,backend="reference",base=None):
        if width <= 0 or height <= 0: raise ValueError("Resolución inválida")
        self.base = tuple(float(x) for x in (BASE if base is None else base))
        if len(self.base) != 3 or not all(np.isfinite(x) and 0 <= x <= 1 for x in self.base):
            raise ValueError('Color RGB fuera de rango')
        if self.base != tuple(BASE) and backend not in ('reference', 'auto'):
            raise ValueError('Los colores personalizados requieren el backend Python')
        self.backend,self.lib=native_backend.choose('reference' if self.base != tuple(BASE) else backend)
        self.mesh=mesh; self.width=width; self.height=height
        self.local=object_space(mesh.vertices)
        self.view=view_matrix(); self.proj=projection_matrix(aspect=width/height)

    def render(self,angles=(0,0,0),mode='Phong',zoom=1.0):
        if mode not in MODES: raise ValueError('Modo desconocido')
        if not np.isfinite(zoom) or not 0.4 <= zoom <= 2.5:
            raise ValueError('Zoom fuera de rango')
        matrix = np.asarray(angles, dtype=float)
        if matrix.shape != (4,4):
            matrix = model_matrix(angles)
        world=world_space(self.local,matrix)
        camera=camera_space(world,self.view)
        projection=self.proj.copy()
        projection[:2,:2]*=zoom
        clip=clip_space(camera,projection)
        buffer=np.empty((self.height,self.width,3),np.uint8); buffer[:]=[18,25,36]
        if mode=='Wireframe':
            wire_mesh(buffer,clip,self.mesh.faces)
            return buffer
        positions=world[:,:3][self.mesh.faces]
        normals=normalize(self.mesh.normals@normal_matrix(matrix).T)
        face_normals=normalize(np.cross(positions[:,1]-positions[:,0],positions[:,2]-positions[:,0]))
        flat=lambert.shade(positions.mean(axis=1),face_normals,self.base) if mode=='Lambert' else None
        colors=gouraud.vertex_colors(positions,normals,self.base) if mode=='Gouraud' else np.zeros_like(normals)
        attrs=np.concatenate((clip[self.mesh.faces],positions,normals,colors),axis=2)
        depth=np.full((self.height,self.width),np.inf)
        triangles,flats=[],[]
        # No se descartan caras posteriores; Z-buffer resuelve visibilidad.
        for i,face in enumerate(attrs):
            poly=clip_polygon(face)
            if len(poly)<3: continue
            for j in range(1,len(poly)-1):
                tri=poly[[0,j,j+1]]
                if self.lib is None:
                    triangle(buffer,depth,tri,mode,flat[i] if flat is not None else None,self.base)
                else:
                    triangles.append(tri); flats.append(flat[i] if flat is not None else (0.,0.,0.))
        if self.lib is not None and mode != "Wireframe":
            native_backend.render(self.lib,self.width,self.height,mode,triangles,flats,buffer)
        return buffer
