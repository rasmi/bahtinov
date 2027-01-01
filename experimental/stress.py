"""Stress tests that the plain bench leaves out.

    python stress.py air|faint|range|errors MASK [MASK ...]

air     frozen air turbulence: how much one instant of 2.5" seeing fools each mask
faint   how faint a star still gives the right direction
range   does the reading stay on the right side far from focus
errors  what badly cut slots do to the zero point
"""

import sys

import numpy as np

import masks as M
from bench import (D, DU, F, N, OS, PX, CELL, Mask, blur, derivs, psf, raw_psf)

HALF = 128


class Reader:
    """Matched filter: weighted fit of the image change per um of defocus, with
    position, brightness, seeing and sky fitted at the same time."""

    def __init__(self, mask, nlam=7, floor=3e-6):
        self.I0, ds = derivs(mask, nlam=nlam)
        w = 1 / np.sqrt(self.I0 + floor)
        A = np.stack([(d * w).ravel() for d in ds], 1)
        s = np.sqrt((A * A).sum(0))
        self.g = (np.linalg.pinv(A / s)[0] / s[0]).reshape(self.I0.shape) * w

    def __call__(self, img):
        return float((self.g * (img - self.I0)).sum())


def screen(rng, r0=44.0, n=512, dx=0.4, outer=20000.0):
    """von Karman phase screen as path difference (mm); tip and tilt are kept."""
    k = np.fft.fftfreq(n, dx)
    k2 = k[:, None] ** 2 + k[None, :] ** 2 + outer ** -2
    amp = np.sqrt(0.0229 * r0 ** (-5 / 3) * k2 ** (-11 / 6)) / (n * dx)
    amp[0, 0] = 0
    z = rng.normal(size=(n, n)) + 1j * rng.normal(size=(n, n))
    return (np.fft.ifft2(z * amp) * n * n).real * 550e-6 / (2 * np.pi)


def air(names, count=24):
    from scipy.ndimage import map_coordinates
    for name in names:
        m = Mask(getattr(M, name)())
        rd = Reader(m, nlam=5)
        got = []
        for i in range(count):
            s = screen(np.random.default_rng(i))
            c0 = (np.arange(512) - 255.5) * 0.4
            yy, xx = np.meshgrid(c0, c0, indexing="ij")
            d = yy ** 2 + xx ** 2 <= (D / 2) ** 2
            A = np.stack([np.ones(d.sum()), yy[d], xx[d]], 1)
            q = np.linalg.lstsq(A, s[d], rcond=None)[0]
            s = s - q[0] - q[1] * yy - q[2] * xx          # remove image motion
            r2 = yy[d] ** 2 + xx[d] ** 2
            true = np.polyfit(r2, s[d], 1)[0] * 2 * F * F * 1e3    # real defocus in it, um

            def phase(c):
                u = c / 0.4 + 255.5
                return map_coordinates(s, np.meshgrid(u, u, indexing="ij"), order=1, mode="nearest")
            img = blur(raw_psf(m, 0, nlam=5, phase=phase), 1e-3)
            o = N // 2
            img = img[o - HALF * OS:o + HALF * OS:OS, o - HALF * OS:o + HALF * OS:OS] * OS * OS
            got.append((rd(img), true))
        g, t = np.array(got).T
        a = np.polyfit(t, g, 1)
        print(f"air    {name:14s} reading scatter per instant {g.std():5.1f} um "
              f"(air's own defocus {t.std():4.1f}); not explained by it {np.std(g - np.polyval(a, t)):5.1f} um", flush=True)


def faint(names, dz=40.0, trials=4000):
    for name in names:
        m = Mask(getattr(M, name)())
        rd = Reader(m, nlam=7)
        I = psf(m, dz, nlam=7)
        signal = rd(I) - rd(rd.I0)
        out = []
        for ph in (3e3, 1e4, 3e4, 1e5):
            # matched filter tuned for sky-limited stars
            sd = np.sqrt(((rd.g / ph) ** 2 * (I * ph + 5 + 1.5 ** 2)).sum())
            out.append(f"{ph:.0e}: {sd * dz / signal:6.1f}")
        print(f"faint  {name:14s} reading error (um) by star light  " + "  ".join(out), flush=True)


def far(names):
    for name in names:
        m = Mask(getattr(M, name)())
        rd = Reader(m, nlam=7)
        zs = (-1000, -500, -200, -100, -50, 50, 100, 200, 500, 1000)
        print(f"range  {name:14s} " + " ".join(f"{z:+d}:{rd(psf(m, z, nlam=7)):+.0f}" for z in zs), flush=True)


def errors(names):
    """Slots 0.15 mm too wide or narrow, and a rough edge of +-0.1 mm."""
    from scipy.ndimage import binary_dilation, binary_erosion, gaussian_filter
    for name in names:
        cells = getattr(M, name)()
        rd = Reader(Mask(cells), nlam=7)
        k = np.ones((3, 3), bool)
        rough = gaussian_filter(np.random.default_rng(1).normal(size=cells.shape), 10)
        rough = rough / rough.std() * 0.1
        soft = gaussian_filter(cells.astype(float), 4)
        grown = {"wide": binary_dilation(cells, k, 2), "narrow": binary_erosion(cells, k, 2),
                 "rough": soft + rough > 0.5}
        print(f"errors {name:14s} " + "  ".join(
            f"{n}: {rd(psf(Mask(c), 0, nlam=7)):+.2f} um" for n, c in grown.items()), flush=True)


def optics(names, rms=0.03):
    """A scope that is not perfect: each aberration at `rms` waves (550 nm),
    at the worst of 12 orientations. Reading should stay at zero."""
    import math
    fams = {"astigmatism": lambda r, a: math.sqrt(6) * r ** 2 * np.cos(2 * a),
            "coma": lambda r, a: math.sqrt(8) * (3 * r ** 3 - 2 * r) * np.cos(a),
            "trefoil": lambda r, a: math.sqrt(8) * r ** 3 * np.cos(3 * a),
            "spherical": lambda r, a: math.sqrt(5) * (6 * r ** 4 - 6 * r ** 2 + 1)}
    for name in names:
        m = Mask(getattr(M, name)())
        rd = Reader(m, nlam=5)
        out = []
        for fam, z in fams.items():
            worst = 0
            for rot in ([0] if fam == "spherical" else np.radians(np.arange(0, 180, 30))):
                def phase(c):
                    y, x = np.meshgrid(c, c, indexing="ij")
                    return rms * 550e-6 * z(np.hypot(x, y) / (D / 2), np.arctan2(y, x) - rot)
                worst = max(worst, abs(rd(psf(m, 0, nlam=5, phase=phase))))
            out.append(f"{fam} {worst:5.1f}")
        print(f"optics {name:14s} false focus reading (um) for {rms} waves rms: " + "  ".join(out), flush=True)


if __name__ == "__main__":
    dict(air=air, optics=optics, faint=faint, range=far, errors=errors)[sys.argv[1]](sys.argv[2:])
