"""Convert the car from sim-assets (USD) into the meshes sim-lite draws (OBJ, decimated) with its wheels as parts.

    pip install usd-core fast-simplification
    python tools/convert_car.py <sim-assets checkout> [--car UNICORN_5] [--triangles 40000] [--out DIR]

Writes ``DIR/car_<car>/`` (default DIR: ``$SIM_LITE_ASSETS`` or ``~/.local/share/sim-lite``):

* ``meshes/body_<material>.obj``: the chassis and everything on it, merged per material;
* ``meshes/<fl|fr|rl|rr>_wheel.obj``: each wheel, relative to its centre (so sim-lite can steer and spin it);
* ``car.json``: parts, wheel centres, materials (colour), outline, and where it came from.

Frame: sim-lite's car frame, x forward, y left, z up, origin on the floor under the rear-axle centre (``base_link`` is
``WHEEL_RADIUS`` above it). The USD's base_link is moved with sim-isaac's UNICORN_5 constants below. Meshes are welded
and decimated to about ``--triangles`` in total (the CAD of the NUC, camera and lidar alone has ~500k), colours only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess

import numpy as np

# sim-isaac unicorn_sim/vehicles/UNICORN_5.py (c2caa53)
REAR_AXLE_X, AXLE_Z, WHEEL_RADIUS = -0.166, -0.036, 0.0525
WHEELS = ("fl_wheel", "fr_wheel", "rl_wheel", "rr_wheel")


def default_out() -> str:
    return os.environ.get("SIM_LITE_ASSETS") or os.path.join(os.path.expanduser("~"), ".local", "share", "sim-lite")


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_")


def _shader_inputs(mat, UsdShade) -> dict:
    """Inputs of the material's surface shader: UsdPreviewSurface or Omniverse's OmniPBR (MDL)."""
    if not mat:
        return {}
    for out in mat.GetOutputs():
        if out.GetBaseName().split(":")[-1] != "surface":
            continue
        src = out.GetConnectedSource()
        if src:
            sh = UsdShade.Shader(src[0])
            return {i.GetBaseName(): i.Get() for i in sh.GetInputs() if not i.GetConnectedSource()}
    return {}


def material_of(mat, UsdShade, fallback=(0.3, 0.3, 0.3)):
    """(key, rgb, metallic, roughness); the key is the colour, so equal colours merge."""
    ins = _shader_inputs(mat, UsdShade)
    rgb = ins.get("diffuse_color_constant", ins.get("diffuseColor"))
    rgb = [float(v) for v in rgb] if rgb is not None else list(fallback)
    metal = float(ins.get("metallic_constant", ins.get("metallic", 0.0)) or 0.0)
    rough = float(ins.get("reflection_roughness_constant", ins.get("roughness", 0.5)) or 0.5)
    key = "c" + "".join(f"{int(round(255 * min(max(v, 0.0), 1.0))):02x}" for v in rgb) + f"_m{int(round(10 * metal))}"
    return key, rgb, metal, rough


def _weld(v, f, tol=1e-6):
    q = np.round(v / tol).astype(np.int64)
    _, idx, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    f2 = inv.reshape(-1)[f]
    keep = (f2[:, 0] != f2[:, 1]) & (f2[:, 1] != f2[:, 2]) & (f2[:, 0] != f2[:, 2])
    return v[idx], f2[keep]


def _decimate(v, f, target):
    if len(f) <= target:
        return v, f
    import fast_simplification
    v2, f2 = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=1.0 - target / len(f))
    return np.asarray(v2, np.float64), np.asarray(f2, np.int64)


def _write_obj(path, v, f):
    with open(path, "w") as fh:
        fh.write("".join(f"v {a:.5f} {b:.5f} {c:.5f}\n" for a, b, c in v))
        fh.write("".join(f"f {a + 1} {b + 1} {c + 1}\n" for a, b, c in f))


def convert(assets: str, car: str, out: str, triangles: int = 40000) -> str:
    from pxr import Usd, UsdGeom, UsdShade

    usd = os.path.join(assets, "car", "vehicles", "UNICORN", f"{car}.usd")
    stage = Usd.Stage.Open(usd)
    mpu = UsdGeom.GetStageMetersPerUnit(stage)
    cache = UsdGeom.XformCache(Usd.TimeCode.Default())
    groups: dict[tuple[str, str], dict] = {}
    for prim in Usd.PrimRange(stage.GetPseudoRoot(), Usd.TraverseInstanceProxies(Usd.PrimDefaultPredicate)):
        if not prim.IsA(UsdGeom.Mesh):
            continue
        img = UsdGeom.Imageable(prim)
        if img.ComputeVisibility() == UsdGeom.Tokens.invisible or img.ComputePurpose() in (UsdGeom.Tokens.guide, UsdGeom.Tokens.proxy):
            continue
        mesh = UsdGeom.Mesh(prim)
        pts = np.asarray(mesh.GetPointsAttr().Get() or [], np.float64)
        counts = np.asarray(mesh.GetFaceVertexCountsAttr().Get() or [], np.int64)
        idx = np.asarray(mesh.GetFaceVertexIndicesAttr().Get() or [], np.int64)
        if not len(pts) or not len(counts):
            continue
        M = np.asarray(cache.GetLocalToWorldTransform(prim), np.float64)
        wp = (pts @ M[:3, :3] + M[3, :3]) * mpu
        wp = wp - np.array([REAR_AXLE_X, 0.0, AXLE_Z]) + np.array([0.0, 0.0, WHEEL_RADIUS])   # -> sim-lite car frame
        # material per face: GeomSubsets (family materialBind) override the mesh's own binding
        bind = UsdShade.MaterialBindingAPI(prim)
        face_mat = [bind.ComputeBoundMaterial()[0]] * len(counts)
        for sub in UsdGeom.Subset.GetAllGeomSubsets(mesh):
            m = UsdShade.MaterialBindingAPI(sub.GetPrim()).ComputeBoundMaterial()[0]
            if m:
                for fi in sub.GetIndicesAttr().Get() or []:
                    face_mat[int(fi)] = m
        flip = mesh.GetOrientationAttr().Get() == UsdGeom.Tokens.leftHanded
        link = str(prim.GetPath()).split("/")[2]
        part = link if link in WHEELS else "body"
        cache_m = {}
        start = 0
        for fi, c in enumerate(counts):
            m = face_mat[fi]
            mk = str(m.GetPath()) if m else ""
            if mk not in cache_m:
                cache_m[mk] = material_of(m, UsdShade)
            key, rgb, metal, rough = cache_m[mk]
            g = groups.setdefault((part, key), {"v": [], "f": [], "rgb": rgb, "metal": metal, "rough": rough})
            for k in range(1, c - 1):
                t = (idx[start], idx[start + k + 1], idx[start + k]) if flip else (idx[start], idx[start + k], idx[start + k + 1])
                g["f"].append([len(g["v"]) + 0, len(g["v"]) + 1, len(g["v"]) + 2])
                g["v"].extend(wp[list(t)])
            start += c
    total = sum(len(g["f"]) for g in groups.values())
    dst = os.path.join(out, f"car_{car.lower()}")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(os.path.join(dst, "meshes"))
    meta = {"name": car, "frame": "x forward, y left, z up; origin on the floor under the rear-axle centre",
            "wheel_radius": WHEEL_RADIUS,
            "source": {"repo": "unicorn-racing/sim-assets", "file": f"car/vehicles/UNICORN/{car}.usd",
                       "commit": subprocess.run(["git", "-C", assets, "rev-parse", "--short", "HEAD"], capture_output=True,
                                                text=True).stdout.strip() or "unknown",
                       "sha256": hashlib.sha256(open(usd, "rb").read()).hexdigest(), "triangles_in": int(total)},
            "materials": {}, "parts": []}
    allv = []
    for (part, key), g in sorted(groups.items()):
        v, f = _weld(np.asarray(g["v"], np.float64), np.asarray(g["f"], np.int64))
        f = f[np.argsort(f[:, 0], kind="stable")]
        target = len(f) if part in WHEELS else max(300, int(round(len(f) * triangles / total)))
        v, f = _decimate(v, f, target)
        centre = [0.0, 0.0, 0.0]
        if part in WHEELS:
            c = 0.5 * (v.min(0) + v.max(0))
            centre = [float(c[0]), float(c[1]), WHEEL_RADIUS]
            v = v - np.array(centre)
        name = f"{part}_{key}"
        _write_obj(os.path.join(dst, "meshes", f"{name}.obj"), v, f)
        meta["materials"][key] = {"rgba": g["rgb"] + [1.0], "metallic": g["metal"], "roughness": g["rough"]}
        meta["parts"].append({"part": part, "file": f"meshes/{name}.obj", "material": key, "centre": centre, "triangles": int(len(f))})
        allv.append(v + np.array(centre))
    allv = np.concatenate(allv)
    meta["outline"] = {"min": allv.min(0).round(4).tolist(), "max": allv.max(0).round(4).tolist()}
    with open(os.path.join(dst, "car.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    print(f"{car}: {total} triangles -> {sum(p['triangles'] for p in meta['parts'])} in {len(meta['parts'])} parts -> {dst}")
    print("outline", meta["outline"])
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("assets")
    ap.add_argument("--car", default="UNICORN_5")
    ap.add_argument("--triangles", type=int, default=40000)
    ap.add_argument("--out", default=default_out())
    a = ap.parse_args()
    convert(a.assets, a.car, a.out, a.triangles)


if __name__ == "__main__":
    main()
