"""Make the reference trajectories for tests/test_equivalence.py with the sim-isaac numpy model.

    python tools/make_reference.py --sim-isaac <path to a sim-isaac checkout> [--out tests/data/reference_sim_isaac.npz]

Runs sim-isaac's `unicorn_sim/sim/single_track_model.py` with its own `unicorn_sim/params/vehicle_params_v2.yaml` on the
command sequences of `cases()` and saves commands and states. Only the sim-isaac commit and file hashes are stored.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tests.reference_cases import KEYS, cases, rollout  # noqa: E402


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim-isaac", required=True)
    ap.add_argument("--commit", default=None, help="sim-isaac commit to record (default: HEAD of the checkout)")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "reference_sim_isaac.npz"))
    a = ap.parse_args()
    model_py = os.path.join(a.sim_isaac, "unicorn_sim", "sim", "single_track_model.py")
    params = os.path.join(a.sim_isaac, "unicorn_sim", "params", "vehicle_params_v2.yaml")
    spec = importlib.util.spec_from_file_location("sim_isaac_single_track_model", model_py)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    commit = a.commit or subprocess.run(["git", "-C", a.sim_isaac, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    out = {"meta_commit": np.array(commit), "meta_model_sha256": np.array(sha256(model_py)),
           "meta_params_sha256": np.array(sha256(params)), "meta_keys": np.array(KEYS)}
    names = []
    for name, c in cases().items():
        car = mod.SingleTrackModel(params, condition=c["condition"])
        out[f"{name}/cmd"] = c["cmd"]
        out[f"{name}/states"] = rollout(car, c)
        names.append(name)
    out["meta_cases"] = np.array(names)
    np.savez_compressed(a.out, **out)
    print(f"{len(names)} cases from sim-isaac {commit} -> {os.path.relpath(a.out)}")


if __name__ == "__main__":
    main()
