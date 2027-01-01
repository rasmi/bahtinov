"""Measure focus from a star image taken through the mask.

    uv run generator/focus_offset.py star.png
    uv run generator/focus_offset.py *.png --pixel-um 4.42
    uv run generator/focus_offset.py star.png --star 1387,1123 --plot fit.png

Finds the brightest star (or the one at --star), fits a straight line to each
of its three spikes, and reports how far the centre spike passes from the point
where the two X spikes cross. That offset is zero at focus and grows linearly
with defocus (DESIGN.md section 3.3). Saturated pixels are ignored, so a
blown-out core is fine as long as the spikes outside it are not.

Reads PNG, JPEG and TIFF, and FITS with `uv run --extra fits`. --pixel-um is the
size of one pixel of the image you pass in, so scale it if the camera or an app
resized the picture (4.42 for SmartEye PNGs, see DESIGN.md section 3.5).
"""

from __future__ import annotations

import argparse
import io
import math
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

from mask import Params

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "configs" / "stowaway92.toml"
WAVELENGTH_UM = 0.55
BIN = 8  # px along the spike averaged into one position measurement
STEP = 0.5  # px between samples across the spike
# Random noise alone gives ± 0.01 px on a bright star, but fitting different
# stretches of the same real spikes moves the answer by about this much.
SYSTEMATIC_PX = 0.1


class PatternError(Exception):
    """No usable three-spike pattern at the chosen star."""


# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------


