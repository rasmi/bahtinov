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

The slot layout is computed with shapely (for the drawing, SVG and open-area
numbers) and rebuilt with exact arcs in CadQuery (build.py) for the CAD files.
The diffraction simulation uses the analytic aperture_fn() below.
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, asdict
from pathlib import Path

from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

QUAD_SEGS = 128  # segments per quarter circle for curved edges (~0.01 mm chord error at r=60)


@dataclass
class Params:
    # --- Telescope -------------------------------------------------------
    name: str = "stowaway92"
    focal_length: float = 612.0  # mm, AP 92 f/6.65
    aperture: float = 92.0  # mm, clear aperture
    shield_od: float = 114.0  # mm, OD of the dew shield's black end ring (what a cap grips)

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

    # --- Printed cap (plate + friction-fit collar) ----------------------
    plate_thickness_print: float = 2.4
    collar_wall: float = 2.6
    collar_height: float = 10.0  # how far the dew shield slides in
    # grip = "felt": a plain bore lined with self-adhesive felt, copied from the
    #                AP dust cap (known to fit). grip = "ribs": no felt, flexible
    #                ribs sized from shield_od.
    grip: str = "felt"
    felt_bore_diameter: float = 115.5  # AP dust cap's bare-metal inner diameter
    felt_thickness: float = 1.0  # self-adhesive felt, uncompressed, incl. adhesive
    bore_clearance: float = 0.4  # ribs only: radial gap between bore wall and shield
    rib_count: int = 12
    rib_radius: float = 1.2  # ribs are vertical half-cylinders
    rib_interference: float = 0.15  # radial squeeze of each rib on the shield
    entry_chamfer: float = 2.0  # lead-in at the open end (also tapers the ribs)
    test_ring_height: float = 10.0
    front_edge_radius: float = 1.5  # rounded outer front edge, like the AP cap

    # --- CNC from the existing dust cap ----------------------------------
    # MEASURE THESE on the actual cap. Placeholders until then.
    cap_measured: bool = False
    cap_face_thickness: float = 2.0  # thickness of the flat face
    cap_inner_diameter: float = 112.4  # inside of the skirt, felt to felt
    cap_outer_diameter: float = 116.0  # outside of the skirt
    cap_inner_depth: float = 20.0  # rim of the skirt to the inside of the face
    fixture_clearance: float = 0.15  # radial gap, fixture puck to the felt
    fixture_lift: float = 0.5  # puck is this much taller than the inner depth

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
    def bore_diameter(self) -> float:
        if self.grip == "felt":
            return self.felt_bore_diameter
        return self.shield_od + 2 * self.bore_clearance

    @property
    def rib_tip_diameter(self) -> float:
        return self.shield_od - 2 * self.rib_interference

    @property
    def collar_od(self) -> float:
        return self.bore_diameter + 2 * self.collar_wall

    @classmethod
    def load(cls, path: str | Path) -> "Params":
        with open(path, "rb") as f:
            data = tomllib.load(f)
        flat: dict = {}
        for k, v in data.items():
            if k == "checks":  # limits for tools/check_design.py, not part of the model
                continue
            if isinstance(v, dict):
                flat.update(v)
            else:
                flat[k] = v
        if flat.get("grip", "felt") not in ("felt", "ribs"):
            raise ValueError("grip must be 'felt' or 'ribs'")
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
            bore_diameter=self.bore_diameter,
            rib_tip_diameter=self.rib_tip_diameter,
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
