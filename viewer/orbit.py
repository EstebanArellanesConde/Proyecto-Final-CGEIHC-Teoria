"""Screen-relative virtual trackball; no graphics dependencies."""
import math
import numpy as np


def sphere(x, y, cx, cy, radius):
    x, y = (x-cx)/max(radius, 1), (cy-y)/max(radius, 1)
    d = math.hypot(x, y)
    z = math.sqrt(1-d*d) if d < 2**-.5 else .5/max(d, 1e-12)
    v = np.array([x, y, z])
    return v / np.linalg.norm(v)


def arcball(a, b):
    """Rotation mapping unit vector a to b, in screen/world coordinates."""
    cross = np.cross(a,b)
    s = np.linalg.norm(cross)
    c = float(np.clip(np.dot(a,b),-1,1))
    if s < 1e-12:
        if c > 0: return np.eye(4)
        axis = np.eye(3)[np.argmin(np.abs(a))]
        cross = np.cross(a, axis); cross /= np.linalg.norm(cross)
        return axis_angle(cross, math.pi)
    return axis_angle(cross/s, math.atan2(s,c))


def axis_angle(axis, angle):
    x,y,z = axis
    k = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    r = np.eye(4)
    r[:3,:3] = np.eye(3) + math.sin(angle)*k + (1-math.cos(angle))*(k@k)
    return r


def euler_display(m):
    """Euler angles for display only (the interaction stores matrices)."""
    y = math.asin(float(np.clip(-m[2,0],-1,1)))
    if abs(math.cos(y)) > 1e-8:
        x,z = math.atan2(m[2,1],m[2,2]), math.atan2(m[1,0],m[0,0])
    else:
        x,z = math.atan2(-m[1,2],m[1,1]), 0.
    return np.degrees([x,y,z])
