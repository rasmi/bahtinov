"""Build every output for one telescope config.

    uv run generator/build.py configs/stowaway92.toml            # CAD + drawings (~10 s)
    uv run generator/build.py configs/stowaway92.toml --sim      # + diffraction sim (~5 min)

Outputs land in output/<name>/. The 3D preview PNGs come from
generator/render_stl.py.
For the Stowaway, "uv run build" runs both.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import cadquery as cq
import ezdxf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath
from shapely.geometry import Polygon

import mask as M

# Fixed dates and IDs in the DXF, so that the same input gives the same bytes.
ezdxf.options.write_fixed_meta_data_for_testing = True

ROOT = Path(__file__).resolve().parent.parent
# The parameters that change the diffraction simulation.
OPTICS = ("focal_length", "aperture", "bahtinov_factor", "quarter_pitch_ratio", "duty", "angle_deg",
          "margin", "main_divider", "quarter_divider", "pixel_um")


# ---------------------------------------------------------------------------
# Exact (true-arc) grating in CadQuery
# ---------------------------------------------------------------------------


def _rect_face(x0, y0, x1, y1) -> cq.Face:
    pts = [cq.Vector(x0, y0), cq.Vector(x1, y0), cq.Vector(x1, y1), cq.Vector(x0, y1)]
    return cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True))


def cq_slot_faces(p: M.Params) -> list[cq.Face]:
    """Grating slots as exact faces (lines + arcs), same rules as mask.slots()."""
    R = p.r_pattern
    big = R + 10
    disk = cq.Face.makeFromWires(cq.Wire.makeCircle(R, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)))
    regions = {
        "half": (disk.intersect(_rect_face(-big, -big, -p.main_divider / 2, big)), 0.0,
                 p.pitch_half),
        "upper": (disk.intersect(_rect_face(p.main_divider / 2, p.quarter_divider / 2, big, big)),
                  p.angle_deg, p.pitch_quarter),
    }
    out = []
    for name, (region, ang, pitch) in regions.items():
        a = pitch * p.duty
        kmax = int(200 / pitch) + 2
        for k in range(-kmax, kmax + 1):
            off = k * pitch + pitch / 2
            strip = _rect_face(-200, off - a / 2, 200, off + a / 2).rotate(
                cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
            for f in region.intersect(strip).Faces():
                if f.Area() / a >= p.min_slot_length:
                    out.append(f)
                    if name == "upper":
                        out.append(f.mirror("XZ"))
    return out


def extrude_face(face: cq.Face, z0: float, h: float) -> cq.Solid:
    return cq.Solid.extrudeLinear(face, cq.Vector(0, 0, h)).translate(cq.Vector(0, 0, z0))


def grating_cutter(p: M.Params, z0: float, h: float) -> cq.Workplane:
    solids = [extrude_face(f, z0, h) for f in cq_slot_faces(p)]
    return cq.Workplane().add(cq.Compound.makeCompound(solids))


# ---------------------------------------------------------------------------
# Printed parts
# ---------------------------------------------------------------------------


def _collar(p: M.Params, plate_inner_r: float | None, height: float) -> cq.Workplane:
    """Front plate (z = 0..t) plus a collar: felt-lined bore, or grip ribs.

    z = 0 is the sky-facing front; the collar runs +z toward the telescope.
    plate_inner_r: None for a solid plate, else the radius of a central
    opening (used by the fit-test ring).
    """
    t = p.plate_thickness_print
    H = t + height
    ro, rb = p.collar_od / 2, p.bore_diameter / 2

    body = cq.Workplane("XY").circle(ro).extrude(H)
    body = body.cut(cq.Workplane("XY").workplane(offset=t).circle(rb).extrude(H))
    if plate_inner_r is not None:
        body = body.cut(cq.Workplane("XY").circle(plate_inner_r).extrude(H))

    # vertical grip ribs (grip = "ribs"): tips sit just inside the shield OD
    rr = p.rib_radius
    rc = p.rib_tip_diameter / 2 + rr
    for i in range(p.rib_count if p.grip == "ribs" else 0):
        ang = 360.0 * (i + 0.5) / p.rib_count
        rib = (cq.Workplane("XY").workplane(offset=t)
               .center(rc, 0).circle(rr).extrude(height)
               .rotate((0, 0, 0), (0, 0, 1), ang))
        body = body.union(rib)

    # lead-in chamfer at the open end; it also tapers the rib tops
    c = p.entry_chamfer
    r_in = p.rib_tip_diameter / 2 - 0.3 if p.grip == "ribs" else rb
    cham = (cq.Workplane("XY").workplane(offset=H - c)
            .circle(r_in).workplane(offset=c + 0.01).circle(rb + c).loft())
    body = body.cut(cham)
    # ribs stop 1 mm short of the plate so the shield rim seats flat
    body = body.cut(cq.Workplane("XY").workplane(offset=t).circle(rb).extrude(1.0))
    return body


def printed_cap(p: M.Params) -> cq.Workplane:
    body = _collar(p, None, p.collar_height)
    if p.front_edge_radius > 0:
        # round the outer front edge, like the AP dust cap (removes material only)
        solid = body.val()
        edge = [e for e in solid.Edges() if e.geomType() == "CIRCLE"
                and abs(e.Center().z) < 1e-6 and abs(e.radius() - p.collar_od / 2) < 1e-3]
        body = cq.Workplane().add(solid.fillet(p.front_edge_radius, edge))
    return body.cut(grating_cutter(p, -1, p.plate_thickness_print + 2))


def fit_test_ring(p: M.Params) -> cq.Workplane:
    """Same collar and ribs, shorter, with only a narrow front flange."""
    return _collar(p, p.r_pattern, p.test_ring_height)


def cnc_fixture(p: M.Params) -> cq.Workplane:
    """Support puck that fills the dust cap while its face is machined.

    The cap sits face-up over the puck; the puck carries the face, so the thin
    bars are backed by plastic (and double-sided tape) while they are cut.
    """
    r = p.cap_inner_diameter / 2 - p.fixture_clearance
    h = p.cap_inner_depth + p.fixture_lift
    puck = (cq.Workplane("XY").circle(r).extrude(h)
            .faces(">Z").edges().chamfer(1.5))
    # hollow underside, leaving a solid 4 mm top that the cutter can kiss
    puck = puck.cut(cq.Workplane("XY").circle(r - 4).extrude(h - 4))
    return puck


# ---------------------------------------------------------------------------
# 2D outputs
# ---------------------------------------------------------------------------


def _dxf_edge(msp, e: cq.Edge, layer: str):
    att = {"layer": layer}
    gt = e.geomType()
    if gt == "LINE":
        a, b = e.startPoint(), e.endPoint()
        msp.add_line((a.x, a.y), (b.x, b.y), dxfattribs=att)
    elif gt == "CIRCLE":
        c, r = e.arcCenter(), e.radius()
        a, b, m = e.startPoint(), e.endPoint(), e.positionAt(0.5)
        if (a - b).Length < 1e-9:
            msp.add_circle((c.x, c.y), r, dxfattribs=att)
            return
        ang = lambda v: math.degrees(math.atan2(v.y - c.y, v.x - c.x)) % 360
        sa, ea, ma = ang(a), ang(b), ang(m)
        if not (ma - sa) % 360 < (ea - sa) % 360:
            sa, ea = ea, sa
        msp.add_arc((c.x, c.y), r, sa, ea, dxfattribs=att)
    else:
        pts = [e.positionAt(t / 64) for t in range(65)]
        msp.add_lwpolyline([(v.x, v.y) for v in pts], dxfattribs=att)


def write_cap_dxf(p: M.Params, path: Path):
    """True-arc DXF in mm, centred on the cap.

    GRATING   : cut through (inside contours)
    REFERENCE : not cut. Cap outer diameter and clear aperture, for setup.
    """
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1
    msp = doc.modelspace()
    doc.layers.add("GRATING", color=1)
    doc.layers.add("REFERENCE", color=8, linetype="DASHED")
    for f in cq_slot_faces(p):
        for e in f.outerWire().Edges():
            _dxf_edge(msp, e, "GRATING")
    for d in (p.cap_outer_diameter, p.aperture):
        msp.add_circle((0, 0), d / 2, dxfattribs={"layer": "REFERENCE"})
    # ezdxf adds these two object types from a set, so in random order. Add them first.
    for name in ("ACDBPLACEHOLDER", "LAYOUT"):
        doc.classes.add_class(name)
    doc.saveas(path)


def _svg_path(poly: Polygon) -> str:
    def ring(c):
        c = list(c)[:-1]
        return "M" + " L".join(f"{x:.4f},{-y:.4f}" for x, y in c) + " Z"
    return " ".join([ring(poly.exterior.coords), *[ring(r.coords) for r in poly.interiors]])


def write_cap_svg(p: M.Params, path: Path):
    """Real-size SVG (mm units), centred on the cap, for Carbide Create."""
    R = p.cap_outer_diameter / 2 + 2
    slots = "\n".join(f'    <path d="{_svg_path(q)}"/>' for q in sum(M.slots(p).values(), []))
    svg = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{2 * R:.3f}mm" height="{2 * R:.3f}mm" '
        f'viewBox="{-R:.3f} {-R:.3f} {2 * R:.3f} {2 * R:.3f}">',
        '  <g id="reference" fill="none" stroke="#999999" stroke-width="0.1" '
        'stroke-dasharray="1,1">',
        f'    <circle cx="0" cy="0" r="{p.cap_outer_diameter / 2:.3f}"/>',
        "  </g>",
        '  <g id="grating" fill="none" stroke="#d00000" stroke-width="0.1">',
        slots,
        "  </g>",
        "</svg>",
    ])
    path.write_text(svg)


def _patch(poly: Polygon, **kw) -> PathPatch:
    verts, codes = [], []
    for r in [poly.exterior, *poly.interiors]:
        c = list(r.coords)
        verts += c
        codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
    return PathPatch(MPath(verts, codes), **kw)


def drawing(p: M.Params, path: Path):
    fig, ax = plt.subplots(figsize=(9, 9.6))
    R = p.collar_od / 2
    ax.add_patch(plt.Circle((0, 0), R, color="#2b2b2b"))
    for s in sum(M.slots(p).values(), []):
        ax.add_patch(_patch(s, facecolor="white", edgecolor="none"))
    ax.add_patch(plt.Circle((0, 0), p.aperture / 2, fill=False, ls="--", color="#2a9d8f",
                            lw=1.2, label=f"clear aperture Ø{p.aperture:g}"))
    ax.add_patch(plt.Circle((0, 0), p.shield_od / 2, fill=False, ls=":", color="#e76f51",
                            lw=1.2, label=f"dew shield end ring OD Ø{p.shield_od:g} (est.)"))
    ax.set_xlim(-R - 6, R + 6)
    ax.set_ylim(-R - 22, R + 6)
    ax.set_aspect("equal")
    ax.grid(alpha=0.15)
    ax.legend(loc="lower right", fontsize=8)
    s = p.summary()
    txt = (f"{p.name}: f = {p.focal_length:g} mm, D = {p.aperture:g} mm, pattern Ø"
           f"{2 * p.r_pattern:g}\n"
           f"half grating: pitch {s['pitch_half']:.3f} (slot {s['slot_half']:.3f} / bar "
           f"{s['bar_half']:.3f}), BF {p.bahtinov_factor:g}\n"
           f"quarter gratings: pitch {s['pitch_quarter']:.3f} (slot {s['slot_quarter']:.3f} / bar "
           f"{s['bar_quarter']:.3f}), ±{p.angle_deg:g}°\n"
           + (f"printed cap: Ø{p.collar_od:.1f} OD, bore Ø{p.bore_diameter:.2f} + "
              f"{p.felt_thickness:g} mm felt" if p.grip == "felt" else
              f"printed cap: Ø{p.collar_od:.1f} OD, bore Ø{p.bore_diameter:.2f}, "
              f"{p.rib_count} ribs to Ø{p.rib_tip_diameter:.2f}")
           + "; front view (sky side); mm")
    ax.text(-R - 4, -R - 20, txt, fontsize=8.5, family="monospace", va="bottom")
    ax.set_title(f"Bahtinov mask — {p.name}")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


# ---------------------------------------------------------------------------


def simulation_is_current(summary: dict) -> bool:
    return (summary.get("sensitivity", {}).get("simulated_for")
            == {k: summary[k] for k in OPTICS})


def _stl(shape: cq.Workplane, path: Path):
    cq.exporters.export(shape, str(path), tolerance=0.01, angularTolerance=0.1)


def _step(shape: cq.Workplane, path: Path):
    cq.exporters.export(shape, str(path))
    # Same input, same bytes: replace the time of export with a fixed one.
    text, n = re.subn(r"(FILE_NAME\('[^']*',)'[^']*'", r"\1'2000-01-01T00:00:00'",
                      path.read_text(), count=1)
    assert n == 1, "no timestamp in the STEP header"
    path.write_text(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--sim", action="store_true", help="also run the diffraction simulation")
    a = ap.parse_args()

    p = M.Params.load(a.config)
    out = ROOT / "output" / p.name
    out.mkdir(parents=True, exist_ok=True)

    summ = p.summary()
    summ["open_area"] = M.open_area(p)
    summ["slot_counts"] = {k: len(v) for k, v in M.slots(p).items()}

    # printed cap
    cap = printed_cap(p)
    _stl(cap, out / "cap_print.stl")
    _step(cap, out / "cap_print.step")
    _stl(fit_test_ring(p), out / "fit_test_ring.stl")

    # CNC: grating cut into the existing dust cap
    write_cap_dxf(p, out / "dustcap_cnc.dxf")
    write_cap_svg(p, out / "dustcap_cnc.svg")
    _stl(cnc_fixture(p), out / "dustcap_cnc_fixture.stl")

    drawing(p, out / "drawing.png")

    if a.sim:
        from render_sim import render
        from simulate import focus_offset, predicted_offset

        render(p, [-300, -100, 0, 100, 300], out / "sim_focus_series.png",
               title=f"Simulated star through the mask: {p.focal_length:g} mm f/"
                     f"{p.focal_length / p.aperture:.2f}, {p.pixel_um:g} µm pixels, 2.5\" seeing")
        m = focus_offset(p, 100.0)
        summ["sensitivity"] = {
            "simulated_um_per_100um": abs(m["offset"]) * 1e3,
            "predicted_um_per_100um": abs(predicted_offset(p, 100.0)) * 1e3,
            "cfz_um_half_width": 2.44 * 0.55 * (p.focal_length / p.aperture) ** 2,
            "simulated_for": {k: summ[k] for k in OPTICS},
        }
    else:
        old = out / "summary.json"
        if old.exists():
            prev = json.loads(old.read_text())
            if "sensitivity" in prev:
                summ["sensitivity"] = prev["sensitivity"]
        if not simulation_is_current(summ):
            print('The optics changed since the last simulation. Redo it with "uv run simulate" or --sim.')

    (out / "summary.json").write_text(json.dumps(summ, indent=2, default=float))
    print(json.dumps({k: summ[k] for k in ("grip", "bore_diameter", "collar_od",
                                           "open_area", "slot_counts")}, indent=2, default=float))


if __name__ == "__main__":
    main()
