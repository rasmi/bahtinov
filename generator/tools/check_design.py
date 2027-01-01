"""Check that the model can be made and will fit.

    uv run check

Measures the files in output/stowaway92/ against the [checks] limits in the config.
"""

import sys
import tomllib
from pathlib import Path

import numpy as np
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))
from mask import Params  # noqa: E402
from render_stl import load_stl  # noqa: E402

CONFIG = ROOT / "configs" / "stowaway92.toml"
OUT = ROOT / "output" / "stowaway92"


def solid_problems(tri: np.ndarray) -> list[str]:
    """Why these triangles are not one closed solid, if they aren't."""
    points, index = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    index = index.reshape(-1, 3)
    n = len(points)
    # In a closed surface each edge is used once in each direction.
    a, b = index.ravel(), np.roll(index, -1, axis=1).ravel()
    edges, count = np.unique(a * n + b, return_counts=True)
    reverse = np.unique(b * n + a)
    problems = []
    if (count > 1).any() or not np.array_equal(edges, reverse):
        problems.append("not a closed solid (holes or overlapping faces)")
    parts, _ = connected_components(coo_array((np.ones(len(a)), (a, b)), shape=(n, n)))
    if parts > 1:
        problems.append(f"{parts} separate pieces")
    volume = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6
    if volume <= 0:
        problems.append("inside out")
    return problems


def bore(tri: np.ndarray, p: Params) -> float:
    """Diameter of the collar's straight inner wall."""
    points = tri.reshape(-1, 3)
    wall = points[points[:, 2] > p.plate_thickness_print + 2]
    return 2 * np.hypot(wall[:, 0], wall[:, 1]).min()


def main() -> int:
    p = Params.load(CONFIG)
    limits = tomllib.loads(CONFIG.read_text())["checks"]
    failed = False

    def report(ok: bool, text: str) -> None:
        nonlocal failed
        failed |= not ok
        print(f"{'ok    ' if ok else 'FAILED'} {text}")

    for name in ("cap_print.stl", "fit_test_ring.stl", "dustcap_cnc_fixture.stl"):
        tri = load_stl(OUT / name)
        problems = solid_problems(tri)
        report(not problems, f"{name}: {', '.join(problems) or 'one closed solid'}")
        if name != "dustcap_cnc_fixture.stl" and p.grip == "felt":
            want, tol = limits["bore_diameter"], limits["bore_tolerance"]
            got = bore(tri, p)
            report(abs(got - want) <= tol, f"{name}: bore {got:.2f} mm, known to fit {want:g} ± {tol:g}")

    s = p.summary()
    for what, width, least in (
        ("narrowest slot", min(s["slot_half"], s["slot_quarter"]), limits["min_slot_width"]),
        ("narrowest bar", min(s["bar_half"], s["bar_quarter"], p.main_divider, p.quarter_divider),
         limits["min_bar_width"]),
    ):
        report(width >= least, f"{what} {width:.3f} mm, at least {least:g}")
    if failed:
        print("If a change is intended, update [checks] in the config too.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
