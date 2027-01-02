"""Mask library. Every function returns a boolean pupil picture (see bench.py)."""

import numpy as np

from bench import GX as X, GY as Y, R

T = np.deg2rad


def lines(u, pitch, duty=0.5, phase=0.5):
    """Open slots wherever the coordinate u falls in the open part of a period."""
    v = u / pitch - phase
    return np.abs(v - np.round(v)) <= duty / 2


def grating(angle, pitch, duty=0.5, phase=0.5, x0=0.0, y0=0.0):
    """Straight slots running along `angle` degrees. Spike is perpendicular."""
    t = T(angle)
    return lines(-np.sin(t) * (X - x0) + np.cos(t) * (Y - y0), pitch, duty, phase)


# --- what exists already -----------------------------------------------------

def bahtinov(p=3.4, ratio=0.75, th=18.0, gap=True):
    g = 1.3 if gap else 0
    return ((X < -g) & grating(0, p)) | \
        ((X > g) & (Y > g) & grating(th, p * ratio)) | \
        ((X > g) & (Y < -g) & grating(-th, p * ratio))


def bahtinov_classic():
    return bahtinov(ratio=1.0, th=20.0)


def carey(p=3.4, a=6.0, b=5.0):
    g = 1.3
    return ((X < -g) & (Y > g) & grating(a, p)) | ((X < -g) & (Y < -g) & grating(-a, p)) | \
        ((X > g) & (Y > g) & grating(b, p)) | ((X > g) & (Y < -g) & grating(-b, p))


def ymask(w=4.0, th=20.0):
    """Chris Lord's Y: three opaque bars, everything else open."""
    bar = (np.abs(Y) < w / 2) & (X < 0)
    for s in (1, -1):
        t = T(s * th)
        bar |= (np.abs(-np.sin(t) * X + np.cos(t) * Y) < w / 2) & (X > 0)
    return ~bar


def hartmann3(r=13.0, d=30.0):
    o = np.zeros_like(X, bool)
    for a in (90, 210, 330):
        o |= (X - d * np.cos(T(a))) ** 2 + (Y - d * np.sin(T(a))) ** 2 < r * r
    return o


def scheiner(r=18.0, d=27.0):
    return ((X - d) ** 2 + Y ** 2 < r * r) | ((X + d) ** 2 + Y ** 2 < r * r)


def tri_bahtinov(p=3.4, th=18.0):
    """Six sectors: three radial-ish half sectors, each split like a Bahtinov."""
    az = np.rad2deg(np.arctan2(Y, X)) % 360
    o = np.zeros_like(X, bool)
    for k in range(3):
        a = 120 * k
        d = (az - a + 180) % 360 - 180
        o |= (np.abs(d) < 30) & grating(a, p)
        d2 = (az - a - 180 + 180) % 360 - 180
        o |= (d2 > 0) & (d2 < 30) & grating(a + th, p)
        o |= (d2 <= 0) & (d2 > -30) & grating(a - th, p)
    return o


def open_aperture():
    return np.ones_like(X, bool)


# --- new ideas ---------------------------------------------------------------

def zipper(p=5.1, order=2, gap=1.3, hole=0.0, duty=0.5):
    """One spike, two gratings. Left half has pitch p, right half p/order, with the
    slots all parallel. At 50 % duty the left half lights orders 1, 3, 5 and the
    right half fills the gap at 2 (and 6, 10). Defocus slides the two sets of
    dashes opposite ways, so a straight dashed line staggers."""
    return ((X < -max(gap, hole)) & grating(0, p, duty)) | \
        ((X > max(gap, hole)) & grating(0, p / order, 0.5))


def zipper_cross(p=5.1, order=2, gap=1.3):
    """Two zippers at right angles, on four wedges."""
    lr = np.abs(X) > np.abs(Y) + gap
    tb = np.abs(Y) > np.abs(X) + gap
    return (lr & (X < 0) & grating(0, p)) | (lr & (X > 0) & grating(0, p / order)) | \
        (tb & (Y < 0) & grating(90, p)) | (tb & (Y > 0) & grating(90, p / order))


