"""Camera on the car, rendered by MuJoCo (OpenGL).

Rendering needs an OpenGL context: on a Linux machine without a display set ``MUJOCO_GL=egl`` (GPU) or ``MUJOCO_GL=osmesa``
(software) before importing mujoco or sim_lite; on macOS and on a desktop the default works.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class CameraSpec:
    name: str
    width: int = 640
    height: int = 480
    rate_hz: float = 25.0
    focal_length_mm: float = 5.0
    horizontal_aperture_mm: float = 20.955
    near: float = 0.01                 # m (sim-isaac 0.05 clips the floor at the bottom of the 115 deg view)
    far: float = 100.0
    mount: tuple[float, float, float] = (0.316, 0.0, 0.051)      # (x, y, z) from base_link [m], looking forward

    @property
    def hfov(self) -> float:
        return 2.0 * math.atan(0.5 * self.horizontal_aperture_mm / self.focal_length_mm)

    @property
    def vfov(self) -> float:
        return 2.0 * math.atan(0.5 * self.horizontal_aperture_mm * self.height / self.width / self.focal_length_mm)

    def intrinsics(self) -> tuple[float, float, float, float]:
        """(fx, fy, cx, cy) in pixels (square pixels, centred principal point)."""
        f = self.width * self.focal_length_mm / self.horizontal_aperture_mm
        return f, f, 0.5 * self.width, 0.5 * self.height

    def with_(self, **kw) -> "CameraSpec":
        return replace(self, **kw)


FRONT = CameraSpec("front")
"""The car's front camera as sim-isaac's UNICORN_5 sets it: 640 x 480, 25 Hz, focal length 5 mm on a 20.955 mm horizontal
aperture (about 129 deg horizontal, 115 deg vertical field of view), at (0.316, 0, 0.051) from base_link."""

CAMERAS = {"front": FRONT}
