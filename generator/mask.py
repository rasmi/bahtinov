"""Parametric Bahtinov mask geometry.

Coordinate frame: millimetres, looking at the mask from the sky side.
x is to the right, y is up, the optical axis is at the origin.

Layout (classic Bahtinov, three gratings):

    * Left half (x < 0):   slots run horizontally (along x). Its diffraction
                           spike is vertical: the "centre" spike.
    * Upper-right quarter: slots tilted +angle from horizontal, rising outward.
    * Lower-right quarter: mirror image, tilted -angle.

The quarter slots tilt *toward* their quarter's diagonal. That is the sign
that makes the X-spike crossing move away from the centre spike as fast as
possible when the focus is off (see DESIGN.md, "Focus sensitivity").

All 2D geometry is built with shapely so it can be shared by the CAD export
(CadQuery), the DXF/SVG writers and the diffraction simulation.
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, asdict
from pathlib import Path

from shapely import affinity
from shapely.geometry import Point, Polygon, box, LineString
from shapely.ops import unary_union

QUAD_SEGS = 128  # segments per quarter circle for curved edges (~0.01 mm chord error at r=60)


@dataclass
class Params:
    # --- Telescope -------------------------------------------------------
    name: str = "stowaway92"
    focal_length: float = 612.0  # mm, AP 92 f/6.65
    aperture: float = 92.0  # mm, clear aperture
    shield_od: float = 112.0  # mm, dew shield outer diameter

    # --- Grating ---------------------------------------------------------
    # Bahtinov factor BF = focal_length / pitch, where pitch = slot + bar.
    # Common guidance is BF >= 150, ideally ~200.
    bahtinov_factor: float = 180.0
    # Pitch of the two quarter gratings relative to the half grating.
    # < 1 makes the quarter (X) spikes finer-pitched, which spreads their light
    # further out and balances them against the brighter centre spike.
    quarter_pitch_ratio: float = 1.0
    duty: float = 0.5  # open fraction of each grating period
    angle_deg: float = 18.0  # tilt of the quarter gratings
    margin: float = 2.0  # pattern radius = aperture/2 + margin
    main_divider: float = 2.6  # width of the vertical divider between halves
    quarter_divider: float = 2.2  # width of the horizontal divider between quarters
    min_slot_length: float = 4.0  # drop slot fragments shorter than this

    # --- Plate (CNC / flat print) ---------------------------------------
    plate_thickness_alu: float = 1.6  # 0.063" 6061 sheet
    plate_thickness_print: float = 2.4
    standoff_od: float = 8.0  # round nylon spacer touching the dew shield
    standoff_screw: float = 4.3  # M4 clearance slot width
    standoff_travel: float = 1.5  # radial adjustment each way
    standoff_angles: tuple = (90.0, 210.0, 330.0)
    lobe_margin: float = 4.5  # material around the standoff slot
    rim_width: float = 3.0  # plate material outside the dew shield OD
    fillet: float = 4.0  # outline fillet radius

    # --- One-piece printed version (plate + collar) ----------------------
    collar_clearance: float = 0.5  # radial gap to the dew shield (room for felt)
    collar_wall: float = 3.0
    collar_height: float = 20.0
    thumbscrew_angles: tuple = (90.0, 210.0, 330.0)
    thumbscrew_hole: float = 4.5  # M4 clearance
    thumbscrew_z: float = 12.0  # height of the screw axis above the plate's front face
    nut_af: float = 7.0  # M4 nut across flats
    nut_thickness: float = 3.2
    boss_width: float = 12.0
    boss_depth: float = 7.0  # radial thickness of the boss beyond the collar

    # --- Simulation ------------------------------------------------------
    pixel_um: float = 3.76

    @property
    def pitch_half(self) -> float:
        return self.focal_length / self.bahtinov_factor

    @property
    def pitch_quarter(self) -> float:
        return self.pitch_half * self.quarter_pitch_ratio

    @property
    def r_pattern(self) -> float:
        return self.aperture / 2 + self.margin

    @property
    def collar_id(self) -> float:
        return self.shield_od + 2 * self.collar_clearance

    @property
    def collar_od(self) -> float:
        return self.collar_id + 2 * self.collar_wall

    @property
    def standoff_radius(self) -> float:
        """Nominal centre radius of a standoff that just touches the shield."""
        return self.shield_od / 2 + self.standoff_od / 2

    @classmethod
    def load(cls, path: str | Path) -> "Params":
        with open(path, "rb") as f:
            data = tomllib.load(f)
        flat: dict = {}
        for k, v in data.items():
            if isinstance(v, dict):
                flat.update(v)
            else:
                flat[k] = v
        for k in ("standoff_angles", "thumbscrew_angles"):
            if k in flat:
                flat[k] = tuple(flat[k])
        unknown = set(flat) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"unknown parameters in {path}: {sorted(unknown)}")
        return cls(**flat)

    def summary(self) -> dict:
        d = asdict(self)
        d.update(
            pitch_half=self.pitch_half,
            slot_half=self.pitch_half * self.duty,
            bar_half=self.pitch_half * (1 - self.duty),
            pitch_quarter=self.pitch_quarter,
            slot_quarter=self.pitch_quarter * self.duty,
            bar_quarter=self.pitch_quarter * (1 - self.duty),
            r_pattern=self.r_pattern,
            collar_id=self.collar_id,
            collar_od=self.collar_od,
        )
        return d


# ---------------------------------------------------------------------------
# Pattern
# ---------------------------------------------------------------------------


def regions(p: Params) -> dict[str, Polygon]:
    """The three grating regions (before slots are cut into them)."""
    R = p.r_pattern
    disk = Point(0, 0).buffer(R, quad_segs=QUAD_SEGS)
    big = R + 10
    left = disk.intersection(box(-big, -big, -p.main_divider / 2, big))
    upper = disk.intersection(box(p.main_divider / 2, p.quarter_divider / 2, big, big))
    lower = disk.intersection(box(p.main_divider / 2, -big, big, -p.quarter_divider / 2))
    return {"half": left, "upper": upper, "lower": lower}


def _strips(region: Polygon, angle_deg: float, pitch: float, duty: float, phase: float,
            min_len: float) -> list[Polygon]:
    """Cut a family of parallel slots (direction angle_deg) out of region."""
    a = pitch * duty
    span = 200.0
    out = []
    kmax = int(span / pitch) + 2
    for k in range(-kmax, kmax + 1):
        off = k * pitch + phase
        strip = box(-span, off - a / 2, span, off + a / 2)
        strip = affinity.rotate(strip, angle_deg, origin=(0, 0))
        piece = region.intersection(strip)
        if piece.is_empty:
            continue
        geoms = getattr(piece, "geoms", [piece])
        for g in geoms:
            if g.geom_type != "Polygon" or g.area < 1e-6:
                continue
            # length along the slot direction
            if g.area / a < min_len:
                continue
            out.append(g)
    return out


def slots(p: Params) -> dict[str, list[Polygon]]:
    reg = regions(p)
    out = {}
    # Half grating: horizontal slots, a bar centred on y = 0 (phase p/2) so the
    # pattern is symmetric about the quarter divider.
    out["half"] = _strips(reg["half"], 0.0, p.pitch_half, p.duty, p.pitch_half / 2,
                          p.min_slot_length)
    upper = _strips(reg["upper"], p.angle_deg, p.pitch_quarter, p.duty, p.pitch_quarter / 2,
                    p.min_slot_length)
    out["upper"] = upper
    out["lower"] = [affinity.scale(s, 1, -1, origin=(0, 0)) for s in upper]
    return out


def open_area(p: Params) -> dict[str, float]:
    """Open area inside the clear aperture, per region and as a fraction."""
    ap = Point(0, 0).buffer(p.aperture / 2, quad_segs=QUAD_SEGS)
    s = slots(p)
    res = {k: unary_union(v).intersection(ap).area for k, v in s.items()}
    res["total"] = sum(res.values())
    res["fraction"] = res["total"] / ap.area
    return res


# ---------------------------------------------------------------------------
# Plate outline (CNC version and its printed test twin)
# ---------------------------------------------------------------------------


def _polar(r: float, ang_deg: float) -> tuple[float, float]:
    a = math.radians(ang_deg)
    return (r * math.cos(a), r * math.sin(a))


def standoff_slots(p: Params) -> list[Polygon]:
    """Radial slots for the nylon standoffs (the Apertura-style grip)."""
    out = []
    r0 = p.standoff_radius - p.standoff_travel
    r1 = p.standoff_radius + p.standoff_travel
    for ang in p.standoff_angles:
        seg = LineString([_polar(r0, ang), _polar(r1, ang)])
        out.append(seg.buffer(p.standoff_screw / 2, quad_segs=QUAD_SEGS // 4))
    return out


def plate_outline(p: Params) -> Polygon:
    base = Point(0, 0).buffer(p.shield_od / 2 + p.rim_width, quad_segs=QUAD_SEGS)
    lobes = []
    r0 = p.standoff_radius - p.standoff_travel
    r1 = p.standoff_radius + p.standoff_travel
    for ang in p.standoff_angles:
        seg = LineString([_polar(r0 - 6, ang), _polar(r1, ang)])
        lobes.append(seg.buffer(p.standoff_screw / 2 + p.lobe_margin, quad_segs=QUAD_SEGS // 2))
    shape = unary_union([base, *lobes])
    f = p.fillet
    # close (fillet concave corners) then open (round convex corners)
    shape = shape.buffer(f, quad_segs=QUAD_SEGS // 2).buffer(-f, quad_segs=QUAD_SEGS // 2)
    return shape


def plate_2d(p: Params) -> Polygon:
    """Full flat plate: outline minus slots minus standoff slots."""
    cut = unary_union([*sum(slots(p).values(), []), *standoff_slots(p)])
    return plate_outline(p).difference(cut)


# ---------------------------------------------------------------------------
# Analytic aperture for the diffraction simulation
# ---------------------------------------------------------------------------


def aperture_fn(p: Params, regions_wanted=("half", "upper", "lower")):
    """Return f(X, Y) -> bool array, True where light passes.

    Mirrors the shapely geometry (except the tiny min-length fragment filter)
    and is clipped to the telescope's clear aperture.
    """
    import numpy as np

    Rap = p.aperture / 2
    Rpat = p.r_pattern
    t = math.radians(p.angle_deg)

    def f(X, Y):
        R2 = X * X + Y * Y
        inside = (R2 <= Rap * Rap) & (R2 <= Rpat * Rpat)
        out = np.zeros_like(X, dtype=bool)
        if "half" in regions_wanted:
            m = inside & (X < -p.main_divider / 2)
            v = (Y - p.pitch_half / 2) / p.pitch_half
            frac = np.abs(v - np.round(v))
            out |= m & (frac <= p.duty / 2)
        for name, sgn in (("upper", 1), ("lower", -1)):
            if name not in regions_wanted:
                continue
            Ys = sgn * Y
            m = inside & (X > p.main_divider / 2) & (Ys > p.quarter_divider / 2)
            v = (-math.sin(t) * X + math.cos(t) * Ys - p.pitch_quarter / 2) / p.pitch_quarter
            frac = np.abs(v - np.round(v))
            out |= m & (frac <= p.duty / 2)
        return out

    return f