def zipper_wedge(p=5.1, order=2, half=45.0):
    """Zipper cut down to two wedges, whose centroids sit further out."""
    az = np.abs(np.rad2deg(np.arctan2(Y, np.abs(X))))
    return (az < half) & zipper(p, order)


def arc(rho=600.0, p=3.4, duty=0.5):
    """All slots are parallel arcs of radius rho. The spike turns into a bow-tie
    whose waist slides along it by defocus * rho / F."""
    return lines(Y - X ** 2 / (2 * rho), p, duty)


def arc_s(rho=600.0, p=3.4):
    """Left and right halves curve opposite ways: two waists that part company."""
    return ((X < -1) & arc(rho, p)) | ((X > 1) & arc(-rho, p))


def scissors(a=5.0, p=3.4, gap=1.3):
    """Two gratings only. The crossing of two nearly parallel spikes slides."""
    return ((X < -gap) & grating(-a, p)) | ((X > gap) & grating(a, p))


def seagull(L=90.0, p=3.4):
    """Slots fan out from a point L to the left, so pitch grows across the mask.
    Defocus bends the spike into a V."""
    return lines(np.arctan2(Y, X + L) * L, p)


def triangle(p=3.4):
    """Three sectors with radial slots: three spikes that open into a triangle
    which points up on one side of focus and down on the other."""
    az = np.rad2deg(np.arctan2(Y, X)) % 360
    o = np.zeros_like(X, bool)
    for k in range(3):
        d = (az - 120 * k + 180) % 360 - 180
        o |= (np.abs(d) < 58) & grating(120 * k, p)
    return o


def sunburst(p=3.0, k=3, amp=0.5):
    """Continuous triangle: slot direction varies as a caustic (deltoid) needs."""
    r, az = np.hypot(X, Y), np.arctan2(Y, X)
    return lines(r * np.cos(k * az) * amp + Y, p)


def spiral(n=40, twist=1.0):
    r, az = np.hypot(X, Y) + 1e-9, np.arctan2(Y, X)
    return lines(az * n / (2 * np.pi) + twist * n / (2 * np.pi) * np.log(r / R), 1.0)


def chevron(a=15.0, p=3.4, gap=1.3):
    """Left: slots at 0. Right: V slots, arms split above and below the axis."""
    return ((X < -gap) & (Y > 0) & grating(a, p)) | ((X < -gap) & (Y < 0) & grating(-a, p)) | \
        ((X > gap) & (Y > 0) & grating(a, p)) | ((X > gap) & (Y < 0) & grating(-a, p))


def bead(p=3.4, hole=0.0, gap=1.3, duty=0.5, hole2=None):
    """Bead on a wire. One side is a grating and draws a straight line; the other
    side is simply open and draws a bright dot. In focus the dot sits on the
    line. Found by the optimizer (it left one half of the mask open)."""
    h2 = hole if hole2 is None else hole2
    return ((X < -max(gap, hole)) & grating(0, p, duty)) | (X > max(gap, h2))


def bead2(ps=(3.4, 5.1), hole=0.0, gap=1.3, edge=0.0):
    """Bead on a wire whose grating mixes pitches, so the wire has no gaps."""
    left = np.zeros_like(X, bool)
    band = np.floor((Y + R) / (2 * R / (2 * len(ps)))).astype(int)
    band = np.where(band < len(ps), band, 2 * len(ps) - 1 - band)   # mirror in y
    for k, p in enumerate(ps):
        left |= (band == k) & grating(0, p)
    return ((X < -max(gap, hole)) & left) | (X > max(gap, hole))


def bead_cross(p=3.4, gap=1.3):
    """Two wires at right angles through one bead: wedges left and bottom are
    gratings, the other half is open."""
    l = (X < -np.abs(Y) - gap)
    b = (Y < -np.abs(X) - gap)
    o = (X + Y > 2 * gap)
    return (l & grating(0, p)) | (b & grating(90, p)) | o


def bead_bahtinov(p=3.4, th=18.0, gap=1.3, w=12.0):
    """Bahtinov whose outer right edge is open, to show where the star is."""
    return bahtinov(p, th=th) & (X < R - w) | (X > R - w)


def wedge(a=1.0, p=3.4, gap=1.3, hole=0.0):
    """Scissors with a very small angle: two lines that part slowly."""
    return scissors(a, p, max(gap, hole))


