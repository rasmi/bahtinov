"""How much the long arms of a bright star change with focus.

    python experimental/arms.py [MASK ...] [--z 20]

Compares the upper arm(s) at the same distance on either side of focus (+z and -z),
which is also the difference between the left and right sides of a mirror-symmetric
mask. For several distances from the star it prints

  gap     how much larger a gap between two neighboring lines is on one side, in %
          (0 if the lines have merged or a different number is visible)
  bright  how much brighter a line is on one side, in %
"""

import argparse
from multiprocessing import Pool

import numpy as np
from scipy.ndimage import map_coordinates

import masks as M
from bench import Mask
from field import WIDE, star

ANGLES = np.arange(-25, 25, 0.02)          # degrees from the vertical
TAN = np.tan(np.radians(ANGLES))


def profile(img, s, band=5):
    """Brightness against angle, averaged along the arms around `s` pixels from the star."""
    c = img.shape[0] // 2
    return sum(map_coordinates(img, [np.full(TAN.size, c + y), c + y * TAN], order=3)
               for y in range(s - band, s + band + 1))


def peaks(p, floor):
    i = np.flatnonzero((p[1:-1] > p[:-2]) & (p[1:-1] >= p[2:]) & (p[1:-1] > floor)) + 1
    return i


def compare(a, b, s):
    p, q = profile(a, s), profile(b, s)
    floor = 0.2 * max(p.max(), q.max())
    i, j = peaks(p, floor), peaks(q, floor)
    gap = bright = 0.0
    if len(i) == len(j) and len(i) > 1:
        g, h = np.diff(TAN[i]), np.diff(TAN[j])
        r = float(np.max(np.maximum(g / h, h / g)) - 1)
        gap = r if r < 2 else 0.0                    # more: two lines on one side, one on the other
    for k in i:
        n = j[np.abs(TAN[j] - TAN[k]) * s < 3]
        if len(n):
            r = p[k] / q[n].max()
            bright = max(bright, max(r, 1 / r) - 1)
    return gap, bright


def job(a):
    name, z = a
    m = Mask(getattr(M, name)())
    f = star(m, z, 110, WIDE)
    return name, [compare(f, np.roll(f[::-1, ::-1], (1, 1), (0, 1)), s) for s in DIST]


DIST = (150, 200, 250, 300, 350, 400, 450)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("masks", nargs="*", default=["bahtinov", "trifork", "longfork", "carey", "twin_lines", "narrow", "four_lines", "close_carey"])
    ap.add_argument("--z", type=float, default=20)
    o = ap.parse_args()
    print(f"{o.z:g} um out of focus; gap % / bright %, by distance from the star in pixels")
    print(f"{'':13s}" + "".join(f"{s:>11d}" for s in DIST))
    with Pool(4) as pool:
        for name, r in pool.imap(job, [(n, o.z) for n in o.masks]):
            print(f"{name:13s}" + "".join(f"{100 * g:6.0f}/{100 * b:<4.0f}" for g, b in r), flush=True)
