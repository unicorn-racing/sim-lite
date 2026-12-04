"""MuJoCo model of a track with cars: walls, floor, and one box per car.

MuJoCo is used for geometry only: ray casting (lidar), contacts (walls, other cars) and, later, rendering. The cars are
moved by the single-track model; each car body has a free joint whose pose sim-lite writes before every query, and
MuJoCo never integrates anything.

Geom groups: 0 walls, 1 cars, 2 hall, 3 floor (rays skip the floor). Contacts: car-wall and car-car only.
"""
from __future__ import annotations

import math

from .track import Track

CAR_LENGTH = 0.58
CAR_WIDTH = 0.2032
CAR_HEIGHT = 0.15
CAR_REAR_OVERHANG = 0.12
"""The car box: length, width (f1tenth_gym values in the params file), height above the floor, and how far it reaches
behind the rear axle (the box spans -0.12 ... +0.46 m from base_link)."""


def _f(v: float) -> str:
    return f"{float(v):.10g}"


def build_mjcf(track: Track, num_cars: int = 1, hall=None, camera=None) -> str:
    """MJCF xml of the track and ``num_cars`` cars (bodies ``car0``, ``car1``, ...).

    ``hall``: a :class:`~sim_lite.world.hall.Hall` to put around the track; ``camera``: a
    :class:`~sim_lite.sensors.CameraSpec` to mount on every car (cameras ``car0_cam``, ...).
    """
    lines = ['<mujoco model="sim-lite">',
             '  <compiler angle="radian"/>',
             '  <option gravity="0 0 0"/>',
             '  <visual><global offwidth="1280" offheight="720"/></visual>',
             '  <asset>',
             '    <texture name="sky" type="skybox" builtin="gradient" rgb1=".75 .82 .9" rgb2=".35 .4 .45" width="256" height="256"/>',
             '    <texture name="grid" type="2d" builtin="checker" rgb1=".55 .55 .55" rgb2=".5 .5 .5" width="512" height="512"/>',
             '    <material name="floor" texture="grid" texrepeat="1 1" texuniform="true"/>',
             '    <material name="wall" rgba=".85 .85 .88 1"/>',
             '    <material name="duct" rgba=".95 .78 .1 1"/>',
             '    <material name="car" rgba=".1 .3 .9 1"/>']
    if hall is not None:
        lines += hall.mjcf_assets()
    lines += ['  </asset>',
              '  <worldbody>',
              '    <light name="sun" directional="true" pos="0 0 10" dir="0.2 0.3 -1" diffuse=".7 .7 .7" castshadow="false"/>']
    xmin, ymin, xmax, ymax = track.bounds(2.0)
    cx, cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    if hall is None:                                       # the hall has its own floor
        lines.append(f'    <geom name="floor" type="plane" pos="{_f(cx)} {_f(cy)} 0" size="{_f(0.5 * (xmax - xmin))} {_f(0.5 * (ymax - ymin))} 0.1" '
                     'material="floor" group="3" contype="0" conaffinity="0"/>')
    else:
        lines += hall.mjcf_body()
    h = 0.5 * track.wall_height
    for i, (bx, by, hx, hy, yaw) in enumerate(track.boxes):
        lines.append(f'    <geom name="wall{i}" type="box" pos="{_f(bx)} {_f(by)} {_f(h)}" size="{_f(hx)} {_f(hy)} {_f(h)}" '
                     f'euler="0 0 {_f(yaw)}" material="wall" group="0" contype="1" conaffinity="0"/>')
    for i, (x0, y0, x1, y1, r) in enumerate(track.capsules):
        lines.append(f'    <geom name="duct{i}" type="capsule" fromto="{_f(x0)} {_f(y0)} {_f(r)} {_f(x1)} {_f(y1)} {_f(r)}" size="{_f(r)}" '
                     'material="duct" group="0" contype="1" conaffinity="0"/>')
    half_l = 0.5 * CAR_LENGTH
    off = half_l - CAR_REAR_OVERHANG                       # box centre ahead of base_link
    for k in range(num_cars):
        lines += [f'    <body name="car{k}" pos="0 0 0">',
                  '      <freejoint/>',
                  f'      <geom name="car{k}" type="box" pos="{_f(off)} 0 {_f(0.5 * CAR_HEIGHT)}" '
                  f'size="{_f(half_l)} {_f(0.5 * CAR_WIDTH)} {_f(0.5 * CAR_HEIGHT)}" material="car" group="1" contype="2" conaffinity="3" mass="1"/>']
        if camera is not None:
            mx, my, mz = camera.mount
            lines.append(f'      <camera name="car{k}_cam" pos="{_f(mx)} {_f(my)} {_f(mz)}" xyaxes="0 -1 0 0 0 1" fovy="{_f(math.degrees(camera.vfov))}"/>')
        lines.append('    </body>')
    lines += ['  </worldbody>', '</mujoco>']
    return "\n".join(lines)


def yaw_quat(yaw: float) -> tuple[float, float, float, float]:
    """(w, x, y, z) of a rotation about z."""
    return math.cos(0.5 * yaw), 0.0, 0.0, math.sin(0.5 * yaw)
