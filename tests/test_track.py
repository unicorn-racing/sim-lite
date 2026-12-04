"""Tracks: map_server maps become walls that cover exactly the occupied cells; built-in tracks load."""
import math

import numpy as np
import pytest
import yaml
from PIL import Image

from sim_lite.world import Track, build_mjcf, builtin
from sim_lite.world.track import occupied_rectangles


def test_rectangles_cover_grid_exactly():
    rng = np.random.default_rng(0)
    occ = rng.random((60, 80)) < 0.3
    occ[10:30, 5:9] = True
    cover = np.zeros(occ.shape, int)
    for r0, c0, r1, c1 in occupied_rectangles(occ):
        cover[r0:r1, c0:c1] += 1
    assert np.array_equal(cover, occ.astype(int))            # every occupied cell once, nothing else


def test_map_yaml_cell_position(tmp_path):
    img = np.full((20, 30), 254, np.uint8)                   # free
    img[2, 7] = 0                                            # one occupied cell: row 2 from the TOP, column 7
    Image.fromarray(img).save(tmp_path / "m.png")
    (tmp_path / "m.yaml").write_text(yaml.safe_dump({"image": "m.png", "resolution": 0.1, "origin": [-1.0, 2.0, 0.0],
                                                       "negate": 0, "occupied_thresh": 0.65, "free_thresh": 0.196}))
    t = Track.from_map_yaml(str(tmp_path / "m.yaml"))
    assert len(t.boxes) == 1
    cx, cy, hx, hy, yaw = t.boxes[0]
    assert cx == pytest.approx(-1.0 + 7.5 * 0.1)
    assert cy == pytest.approx(2.0 + (20 - 2 - 0.5) * 0.1)  # row 2 from the top = row 17 from the bottom
    assert (hx, hy, yaw) == pytest.approx((0.05, 0.05, 0.0))


@pytest.mark.parametrize("name", ["f", "hall_oval_v1"])
def test_builtin_tracks(name):
    import mujoco
    t = builtin(name)
    assert t.centerline is not None and len(t.centerline) > 50
    m = mujoco.MjModel.from_xml_string(build_mjcf(t, 2))
    assert m.ngeom == 1 + len(t.boxes) + len(t.capsules) + 2


def test_centerline_is_clear_of_walls():
    t = builtin("f")
    occ, res, (ox, oy, _) = t.occupancy, t.resolution, t.origin
    c = ((t.centerline[:, 0] - ox) / res).astype(int)
    r = ((t.centerline[:, 1] - oy) / res).astype(int)
    assert not occ[r, c].any()


def test_duct_track_lane_width():
    t = builtin("hall_oval_v1")
    # start on the centre line of the right straight: ducts 0.9 m + radius away on both sides
    x, y, yaw = t.start_pose
    assert (x, y, yaw) == pytest.approx((4.5, 0.0, math.pi / 2))
    d = np.abs(t.capsules[:, 0] - x)[np.abs(t.capsules[:, 1] - y) < 0.5]
    assert np.sort(d)[:2] == pytest.approx([1.1, 1.1], abs=1e-6)
