"""Build every output for one telescope config.

    python generator/build.py configs/stowaway92.toml            # CAD + drawings (~10 s)
    python generator/build.py configs/stowaway92.toml --sim      # + diffraction sim (~5 min)

Outputs land in output/<name>/. The 3D preview PNGs come from
generator/tools/render_stl.js (optional, needs node + playwright).
"""

from __future__ import annotations

import argparse
import json
import math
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

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Exact (true-arc) 2D geometry in CadQuery, for STEP/DXF/STL
# ---------------------------------------------------------------------------


def _rect_face(x0, y0, x1, y1) -> cq.Face:
    pts = [cq.Vector(x0, y0), cq.Vector(x1, y0), cq.Vector(x1, y1), cq.Vector(x0, y1)]
    return cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True))


def _faces(shape) -> list[cq.Face]:
    return [f for f in shape.Faces() if f.Area() > 1e-6]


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
            for f in _faces(region.intersect(strip)):
                if f.Area() / a >= p.min_slot_length:
                    out.append(f)
                    if name == "upper":
                        out.append(f.mirror("XZ"))
    return out


def cq_standoff_faces(p: M.Params) -> list[cq.Face]:
    r0 = p.standoff_radius - p.standoff_travel
    r1 = p.standoff_radius + p.standoff_travel
    out = []
    for ang in p.standoff_angles:
        sk = cq.Sketch().push([M._polar((r0 + r1) / 2, ang)]).slot(r1 - r0, p.standoff_screw,
                                                                  angle=ang)
        out += sk._faces.Faces()
    return out


def cq_outline_face(p: M.Params) -> cq.Face:
    """Circle of radius R0 with a round lobe around each standoff slot, blended
    by concave fillets of radius p.fillet. Built from exact arcs."""
    R0 = p.shield_od / 2 + p.rim_width
    rl = p.standoff_screw / 2 + p.lobe_margin
    d = p.standoff_radius + p.standoff_travel
    f = p.fillet
    A, B = R0 + f, rl + f
    x = (A * A - B * B + d * d) / (2 * d)
    h = math.sqrt(A * A - x * x)

    V = lambda x, y: cq.Vector(x, y, 0)
    pieces = []  # per lobe: (T1-, T2-, F-, T2+, T1+, F+, C, u)
    for ang in sorted(a % 360 for a in p.standoff_angles):
        t = math.radians(ang)
        u = V(math.cos(t), math.sin(t))
        v = V(-math.sin(t), math.cos(t))
        C = u * d
        Fm, Fp = u * x - v * h, u * x + v * h
        T1m, T1p = Fm * (R0 / A), Fp * (R0 / A)
        T2m, T2p = C + (Fm - C) * (rl / B), C + (Fp - C) * (rl / B)
        pieces.append((T1m, T2m, Fm, T2p, T1p, Fp, C, u))

    def fillet_mid(F, P, Q):
        m = (P + Q) * 0.5 - F
        return F + m.normalized() * f

    edges = []
    n = len(pieces)
    for i, (T1m, T2m, Fm, T2p, T1p, Fp, C, u) in enumerate(pieces):
        edges.append(cq.Edge.makeThreePointArc(T1m, fillet_mid(Fm, T1m, T2m), T2m))
        edges.append(cq.Edge.makeThreePointArc(T2m, C + u * rl, T2p))
        edges.append(cq.Edge.makeThreePointArc(T2p, fillet_mid(Fp, T2p, T1p), T1p))
        nxt = pieces[(i + 1) % n][0]
        a0 = math.atan2(T1p.y, T1p.x)
        a1 = math.atan2(nxt.y, nxt.x)
        if a1 <= a0:
            a1 += 2 * math.pi
        am = (a0 + a1) / 2
        edges.append(cq.Edge.makeThreePointArc(T1p, V(R0 * math.cos(am), R0 * math.sin(am)), nxt))
    return cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))


def cq_plate_face(p: M.Params) -> cq.Face:
    face = cq_outline_face(p)
    cut = cq.Compound.makeCompound(cq_slot_faces(p) + cq_standoff_faces(p))
    res = face.cut(cut).Faces()
    assert len(res) == 1, "plate should be one piece"
    return res[0]


def extrude_face(face: cq.Face, z0: float, h: float) -> cq.Solid:
    return cq.Solid.extrudeLinear(face, cq.Vector(0, 0, h)).translate(cq.Vector(0, 0, z0))

# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------


def flat_plate(p: M.Params, thickness: float) -> cq.Workplane:
    """The standoff-mounted plate (CNC part, or its printed test twin)."""
    return cq.Workplane().add(extrude_face(cq_plate_face(p), 0, thickness))


def one_piece(p: M.Params) -> cq.Workplane:
    """Printed plate + collar with three nylon thumbscrews.

    z = 0 is the sky-facing front; the collar runs +z toward the telescope.
    Print it front-face-down: no supports needed.
    """
    t = p.plate_thickness_print
    H = t + p.collar_height
    ro, ri = p.collar_od / 2, p.collar_id / 2

    body = (cq.Workplane("XY").circle(ro).extrude(H)
            .cut(cq.Workplane("XY").workplane(offset=t).circle(ri).extrude(H)))

    # bosses for the thumbscrews
    for ang in p.thumbscrew_angles:
        boss = (cq.Workplane("XY")
                .center((ro + p.boss_depth / 2 - 1.0), 0)
                .rect(p.boss_depth + 2.0, p.boss_width)
                .extrude(H)
                .edges("|Z").fillet(1.5)
                .rotate((0, 0, 0), (0, 0, 1), ang))
        body = body.union(boss)
    # keep the bore clean after the boss unions
    body = body.cut(cq.Workplane("XY").workplane(offset=t).circle(ri).extrude(H))

    # entry chamfer on the open end of the collar
    cham = (cq.Workplane("XY").workplane(offset=H - 1.2)
            .circle(ri).workplane(offset=1.2).circle(ri + 1.2).loft())
    body = body.cut(cham)

    # radial screw holes and drop-in nut traps
    ac = p.nut_af / math.cos(math.radians(30))  # across corners
    for ang in p.thumbscrew_angles:
        hole = (cq.Workplane("YZ").workplane(offset=ri - 2)
                .center(0, p.thumbscrew_z).circle(p.thumbscrew_hole / 2)
                .extrude(p.boss_depth + p.collar_wall + 4)
                .rotate((0, 0, 0), (0, 0, 1), ang))
        r_nut = ro + p.boss_depth / 2
        trap = (cq.Workplane("XY").workplane(offset=p.thumbscrew_z - p.nut_af / 2 - 0.15)
                .center(r_nut, 0)
                .rect(p.nut_thickness + 0.35, ac + 0.35)
                .extrude(H)
                .rotate((0, 0, 0), (0, 0, 1), ang))
        body = body.cut(hole).cut(trap)

    # the grating
    cutters = [extrude_face(f, -1, t + 2) for f in cq_slot_faces(p)]
    body = body.cut(cq.Workplane().add(cq.Compound.makeCompound(cutters)))
    return body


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
        ccw = (ma - sa) % 360 < (ea - sa) % 360
        if not ccw:
            sa, ea = ea, sa
        msp.add_arc((c.x, c.y), r, sa, ea, dxfattribs=att)
    else:
        pts = [e.positionAt(t / 64) for t in range(65)]
        msp.add_lwpolyline([(v.x, v.y) for v in pts], dxfattribs=att)


def write_dxf(p: M.Params, path: Path):
    """True-arc DXF in mm. Layers: OUTLINE, GRATING, STANDOFF_SLOTS."""
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1
    msp = doc.modelspace()
    for name, color in (("OUTLINE", 7), ("GRATING", 1), ("STANDOFF_SLOTS", 5)):
        doc.layers.add(name, color=color)
    face = cq_plate_face(p)
    for e in face.outerWire().Edges():
        _dxf_edge(msp, e, "OUTLINE")
    for w in face.innerWires():
        c = w.Center()
        layer = "STANDOFF_SLOTS" if math.hypot(c.x, c.y) > p.r_pattern else "GRATING"
        for e in w.Edges():
            _dxf_edge(msp, e, layer)
    doc.saveas(path)


def _svg_path(poly: Polygon) -> str:
    def ring(c):
        c = list(c)[:-1]
        return "M" + " L".join(f"{x:.4f},{-y:.4f}" for x, y in c) + " Z"
    return " ".join([ring(poly.exterior.coords), *[ring(r.coords) for r in poly.interiors]])


