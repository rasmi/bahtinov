"""Check that the committed CAD files are what build.py makes from the config.

    uv run generator/build.py configs/stowaway92.toml
    uv run generator/tools/check_outputs.py

Compares the files just built in output/ with the ones in the last commit, and
fails if a dimension moved: someone changed the config or the generator without
committing the rebuilt files. Timestamps and rounding noise are ignored.
cap_print.step is not compared; it is the same solid as cap_print.stl.
"""

import io
import json
import re
import subprocess
import sys
from pathlib import Path

import ezdxf
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOL = 2e-3  # mm (and degrees, and relative for areas and volumes)


def stl(data: bytes) -> np.ndarray:
    """Bounding box (mm), then surface area and volume as equivalent lengths (mm)."""
    tri = np.frombuffer(data, offset=84, dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    v = tri["v"].astype(float)
    a, b, c = v[:, 0], v[:, 1], v[:, 2]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2
    volume = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6
    pts = v.reshape(-1, 3)
    return np.concatenate([pts.min(axis=0), pts.max(axis=0), [area ** (1 / 2), volume ** (1 / 3)]])


def dxf(data: bytes) -> np.ndarray:
    """Layer and geometry of every entity."""
    doc = ezdxf.read(io.StringIO(data.decode()))
    layers = {"GRATING": 0, "REFERENCE": 1}
    rows = []
    for e in doc.modelspace():
        d, kind = e.dxf, e.dxftype()
        if kind == "LINE":
            row = [0, *d.start, *d.end]
        elif kind == "ARC":
            row = [1, *d.center, d.radius, d.start_angle, d.end_angle]
        elif kind == "CIRCLE":
            row = [2, *d.center, d.radius, 0, 0]
        else:
            raise SystemExit(f"check_outputs.py cannot compare DXF {kind} entities yet")
        rows.append([layers[d.layer], *row])
    return np.array(rows, dtype=float)


def svg(data: bytes) -> np.ndarray:
    return np.array(re.findall(r"-?\d+\.\d+", data.decode()), dtype=float)


def summary(data: bytes) -> dict:
    return json.loads(data)


def same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (str, bool)) or isinstance(b, (str, bool)):
        return a == b
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and np.allclose(a, b, rtol=1e-6, atol=TOL)


READERS = {".stl": stl, ".dxf": dxf, ".svg": svg, ".json": summary}


def main() -> int:
    stale = []
    for path in sorted((ROOT / "output").glob("*/*")):
        read = READERS.get(path.suffix)
        if read is None:
            continue
        name = path.relative_to(ROOT).as_posix()
        old = subprocess.run(["git", "show", f"HEAD:{name}"], cwd=ROOT, capture_output=True)
        ok = old.returncode == 0 and same(read(old.stdout), read(path.read_bytes()))
        print(f"{'ok     ' if ok else 'CHANGED'} {name}")
        if not ok:
            stale.append(name)
    if stale:
        print("\nThe committed files are out of date. Run build.py and commit output/.")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
