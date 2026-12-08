import numpy as np
from viewer.mesh import normalize
from viewer.transforms.object_space import object_space
from viewer.transforms.world_space import model_matrix,world_space,normal_matrix
from viewer.transforms.camera_space import view_matrix,camera_space
from viewer.transforms.clip_space import projection_matrix,clip_space,clip_polygon,PLANES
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
        self.backend,self.lib=native_backend.choose(backend, custom=self.base != tuple(BASE))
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
        flat=None
        if mode=='Lambert':
            face_normals=normalize(np.cross(positions[:,1]-positions[:,0],positions[:,2]-positions[:,0]))
            flat=lambert.shade(positions.mean(axis=1),face_normals,self.base)
        colors=gouraud.vertex_colors(positions,normals,self.base) if mode=='Gouraud' else np.zeros_like(normals)
        attrs=np.concatenate((clip[self.mesh.faces],positions,normals,colors),axis=2)
        depth=np.full((self.height,self.width),np.inf) if self.lib is None else None
        # Classify every triangle at once; clip only triangles crossing a plane.
        distances=attrs[:,:,:4] @ PLANES.T
        inside=np.all(distances>=0,axis=(1,2))
        outside=np.any(np.all(distances<0,axis=1),axis=1)
        # Fast path for fully classified meshes. Boolean indexing preserves the
        # input order (important for equal-depth fragments) and avoids per-face
        # Python allocation when no triangle crosses a clipping plane.
        if self.lib is not None and np.all(inside | outside):
            selected = attrs[inside]
            selected_flat = flat[inside] if flat is not None else np.zeros((len(selected), 3))
            native_backend.render(self.lib,self.width,self.height,mode,selected,selected_flat,buffer,self.base)
            return buffer
        triangles,flats=[],[]
        # No se descartan caras posteriores; Z-buffer resuelve visibilidad.
        for i,face in enumerate(attrs):
            if outside[i]: continue
            poly=face if inside[i] else clip_polygon(face)
            if len(poly)<3: continue
            for j in range(1,len(poly)-1):
                tri=poly[[0,j,j+1]]
                if self.lib is None:
                    triangle(buffer,depth,tri,mode,flat[i] if flat is not None else None,self.base)
                else:
                    triangles.append(tri); flats.append(flat[i] if flat is not None else (0.,0.,0.))
        if self.lib is not None and mode != "Wireframe":
            native_backend.render(self.lib,self.width,self.height,mode,triangles,flats,buffer,self.base)
        return buffer
