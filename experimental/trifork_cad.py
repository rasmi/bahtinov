"""Build the printable Trifork cap and the CNC drawing.

    uv run experimental/trifork_cad.py

Uses the same felt-lined cap as the main mask (configs/stowaway92.toml), so it
fits the same way. Only the slots differ. Files land in experimental/trifork/.
"""

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "generator"))
import cadquery as cq  # noqa: E402

import build as B  # noqa: E402
import mask as M  # noqa: E402

TILT = 3.5        # degrees, alternating + and - around the mask
PITCH = 2.55      # mm, 1.275 slot and 1.275 bar: proven on the printed Bahtinov
SPOKE = 2.4       # mm, solid spokes between the six wedges
MIN_SLOT = 4.0    # mm, shorter slots are left solid


def slot_polygons(r, tilt=TILT, pitch=PITCH, spoke=SPOKE):
    """Slots as cadquery faces with true arcs at the rim."""
    V = cq.Vector
    disk = cq.Face.makeFromWires(cq.Wire.makeCircle(r, V(0, 0, 0), V(0, 0, 1)))
    a30, big = math.radians(30), 2 * r
    x0 = spoke / 2 / math.sin(a30)           # wedge tip, so each side clears spoke/2
    tip = [V(x0, 0), V(x0 + big, -big * math.tan(a30)), V(x0 + big, big * math.tan(a30))]
    wedge = disk.intersect(cq.Face.makeFromWires(cq.Wire.makePolygon(tip, close=True)))
    faces = []
    for j in range(6):
        t = tilt if j % 2 == 0 else -tilt
        for k in range(-60, 61):
            off = (k + 0.5) * pitch
            s = B._rect_face(-big, off - pitch / 4, big, off + pitch / 4).rotate(V(), V(0, 0, 1), t)
            for f in wedge.intersect(s).Faces():
                if f.Area() / (pitch / 2) >= MIN_SLOT:
                    faces.append(f.rotate(V(), V(0, 0, 1), 60 * j))
    return faces


def cells(faces):
    """The real cut-out shape on the test bench's pupil grid."""
    from matplotlib.path import Path as P
    from bench import GX, GY, NC
    pts = np.stack([GX.ravel(), GY.ravel()], 1)
    o = np.zeros(NC * NC, bool)
    for f in faces:
        w = f.outerWire()
        v = np.array([(q.x, q.y) for q in w.positions(np.linspace(0, 1, 400, endpoint=False))])
        lo, hi = v.min(0) - .1, v.max(0) + .1
        m = ((pts >= lo) & (pts <= hi)).all(1)
        idx = np.flatnonzero(m)
        o[idx] |= P(v).contains_points(pts[idx])
    return o.reshape(NC, NC)


def main():
    p = M.Params.load(HERE.parent / "configs" / "stowaway92.toml")
    p.name = "trifork"
    faces = slot_polygons(p.r_pattern)
    B.cq_slot_faces = lambda _p: faces            # the cap builder cuts these instead
    out = HERE / "trifork"
    out.mkdir(exist_ok=True)
    cap = B.printed_cap(p)
    # Index mark: a small engraved triangle on the front rim, beside one arm.
    rim = p.r_pattern + 2
    mark = (cq.Workplane("XY").workplane(offset=-0.01)
            .polyline([(-3, rim + 6), (3, rim + 6), (0, rim + 1)]).close().extrude(0.81))
    cap = cap.cut(mark)
    assert cap.val().isValid() and len(cap.solids().vals()) == 1
    B._stl(cap, out / "trifork_cap_print.stl")
    cq.exporters.export(cap, str(out / "trifork_cap_print.step"))
    B.write_cap_dxf(p, out / "trifork_dustcap_cnc.dxf")
    a = sum(f.Area() for f in faces)
    print(f"{len(faces)} slots, {a:.0f} mm2 open of {math.pi * p.r_pattern ** 2:.0f}, "
          f"cap volume {cap.val().Volume() / 1000:.1f} cm3")


if __name__ == "__main__":
    main()
