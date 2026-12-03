from pathlib import Path
import numpy as np
import pytest
from viewer.orbit import sphere, arcball
from viewer.renderer import Renderer
from viewer.mesh import load_obj
from viewer.transforms.world_space import model_matrix
from viewer.lighting.common import BASE


def test_trackball_follows_screen_and_reverses():
    a = sphere(100, 100, 100, 100, 100)
    b = sphere(145, 75, 100, 100, 100)
    r = arcball(a,b)
    assert np.allclose(r[:3,:3]@a,b)
    assert b[0]>0 and b[1]>0
    assert np.allclose(r[:3,:3].T@r[:3,:3],np.eye(3))
    assert np.isclose(np.linalg.det(r[:3,:3]),1)
    assert np.allclose(arcball(b,a)@r,np.eye(4))


def test_matrix_orientation_and_material():
    mesh=load_obj(Path(__file__).parents[1]/'assets/bottle.obj')
    r=Renderer(mesh,100,100)
    custom=Renderer(mesh,100,100,'reference',(1.,.15,.05))
    angles=(15,25,10)
    for mode in ('Lambert','Gouraud','Phong','Blinn-Phong'):
        blue=r.render(angles,mode)
        red=custom.render(model_matrix(angles),mode)
        assert np.array_equal(blue,r.render(model_matrix(angles),mode))
        mask=np.any(blue!=[18,25,36],axis=2)
        assert np.array_equal(mask,np.any(red!=[18,25,36],axis=2))
        assert red[mask,0].mean()>blue[mask,0].mean()
    assert np.array_equal(r.render(angles,'Wireframe'),custom.render(angles,'Wireframe'))
    assert r.base==tuple(BASE)
    auto=Renderer(mesh,100,100,'auto',(1,0,0))
    assert auto.backend in ('reference','native','cuda')
    assert np.allclose(auto.render(angles,'Phong'),Renderer(mesh,100,100,'reference',(1,0,0)).render(angles,'Phong'),atol=1)
    with pytest.raises(ValueError):Renderer(mesh,100,100,base=(1,0,2))