def _essential_png(data: bytes) -> bytes:
    """Keep only the chunks that hold the picture.

    Some apps blank a photo's location without fixing the metadata checksum,
    and Pillow then refuses the whole file.
    """
    out, i = [data[:8]], 8
    while i + 12 <= len(data):
        n = struct.unpack(">I", data[i:i + 4])[0]
        if data[i + 4:i + 8] in (b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"):
            out.append(data[i:i + 12 + n])
        i += 12 + n
    return b"".join(out)


def load(path: str | Path) -> np.ndarray:
    """Return the image as a 2D float array (colour channels averaged)."""
    path = Path(path)
    if path.suffix.lower() in (".fit", ".fits", ".fts"):
        try:
            from astropy.io import fits
        except ImportError:
            raise SystemExit("reading FITS needs astropy: use `uv run --extra fits`")
        a = np.squeeze(np.asarray(fits.getdata(path), dtype=float))
        return a.mean(axis=0) if a.ndim == 3 else a
    from PIL import Image

    data = path.read_bytes()
    if data.startswith(b"\x89PNG"):
        data = _essential_png(data)
    im = Image.open(io.BytesIO(data))
    if im.mode in ("P", "RGBA", "LA", "CMYK"):
        im = im.convert("RGB")
    a = np.asarray(im, dtype=float)
    return a.mean(axis=2) if a.ndim == 3 else a


# ---------------------------------------------------------------------------
# Spike fitting
# ---------------------------------------------------------------------------


@dataclass
class Line:
    """Points (x0, y0) + s*(ux, uy) + w*(-uy, ux), with w = a + b*s on the spike."""

    x0: float
    y0: float
    ux: float
    uy: float
    a: float = 0.0
    b: float = 0.0
    cov: np.ndarray | None = None
    n: int = 0

    def at(self, s, w):
        return self.x0 + s * self.ux - w * self.uy, self.y0 + s * self.uy + w * self.ux

    @property
    def angle(self) -> float:
        """Direction of the fitted spike in image coordinates, degrees."""
        return math.degrees(math.atan2(self.uy, self.ux) + math.atan(self.b))

    def homogeneous(self, a=None, b=None) -> tuple[float, float, float]:
        """(nx, ny, c) with nx*x + ny*y = c on the line, n a unit vector."""
        a = self.a if a is None else a
        b = self.b if b is None else b
        px, py = self.at(0.0, a)
        dx, dy = self.ux - b * self.uy, self.uy + b * self.ux
        m = math.hypot(dx, dy)
        nx, ny = -dy / m, dx / m
        return nx, ny, nx * px + ny * py


def find_star(img: np.ndarray) -> tuple[float, float]:
    """Centre of the brightest star.

    The blur is wide enough to merge a saturated core with the equally
    saturated first-order images on either side of it.
    """
    smooth = gaussian_filter(img, 25)
    y, x = np.unravel_index(int(smooth.argmax()), smooth.shape)
    return float(x), float(y)


def find_angles(img: np.ndarray, x: float, y: float, theta: float) -> float:
    """Direction (degrees, 0-180) of the centre spike: the middle of three
    bright directions spaced theta apart."""
    phi = np.arange(0, 180, 0.25)
    r = np.concatenate([np.arange(60, 400, 2.0), -np.arange(60, 400, 2.0)])
    P, R = np.meshgrid(np.radians(phi), r)
    v = map_coordinates(img, [y + R * np.sin(P), x + R * np.cos(P)], order=1, cval=0.0)
    prof = np.sqrt(np.clip(v, 0, None)).mean(axis=0)
    prof = gaussian_filter(prof, 4, mode="wrap")
    prof = np.clip(prof - np.median(prof), 0, None)
    noise = 1.48 * float(np.median(np.abs(prof[prof > 0] - np.median(prof[prof > 0]))))
    k = int(round(theta / 0.25))
    arms = np.stack([prof, np.roll(prof, k), np.roll(prof, -k)])
    best = int(np.prod(arms, axis=0).argmax())
    if arms[:, best].min() < 3 * noise:
        raise PatternError("no clear three-spike pattern here; use a brighter star or a longer exposure")
    return float(phi[best])


def fit_line(img, sat, line: Line, s_min: float, s_max: float, half: float) -> Line:
    """Refit a line from the spike's centroid in short bins on both sides."""
    edges = np.arange(s_min, s_max - BIN + 1, BIN)
    starts = np.concatenate([edges, -edges - BIN])
    w = np.arange(-half, half + STEP / 2, STEP)
    S = starts[:, None, None] + np.arange(BIN)[None, :, None] + 0.5
    W = w[None, None, :] + line.a + line.b * S
    X, Y = line.at(S, W)
    h, wd = img.shape
    inside = ((X >= 0) & (X <= wd - 1) & (Y >= 0) & (Y <= h - 1)).all(axis=(1, 2))
    v = map_coordinates(img, [Y, X], order=1, cval=0.0)
    hot = map_coordinates(sat, [Y, X], order=1, cval=0.0).max(axis=(1, 2)) > 0
    prof = v.mean(axis=1)

    edge = np.abs(w) >= half - 2
    bg = np.stack([prof[:, edge & (w < 0)].mean(axis=1), prof[:, edge & (w > 0)].mean(axis=1)])
    slope = (bg[1] - bg[0]) / (2 * (half - 1))
    prof = prof - bg.mean(axis=0)[:, None] - slope[:, None] * w

    # Gaussian-windowed centroid, iterated until the window sits on the spike.
    c = np.zeros(len(prof))
    sig = 2.5
    for _ in range(12):
        g = np.exp(-((w - c[:, None]) ** 2) / (2 * sig * sig))
        flux = (g * prof).sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            step = 2 * (g * prof * (w - c[:, None])).sum(axis=1) / flux
        c = np.clip(c + np.nan_to_num(step), -half, half)

    # Not a plain median: skies clipped to black would make the noise look like zero.
    rms = np.sqrt((prof[:, edge] ** 2).mean(axis=1))
    noise = max(float(np.percentile(rms[inside], 80)) if inside.any() else 0.0, 1e-9)
    snr = prof.max(axis=1) / noise
    good = inside & ~hot & (flux > 0) & (snr > 8) & (np.abs(c) < half - 2)
    s = starts + BIN / 2
    pos = c + line.a + line.b * s
    err = np.hypot(3.0 / np.maximum(snr, 1e-9), 0.1)
    for _ in range(6):
        if (good & (s > 0)).sum() < 4 or (good & (s < 0)).sum() < 4:
            raise PatternError("a spike is too faint, clipped or too short to fit on both sides")
        A = np.stack([np.ones(good.sum()), s[good]], axis=1) / err[good, None]
        cov = np.linalg.inv(A.T @ A)
        a, b = cov @ A.T @ (pos[good] / err[good])
        res = (pos - a - b * s) / err
        scale = max(1.48 * float(np.median(np.abs(res[good]))), 1e-3)
        keep = good & (np.abs(res) < 4 * scale)
        if keep.sum() == good.sum():
            break
        good = keep
    chi2 = float((res[good] ** 2).sum() / max(good.sum() - 2, 1))
    return Line(line.x0, line.y0, line.ux, line.uy, float(a), float(b), cov * chi2, int(good.sum()))


def s_start(half: float, theta: float) -> float:
    """Distance from the star where neighbouring spikes leave each other's window."""
    return (half + 4) / math.sin(math.radians(theta))


def _offset(hc, h1, h2) -> tuple[float, float, float]:
    """Crossing of h1 and h2, and the signed distance from it to line hc."""
    x, y = np.linalg.solve([h1[:2], h2[:2]], [h1[2], h2[2]])
    return hc[2] - hc[0] * x - hc[1] * y, float(x), float(y)


@dataclass
class Result:
    offset_px: float  # + = centre spike right of the crossing (below, if it runs sideways)
    sigma_px: float
    cross: tuple[float, float]
    lines: list[Line]  # centre, X, X
    arm_angles: tuple[float, float]  # measured angle from each X spike to the centre spike


def measure(img: np.ndarray, theta: float = 18.0, star=None) -> Result:
    img = img - np.median(img)
    peak = img.max()
    clipped = img >= 0.97 * peak
    sat = clipped.astype(float) if clipped.sum() > 5 else np.zeros_like(img)
    x, y = star or find_star(img)
    phi = find_angles(img, x, y, theta)
    lines = []
    for d in (0.0, theta, -theta):
        t = math.radians(phi + d)
        lines.append(Line(x, y, math.cos(t), math.sin(t)))
    # Lock on near the star with a wide window, then follow each spike outwards.
    # If the spikes are saturated near the star, lock on further out.
    reach = float(max(img.shape))
    ranges = [250.0, 400.0, 700.0, reach]
    while True:
        try:
            first = [fit_line(img, sat, ln, s_start(11, theta), ranges[0], 11) for ln in lines]
            break
        except PatternError:
            if len(ranges) == 1:
                raise
            ranges.pop(0)
    lines = first
    for s_max in ranges[1:] + [reach, reach]:
        lines = [fit_line(img, sat, ln, s_start(8, theta), s_max, 8) for ln in lines]

    hs = [ln.homogeneous() for ln in lines]
    # Point the centre spike's normal to the right (or down, if it runs sideways).
    nx, ny, _ = hs[0]
    sign = 1.0 if (nx if abs(nx) >= abs(ny) else ny) > 0 else -1.0
    off, cx, cy = _offset(*hs)
    var = 0.0
    for i, ln in enumerate(lines):
        eps = (1e-3, 1e-6)
        grad = []
        for da, db in ((eps[0], 0), (0, eps[1])):
            h2 = list(hs)
            h2[i] = ln.homogeneous(ln.a + da, ln.b + db)
            grad.append((_offset(*h2)[0] - off) / (da or db))
        g = np.array(grad)
        var += float(g @ ln.cov @ g)
    arms = tuple(abs(ln.angle - lines[0].angle) for ln in lines[1:])
    if any(abs(a - theta) > 1.5 for a in arms):
        raise PatternError(f"spike angles {arms[0]:.1f} and {arms[1]:.1f} deg, expected {theta:.1f}")
    return Result(sign * off, math.hypot(math.sqrt(var), SYSTEMATIC_PX), (cx, cy), lines, arms)


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def sensitivity(p: Params) -> float:
    """Offset per unit of defocus (DESIGN.md section 3.3)."""
    n = p.focal_length / p.aperture
    return 2 / (3 * math.pi) / n * (2 + math.tan(math.radians(p.angle_deg)))


def report(name: str, r: Result, p: Params, pixel_um: float) -> str:
    off, sig = r.offset_px * pixel_um, r.sigma_px * pixel_um
    k = sensitivity(p)
    zone = 2.44 * WAVELENGTH_UM * (p.focal_length / p.aperture) ** 2
    ux, uy = r.lines[0].ux, r.lines[0].uy
    side = ("right" if off > 0 else "left") if abs(uy) >= abs(ux) else ("below" if off > 0 else "above")
    side = f"{side} of" if side in ("left", "right") else side
    d, ds = abs(off) / k, sig / k
    if d + 2 * ds <= zone:
        verdict = "in focus"
    elif d - 2 * ds > zone:
        verdict = "out of focus"
    else:
        verdict = "too close to call"
    return "\n".join([
        f"{name}",
        f"  offset   {abs(r.offset_px):.2f} ± {r.sigma_px:.2f} px, centre spike {side} the X crossing",
        f"           {abs(off):.2f} ± {sig:.2f} µm at {pixel_um} µm per pixel",
        f"  defocus  {d:.0f} ± {ds:.0f} µm; critical focus zone is ±{zone:.0f} µm: {verdict}",
        f"  check    X spikes at {r.arm_angles[0]:.2f} and {r.arm_angles[1]:.2f} deg "
        f"(mask: {p.angle_deg:g}), crossing at ({r.cross[0]:.1f}, {r.cross[1]:.1f})",
    ])


def plot(img: np.ndarray, r: Result, out: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2), facecolor="black")
    cx, cy = r.cross
    bg, top = np.median(img), img.max()
    # Left panel only: smooth lightly, turn the sky noise black, then brighten the
    # faint ends of the spikes. The fit itself uses the untouched pixels.
    soft = gaussian_filter(img, 1)
    near = soft[max(0, int(cy) - 400):int(cy) + 400, max(0, int(cx) - 400):int(cx) + 400]
    sky = np.median(near)
    black = sky + 3 * 1.48 * np.median(np.abs(near - sky))
    shown = np.arcsinh(np.clip((soft - black) / (top - black), 0, 1) * 50) / math.asinh(50)
    for ax, half, title in zip(axes, (400, 40), ("Fitted spikes", "Where the lines cross")):
        if half > 100:
            ax.imshow(shown, cmap="gray", interpolation="nearest")
        else:
            # The image as taken, darkened so the lines stand out over the core.
            ax.imshow(img, cmap="gray", interpolation="nearest", vmin=bg, vmax=bg + 2.5 * (top - bg))
        for ln, col in zip(r.lines, ("#ff5a4f", "#4fb3ff", "#4fb3ff")):
            s = np.array([-3.0, 3.0]) * half
            x, y = ln.at(s, ln.a + ln.b * s)
            ax.plot(x, y, color=col, lw=0.8 if half > 100 else 1.8)
        ax.set_xlim(cx - half, cx + half)
        ax.set_ylim(cy + half, cy - half)
        ax.set_title(f"{title} ({2 * half} px wide)", color="white", fontsize=11)
        ax.axis("off")
    fig.suptitle(f"Centre spike offset {r.offset_px:+.2f} ± {r.sigma_px:.2f} px", color="white")
    fig.tight_layout()
    fig.savefig(out, dpi=130, facecolor="black")
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("images", nargs="+")
    ap.add_argument("--config", default=DEFAULT_CONFIG, help="mask config (default: stowaway92)")
    ap.add_argument("--pixel-um", type=float, help="size of one image pixel (default: from the config)")
    ap.add_argument("--star", help="X,Y of the star to use, in pixels (default: the brightest)")
    ap.add_argument("--plot", help="save a picture of the fit (one image only)")
    args = ap.parse_args()
    if args.plot and len(args.images) > 1:
        ap.error("--plot takes one image")
    try:
        star = tuple(float(v) for v in args.star.split(",")) if args.star else None
        if star and len(star) != 2:
            raise ValueError
    except ValueError:
        ap.error("--star must be X,Y")
    p = Params.load(args.config)
    failed = False
    for path in args.images:
        img = load(path)
        try:
            r = measure(img, p.angle_deg, star)
        except PatternError as e:
            print(f"{path}\n  could not measure: {e}", file=sys.stderr)
            failed = True
            continue
        print(report(path, r, p, args.pixel_um or p.pixel_um))
        if args.plot:
            plot(img, r, args.plot)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
