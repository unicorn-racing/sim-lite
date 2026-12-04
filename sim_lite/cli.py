"""Command line: ``sim-lite fetch-hall``."""
from __future__ import annotations

import argparse

from .assets import CARS, HALLS, fetch_car, fetch_hall


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sim-lite")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch-hall", help="download the lab hall (checked by sha256) into ~/.local/share/sim-lite")
    f.add_argument("name", nargs="?", default="hall_v2", choices=sorted(HALLS))
    f.add_argument("--file", help="use a downloaded archive instead of the GitHub release")
    f.add_argument("--url", help="download from this URL instead of the GitHub release")
    f.add_argument("--dest", help="folder to unpack into (default $SIM_LITE_ASSETS or ~/.local/share/sim-lite)")
    c = sub.add_parser("fetch-car", help="download the car's meshes (checked by sha256) into ~/.local/share/sim-lite")
    c.add_argument("name", nargs="?", default="car_unicorn_5", choices=sorted(CARS))
    c.add_argument("--file"); c.add_argument("--url"); c.add_argument("--dest")
    a = ap.parse_args(argv)
    if a.cmd == "fetch-hall":
        print("installed", fetch_hall(a.name, file=a.file, url=a.url, dest_root=a.dest))
    elif a.cmd == "fetch-car":
        print("installed", fetch_car(a.name, file=a.file, url=a.url, dest_root=a.dest))


if __name__ == "__main__":
    main()
