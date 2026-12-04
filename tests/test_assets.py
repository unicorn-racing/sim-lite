"""Hall release archive: reproducible packing, sha256 check, safe unpacking, then the hall loads."""
import io
import json
import os
import sys
import tarfile

import pytest

from sim_lite.assets import HALLS, install_archive, sha256_of
from sim_lite.cli import main as cli_main
from sim_lite.world import Hall

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from pack_hall import pack  # noqa: E402


def make_hall(root, name="hall_t"):
    d = os.path.join(root, name)
    os.makedirs(os.path.join(d, "meshes"))
    with open(os.path.join(d, "meshes", "w.obj"), "w") as f:
        f.write("v 3 -1 0\nv 3 1 0\nv 3 1 1\nvt 0 0\nvt 1 0\nvt 1 1\nf 1/1 3/3 2/2\n")
    with open(os.path.join(d, "hall.json"), "w") as f:
        json.dump({"name": name, "materials": {"w": {"rgba": [1, 1, 1, 1], "texture": None}},
                   "meshes": [{"file": "meshes/w.obj", "material": "w", "triangles": 1}]}, f)
    return d


def test_pack_is_reproducible_and_installs(tmp_path):
    make_hall(str(tmp_path / "src"))
    a, da = pack(str(tmp_path / "src"), "hall_t", "1", str(tmp_path / "out_a"))
    os.utime(os.path.join(tmp_path, "src", "hall_t", "hall.json"), (1, 1))      # a different mtime changes nothing
    b, db = pack(str(tmp_path / "src"), "hall_t", "1", str(tmp_path / "out_b"))
    assert da == db == sha256_of(a)
    d = install_archive(a, "hall_t", da, str(tmp_path / "assets"))
    h = Hall.load("hall_t", path=d)
    assert h.meta["meshes"][0]["triangles"] == 1


def test_wrong_sha256_installs_nothing(tmp_path):
    make_hall(str(tmp_path / "src"))
    a, _ = pack(str(tmp_path / "src"), "hall_t", "1", str(tmp_path / "out"))
    with pytest.raises(ValueError, match="sha256"):
        install_archive(a, "hall_t", "0" * 64, str(tmp_path / "assets"))
    assert not os.path.exists(tmp_path / "assets" / "hall_t")


def test_unsafe_archive_is_refused(tmp_path):
    p = tmp_path / "bad.tar.gz"
    with tarfile.open(p, "w:gz") as tar:
        data = b"x"
        ti = tarfile.TarInfo("hall_t/../../escape.txt"); ti.size = len(data)
        tar.addfile(ti, io.BytesIO(data))
    with pytest.raises(ValueError, match="unexpected entry"):
        install_archive(str(p), "hall_t", None, str(tmp_path / "assets"))
    assert not (tmp_path / "escape.txt").exists()


def test_cli_fetch_from_file_checks_the_pinned_sha(tmp_path, monkeypatch):
    make_hall(str(tmp_path / "src"), "hall_v2")
    a, digest = pack(str(tmp_path / "src"), "hall_v2", "1", str(tmp_path / "out"))
    with pytest.raises(ValueError, match="sha256"):              # not the released archive
        cli_main(["fetch-hall", "--file", a, "--dest", str(tmp_path / "assets")])
    monkeypatch.setitem(HALLS["hall_v2"], "sha256", digest)
    cli_main(["fetch-hall", "--file", a, "--dest", str(tmp_path / "assets")])
    assert os.path.isfile(tmp_path / "assets" / "hall_v2" / "hall.json")


def test_released_archive_matches_the_pin():
    """If this machine has the release archive in dist/, it is the one pinned in sim_lite/assets.py."""
    p = os.path.join(os.path.dirname(__file__), "..", "dist", HALLS["hall_v2"]["file"])
    if not os.path.isfile(p):
        pytest.skip("no dist/ archive here")
    assert sha256_of(p) == HALLS["hall_v2"]["sha256"]