def forks(a=5.0, p=2.55, hole=6.0, mid=None):
    """Scissors plus a narrow open window in the middle for the star dot."""
    o = scissors(a, p, hole)
    return o | ((np.abs(X) < hole - 1.3) if mid is None else mid)


def _wedges(n, tilt, p, gap=1.3, rho=None, hole=0.0, phase=0.5):
    """n equal wedges with near-radial slots, tilted +tilt, -tilt, +tilt ...
    With rho the slots are arcs instead (their tilt grows with radius)."""
    az = np.rad2deg(np.arctan2(Y, X))
    o = np.zeros_like(X, bool)
    for j in range(n):
        a = 360.0 / n * j
        sgn = 1 if j % 2 == 0 else -1
        c, s = np.cos(T(a)), np.sin(T(a))
        u, v = c * X + s * Y, -s * X + c * Y        # along / across the wedge
        side = u * np.sin(np.pi / n) - np.abs(v) * np.cos(np.pi / n)   # mm inside the wedge
        if rho:
            g = lines(v - sgn * u * u / (2 * rho), p, phase=phase)
        else:
            t = T(sgn * tilt)
            g = lines(-np.sin(t) * u + np.cos(t) * v, p, phase=phase)
        o |= (side > gap / 2) & (u > hole) & g
    return o


def tripod(tilt=4.0, p=2.55, **kw):
    """Three pairs of scissors at 60 degrees. In focus: six equal forked arms.
    Out of focus, alternate arms fuse and brighten, so a Y lights up. It points
    up on one side of focus and down on the other."""
    return _wedges(6, tilt, p, **kw)


def fork_cross(tilt=4.0, p=2.55, gap=1.3):
    """Two pairs of scissors at 90 degrees: two neighbouring arms fuse."""
    o = np.zeros_like(X, bool)
    for a, sgn in ((0, 1), (180, -1), (90, 1), (270, -1)):
        c, s = np.cos(T(a)), np.sin(T(a))
        u, v = c * X + s * Y, -s * X + c * Y
        t = T(sgn * tilt)
        o |= (u > np.abs(v) + gap) & lines(-np.sin(t) * u + np.cos(t) * v, p)
    return o


def trifork(tilt=3.5, p=2.55, gap=1.3):
    """The pick of this study: tripod() with a 3.5 degree tilt."""
    return tripod(tilt, p, gap=gap)


def longfork(tilt=1.0, p=2.55, gap=1.3):
    """Trifork for bright stars. The smaller tilt keeps the two lines of an arm
    touching far from the star, where the arm is not blown out."""
    return tripod(tilt, p, gap=gap)


def fan(left, right, p=2.55, hole=0.0, gap=1.3, rows=1):
    """Lines at any small angles you like. `left` and `right` list the tilts, in
    degrees, used on each half of the mask, one horizontal band per tilt. Out of
    focus, all lines from the left half move one way and all from the right half
    the other way. `hole` closes a strip of that half width down the middle, so
    the light comes only from the sides, where the lines move most."""
    o = np.zeros_like(X, bool)
    x0 = max(gap / 2, hole)
    for side, tilts in ((-1, left), (1, right)):
        ymax = np.sqrt(R * R - x0 * x0)
        n = len(tilts) * rows
        # bands of equal open area
        ys = np.linspace(-ymax, ymax, 4001)
        a = np.cumsum(np.sqrt(R * R - ys ** 2) - x0)
        edge = np.interp(np.arange(n + 1) / n * a[-1], a, ys)
        edge[0], edge[-1] = -R, R
        for k in range(n):
            lo, hi = edge[k] + gap / 2 * (k > 0), edge[k + 1] - gap / 2 * (k < n - 1)
            o |= (side * X > x0) & (Y > lo) & (Y < hi) & grating(tilts[k % len(tilts)], p, y0=(lo + hi) / 2)
    return o



def narrow(th=2.0, p=2.55):
    """A Bahtinov whose outer lines are only 2 degrees from the middle one, so the
    gaps are small and a small shift changes them a lot."""
    return bahtinov(p, 1.0, th)


