"""tools/convert_hall.py on a small USD scene made here (needs usd-core; skipped without it)."""
import json
import os
import sys

import numpy as np
import pytest

pxr = pytest.importorskip("pxr")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from convert_hall import convert  # noqa: E402


def make_stage(root):
    from PIL import Image
    from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade
    os.makedirs(os.path.join(root, "hall_x", "textures"))
    Image.fromarray(np.full((4, 4, 3), 200, np.uint8)).save(os.path.join(root, "hall_x", "textures", "floor.png"))
    st = Usd.Stage.CreateNew(os.path.join(root, "hall_x", "hall_x_flat.usda"))
    UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(st, 1.0)
    UsdGeom.Xform.Define(st, "/root")
    x = UsdGeom.Xform.Define(st, "/root/visual/floor"); x.AddTranslateOp().Set(Gf.Vec3d(1.0, 2.0, 0.0))
    m = UsdGeom.Mesh.Define(st, "/root/visual/floor/mesh")
    m.CreatePointsAttr([(0, 0, 0), (2, 0, 0), (2, 1, 0), (0, 1, 0)])
    m.CreateFaceVertexCountsAttr([4]); m.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
    UsdGeom.PrimvarsAPI(m).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.faceVarying).Set(
        [(0, 0), (1, 0), (1, 1), (0, 1)])
    c = UsdGeom.Mesh.Define(st, "/root/collision/floor_col/mesh")
    c.CreatePointsAttr([(0, 0, 0), (1, 0, 0), (0, 1, 0)]); c.CreateFaceVertexCountsAttr([3]); c.CreateFaceVertexIndicesAttr([0, 1, 2])
    mat = UsdShade.Material.Define(st, "/root/_materials/floor")
    sh = UsdShade.Shader.Define(st, "/root/_materials/floor/pbr"); sh.CreateIdAttr("UsdPreviewSurface")
    tx = UsdShade.Shader.Define(st, "/root/_materials/floor/tex"); tx.CreateIdAttr("UsdUVTexture")
    tx.CreateInput("file", Sdf.ValueTypeNames.Asset).Set("textures/floor.png")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(tx.ConnectableAPI(), "rgb")
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(mat)
    st.GetRootLayer().Save()


def test_convert_small_scene(tmp_path):
    make_stage(str(tmp_path / "assets"))
    out = convert(str(tmp_path / "assets"), "hall_x", str(tmp_path / "out"))
    meta = json.load(open(os.path.join(out, "hall.json")))
    assert [m["material"] for m in meta["meshes"]] == ["materials_floor"]          # the collision proxy is skipped
    assert meta["materials"]["materials_floor"]["texture"] == "textures/floor.png"
    lines = open(os.path.join(out, "meshes", "materials_floor.obj")).read().split("\n")
    v = np.array([[float(t) for t in ln.split()[1:]] for ln in lines if ln.startswith("v ")])
    assert v.shape == (6, 3)                                                        # one quad -> two triangles (single-sided)
    assert v.min(axis=0) == pytest.approx([1, 2, 0]) and v.max(axis=0) == pytest.approx([3, 3, 0])   # translated


def test_double_sided_gets_both_windings(tmp_path):
    from pxr import Usd, UsdGeom
    make_stage(str(tmp_path / "assets"))
    st = Usd.Stage.Open(str(tmp_path / "assets" / "hall_x" / "hall_x_flat.usda"))
    UsdGeom.Mesh(st.GetPrimAtPath("/root/visual/floor/mesh")).CreateDoubleSidedAttr(True)
    st.GetRootLayer().Save()
    out = convert(str(tmp_path / "assets"), "hall_x", str(tmp_path / "out"))
    lines = open(os.path.join(out, "meshes", "materials_floor.obj")).read().split("\n")
    v = np.array([[float(t) for t in ln.split()[1:]] for ln in lines if ln.startswith("v ")]).reshape(-1, 3, 3)
    assert len(v) == 4                                                              # two triangles, each in both windings
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])[:, 2]
    assert (n > 0).sum() == 2 and (n < 0).sum() == 2
