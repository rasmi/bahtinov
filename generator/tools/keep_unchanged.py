"""Put back each committed CAD file if only its timestamps or rounding changed.

"uv run build" does this after building, so git only shows real changes. It
compares the files just built in output/stowaway92/ with the last commit.
cap_print.step follows cap_print.stl, the same solid, and drawing.png is put back
if nothing else changed.
"""

import io
import json
import re
import subprocess
from pathlib import Path

import ezdxf
import numpy as np

OUT = Path(__file__).resolve().parents[2] / "output" / "stowaway92"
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
            raise SystemExit(f"keep_unchanged.py cannot compare DXF {kind} entities yet")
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


READERS = {
    "cap_print.stl": stl,
    "fit_test_ring.stl": stl,
    "dustcap_cnc_fixture.stl": stl,
    "dustcap_cnc.dxf": dxf,
    "dustcap_cnc.svg": svg,
    "summary.json": summary,
}


def main() -> None:
    unchanged = []
    for name, read in READERS.items():
        old = subprocess.run(["git", "show", f"HEAD:./{name}"], cwd=OUT, capture_output=True)
        ok = old.returncode == 0 and same(read(old.stdout), read((OUT / name).read_bytes()))
        print(f"{'same   ' if ok else 'CHANGED'} {name}")
        if ok:
            unchanged.append(name)
    if len(unchanged) == len(READERS):
        unchanged.append("drawing.png")
    if "cap_print.stl" in unchanged:
        unchanged.append("cap_print.step")
    if unchanged:
        subprocess.run(["git", "restore", "--source=HEAD", "--", *unchanged], cwd=OUT, check=True)


if __name__ == "__main__":
    main()