def write_svg(p: M.Params, path: Path):
    """Real-size SVG (mm units) for Carbide Create / Inkscape / laser cutters."""
    outline = M.plate_outline(p)
    minx, miny, maxx, maxy = outline.bounds
    pad = 2
    w, h = maxx - minx + 2 * pad, maxy - miny + 2 * pad
    vb = f"{minx - pad:.3f} {-maxy - pad:.3f} {w:.3f} {h:.3f}"

    def group(gid, polys, color):
        body = "\n".join(f'    <path d="{_svg_path(q)}"/>' for q in polys)
        return (f'  <g id="{gid}" fill="none" stroke="{color}" stroke-width="0.1">\n'
                f"{body}\n  </g>")

    svg = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" '
        f'viewBox="{vb}">',
        group("outline", [outline], "#000000"),
        group("grating", sum(M.slots(p).values(), []), "#d00000"),
        group("standoff_slots", M.standoff_slots(p), "#0000d0"),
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
    plate = M.plate_2d(p)
    fig, ax = plt.subplots(figsize=(9, 9.6))
    ax.add_patch(_patch(plate, facecolor="#2b2b2b", edgecolor="black", lw=0.4))
    ax.add_patch(plt.Circle((0, 0), p.aperture / 2, fill=False, ls="--", color="#2a9d8f",
                            lw=1.2, label=f"clear aperture Ø{p.aperture:g}"))
    ax.add_patch(plt.Circle((0, 0), p.shield_od / 2, fill=False, ls=":", color="#e76f51",
                            lw=1.2, label=f"dew shield OD Ø{p.shield_od:g}"))
    for ang in p.standoff_angles:
        x, y = M._polar(p.standoff_radius, ang)
        ax.add_patch(plt.Circle((x, y), p.standoff_od / 2, fill=False, color="#457b9d", lw=1.2))
    ax.plot([], [], color="#457b9d", label=f"Ø{p.standoff_od:g} nylon standoff (nominal)")
    minx, miny, maxx, maxy = plate.bounds
    ax.set_xlim(minx - 6, maxx + 6)
    ax.set_ylim(miny - 18, maxy + 6)
    ax.set_aspect("equal")
    ax.grid(alpha=0.15)
    ax.legend(loc="lower right", fontsize=8)
    s = p.summary()
    txt = (f"{p.name}: f = {p.focal_length:g} mm, D = {p.aperture:g} mm\n"
           f"half grating: pitch {s['pitch_half']:.3f} (slot {s['slot_half']:.3f} / bar "
           f"{s['bar_half']:.3f}), BF {p.bahtinov_factor:g}\n"
           f"quarter gratings: pitch {s['pitch_quarter']:.3f} (slot {s['slot_quarter']:.3f} / bar "
           f"{s['bar_quarter']:.3f}), ±{p.angle_deg:g}°\n"
           f"plate {maxx - minx:.1f} × {maxy - miny:.1f} mm; front view (sky side); mm")
    ax.text(minx - 4, miny - 16, txt, fontsize=8.5, family="monospace", va="bottom")
    ax.set_title(f"Bahtinov mask plate — {p.name}")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


# ---------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--sim", action="store_true", help="also run the diffraction simulation")
    a = ap.parse_args()

    p = M.Params.load(a.config)
    out = ROOT / "output" / p.name
    out.mkdir(parents=True, exist_ok=True)

    # numbers
    summ = p.summary()
    summ["open_area"] = M.open_area(p)
    summ["slot_counts"] = {k: len(v) for k, v in M.slots(p).items()}
    b = M.plate_outline(p).bounds
    summ["plate_size_mm"] = [round(b[2] - b[0], 2), round(b[3] - b[1], 2)]

    # 2D
    write_dxf(p, out / "plate_cnc.dxf")
    write_svg(p, out / "plate_cnc.svg")
    drawing(p, out / "plate_drawing.png")

    # 3D
    alu = flat_plate(p, p.plate_thickness_alu)
    cq.exporters.export(alu, str(out / "plate_cnc.step"))
    test = flat_plate(p, p.plate_thickness_print)
    cq.exporters.export(test, str(out / "plate_print_test.stl"), tolerance=0.01,
                        angularTolerance=0.1)
    one = one_piece(p)
    cq.exporters.export(one, str(out / "onepiece_print.stl"), tolerance=0.01,
                        angularTolerance=0.1)
    cq.exporters.export(one, str(out / "onepiece_print.step"))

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
        }

    (out / "summary.json").write_text(json.dumps(summ, indent=2, default=float))
    print(json.dumps(summ, indent=2, default=float))


if __name__ == "__main__":
    main()