def four_lines(a=2.0, p=2.55):
    """Four lines at equal angles. Lines 1 and 3 come from the left half, 2 and 4
    from the right, so out of focus they move into pairs."""
    return fan([-1.5 * a, 0.5 * a], [-0.5 * a, 1.5 * a], p)


def close_carey(th=8.0, e=0.6, p=2.55, hole=0.0):
    """A Carey mask whose two X shapes differ by only `e` degrees, so they look like
    one X. Out of focus, the two lines in each arm on one side merge into a thin
    bright line, and on the other side they separate into a wide dim one."""
    return fan([-th - e / 2, th + e / 2], [-th + e / 2, th - e / 2], p, hole)


def twin_lines(th=1.5, e=0.4, p=2.55):
    """close_carey() with its arms only 3 degrees apart, for the far ends of long arms.
    Each arm is two lines side by side. Out of focus, one gets thin and bright and the
    line right next to it gets wide and dim."""
    return close_carey(th, e, p)


def _turning(side, bands, p, hole, gap):
    """Half a mask whose slots turn gradually, from the middle to the top and bottom,
    through the angles in `bands`, in degrees: [(first, last), ..]. It draws filled wedges
    of light, equally bright at every angle, instead of lines."""
    x0 = max(gap / 2, hole)
    ys = np.linspace(0, R, 2001)
    w = np.maximum(np.sqrt(np.maximum(R * R - ys ** 2, 0)) - x0, 0)
    area = np.concatenate([[0], np.cumsum(w[1:] + w[:-1])])
    at = np.cumsum([0] + [abs(b - a) for a, b in bands])
    xc, sy, ay = side * (0.45 * R + x0 / 2), np.sign(Y), np.abs(Y)
    y0 = ay.copy()                                   # height of this slot at x = xc
    for _ in range(12):
        u = np.interp(y0, ys, area / area[-1]) * at[-1]
        tilt = np.select([u <= q for q in at[1:]],
                         [a + np.sign(b - a) * (u - q) for (a, b), q in zip(bands, at)], bands[-1][1])
        y0 = ay - (X - xc) * np.tan(T(tilt))
    return (side * X > x0) & (ay > gap / 2) & lines(y0, p)


def dark_lines(a=2.5, g=0.1, p=1.7, hole=8.0, gap=1.0):
    """A Bahtinov with almost no gaps. The left half draws a middle wedge of light and
    the right half draws a wedge on each side of it, `g` degrees away. In focus there are
    two equal dark lines between them. Out of focus the middle wedge slides sideways:
    one dark line closes and the other opens."""
    return _turning(-1, [(a - g / 2, 0.0)], p, hole, gap) | _turning(1, [(a + g / 2, 2 * a)], p, hole, gap)


def close_dark_lines():
    """Dark lines in a band half as wide: twice as bright, with the dark lines closer together."""
    return dark_lines(1.25, 0.15)


def bold_dark_lines():
    """Dark lines with wider gaps, which are easy to see in focus too."""
    return dark_lines(1.7, 0.4)


def vanishing_lines():
    """Dark lines whose wedges overlap slightly, so that the light is even in focus. Out of
    focus there is a dark line on one side and a bright line on the other."""
    return dark_lines(1.25, -0.03)


def four_dark_lines(a=1.0, g=0.1, p=1.7, hole=8.0, gap=1.0):
    """Five wedges, from the left and right half in turn, with four dark lines between them.
    Out of focus the first and third get darker and the second and fourth close, or the reverse."""
    h = g / 2
    return (_turning(-1, [(0.0, a - h), (3 * a + h, 4 * a)], p, hole, gap)
            | _turning(1, [(a + h, 3 * a - h)], p, hole, gap))


def six_degree(th=6.0, p=1.7, hole=12.0):
    """A Bahtinov with the outer lines 6 degrees from the middle one, and a closed strip
    down the middle of the mask so that the lines move further."""
    return fan([0.0], [-th, th], p, hole)


def five_lines(a=6.0, p=1.7, hole=12.0):
    """Five lines, 6 degrees apart, from the left and right half in turn. Out of focus
    the gaps become wide, narrow, wide, narrow."""
    return fan([-2 * a, 0.0, 2 * a], [-a, a], p, hole)
