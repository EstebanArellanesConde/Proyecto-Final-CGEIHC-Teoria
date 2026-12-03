import unittest
from pathlib import Path
import tempfile
import numpy as np
from viewer.mesh import load_obj
from viewer.renderer import Renderer,MODES
from viewer.transforms.object_space import object_space
from viewer.transforms.world_space import model_matrix,world_space
from viewer.transforms.camera_space import view_matrix,camera_space
from viewer.transforms.clip_space import projection_matrix,clip_space,clip_polygon,PLANES
from viewer.transforms.viewport import viewport
from viewer.animation import pose,FRAME_COUNT,FPS,DURATION
from viewer.lighting import lambert,phong,blinn_phong
from viewer.rasterizer import triangle

ROOT=Path(__file__).resolve().parents[1]
class TestRenderer(unittest.TestCase):
    def test_obj(self):
        m=load_obj(ROOT/'assets/bottle.obj'); self.assertEqual(m.vertices.shape,(282,3)); self.assertEqual(m.faces.shape,(560,3))
        self.assertTrue(np.allclose(np.linalg.norm(m.normals,axis=2),1))
    def test_obj_quad_negative(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.obj'; p.write_text('v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nvn 0 0 1\nf -4//1 -3//1 -2//1 -1//1\n')
            m=load_obj(p); self.assertEqual(len(m.faces),2); self.assertTrue(np.allclose(m.normals,[0,0,1]))
    def test_model(self):
        np.testing.assert_allclose(world_space(np.array([[1,0,0,1]]),model_matrix((0,0,90))),[[0,1,0,1]],atol=1e-9)
        np.testing.assert_allclose(object_space(np.array([[0,0,0],[2,0,0]])),[[-1,0,0,1],[1,0,0,1]])
    def test_camera_and_projection(self):
        np.testing.assert_allclose(camera_space(np.array([[0,0,0,1]]),view_matrix()),[[0,0,-3.6,1]])
        p=clip_space(np.array([[0,0,-.1,1],[0,0,-30,1]]),projection_matrix())
        np.testing.assert_allclose(p[:,2]/p[:,3],[-1,1])
        np.testing.assert_allclose(viewport(np.array([[0,0,0,1]]),100,200),[[50,100,0]])
    def test_clipping(self):
        p=np.array([[-2,0,0,1,0],[0,1,0,1,1],[0,-1,0,1,1]],float)
        q=clip_polygon(p); self.assertEqual(len(q),4); self.assertTrue(np.all(q[:,:4]@PLANES.T>=-1e-10))
        self.assertEqual(len(clip_polygon(p+np.array([-5,0,0,0,0]))),0)
        self.assertTrue(np.allclose(q[q[:,0]==-1,4],.5))
    def test_depth(self):
        buf=np.zeros((16,16,3),np.uint8); dep=np.full((16,16),np.inf)
        t=np.zeros((3,13)); t[:,:4]=[[-.8,-.8,0,1],[.8,-.8,0,1],[0,.8,0,1]]
        triangle(buf,dep,t,'Lambert',np.array([1,0,0])); t[:,2]=.5
        triangle(buf,dep,t,'Lambert',np.array([0,1,0])); self.assertEqual(buf[8,8].tolist(),[255,0,0])
        t[:,2]=-.5; triangle(buf,dep,t,'Lambert',np.array([0,0,1])); self.assertEqual(buf[8,8].tolist(),[0,0,255])
    def test_lighting(self):
        for shader in (lambert,phong,blinn_phong):
            a=shader.shade(np.array([[0.,0.,0.]]),np.array([[0.,0.,1.]])); self.assertTrue(np.all((a>=0)&(a<=1)))
    def test_all_modes(self):
        r=Renderer(load_obj(ROOT/'assets/bottle.obj'),160,160); results=[]
        for mode in MODES:
            img=r.render((15,25,10),mode); self.assertEqual(img.shape,(160,160,3)); self.assertGreater(np.count_nonzero(np.any(img!=[18,25,36],axis=2)),200); results.append(img)
        for i in range(len(results)):
            for j in range(i): self.assertFalse(np.array_equal(results[i],results[j]))
    def test_animation(self):
        self.assertEqual(FRAME_COUNT,FPS*DURATION); self.assertEqual(FRAME_COUNT,120); self.assertEqual(pose(0),pose(120)); self.assertNotEqual(pose(0),pose(119))
        self.assertTrue(all(a>0 for a in pose(1)))
        np.testing.assert_allclose(model_matrix((360,720,360)),model_matrix(pose(0)),atol=1e-12)

if __name__=='__main__': unittest.main()
