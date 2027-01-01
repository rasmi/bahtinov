"""Test bench: every mask gets the same telescope, star, seeing, camera and noise.

A mask is a boolean picture of the pupil at 0.05 mm per cell (True = open).
`psf` turns it into a star image on camera pixels, `crlb` says how well focus
can be read from that image.

Scope and camera: AP Stowaway 92 mm f/6.65, 4.42 um pixels (SmartEye PNG).
Light: 400-700 nm with a mono-sensor-like response. Seeing: 2.5" FWHM.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import fft as sfft

F = 612.0          # focal length, mm
D = 92.0           # clear aperture, mm
R = D / 2
PX = 4.42e-3       # camera pixel, mm
OS = 3             # simulation samples per pixel
DU = PX / OS
N = 1536           # FFT size -> +-256 camera pixels
CELL = 0.05        # mask picture cell, mm
NC = 1880          # cells across (94 mm)
CFZ = 59.0         # critical focus zone half width, um (2.44 lambda N^2)

_c = (np.arange(NC) - NC / 2 + 0.5) * CELL
GX, GY = np.meshgrid(_c, _c)      # x right, y up (row index grows with y)
DISK = GX ** 2 + GY ** 2 <= R * R


def spectrum(n=13):
    """Wavelengths (mm) and photon weights: 400-700 nm, peak near 530 nm."""
    lam = np.linspace(400, 700, 2 * n + 1)[1::2]
    w = np.exp(-0.5 * ((lam - 530) / 110) ** 2)
    edge = 1 / (1 + np.exp(-(lam - 410) / 6)) / (1 + np.exp((lam - 690) / 6))
    w = w * edge
    return lam * 1e-6, w / w.sum()


class Mask:
    """Area-samples a mask picture onto the pupil grid each wavelength needs."""

    def __init__(self, open_cells, name=""):
        self.name = name
        self.cells = (open_cells & DISK) if open_cells.dtype == bool else open_cells * DISK
        self.open = float(self.cells.sum() / DISK.sum())
        ii = np.zeros((NC + 1, NC + 1))
        ii[1:, 1:] = np.cumsum(np.cumsum(self.cells.astype(float), 0), 1)
        self._ii = ii
        self._cache = {}

    def pupil(self, lam):
        if lam not in self._cache:
            dx = lam * F / (N * DU)
            m = int(math.ceil(D / dx)) + 4
            e = (np.arange(m + 1) - m / 2) * dx
            p = np.clip(e / CELL + NC / 2, 0, NC)
            i = np.minimum(p.astype(int), NC - 1)
            t = p - i
            a = self._ii[i] * (1 - t)[:, None] + self._ii[i + 1] * t[:, None]
            b = a[:, i] * (1 - t) + a[:, i + 1] * t
            A = np.diff(np.diff(b, axis=0), axis=1) * (CELL / dx) ** 2
            c = 0.5 * (e[1:] + e[:-1])
            self._cache[lam] = (A.astype(np.float32), c)
        return self._cache[lam]


_k = sfft.fftfreq(N, DU)
_K2 = _k[:, None] ** 2 + sfft.rfftfreq(N, DU)[None, :] ** 2
_PIXMTF = np.sinc(_k * PX)[:, None] * np.sinc(sfft.rfftfreq(N, DU) * PX)[None, :]


def blur(img, seeing_arcsec):
    """Seeing (Gaussian) and the camera pixel's own averaging."""
    sig = seeing_arcsec * math.pi / 648000 * F / 2.3548
    H = np.exp(-2 * (math.pi * sig) ** 2 * _K2) * _PIXMTF
    return sfft.irfft2(sfft.rfft2(img, workers=4) * H, s=(N, N), workers=4)


def raw_psf(mask, defocus_um, nlam=13, phase=None, spec=None):
    """Unblurred image on the fine grid. Sums to the mask's open fraction."""
    img = np.zeros((N, N))
    lams, ws = spec if spec else spectrum(nlam)
    for lam, w in zip(lams, ws):
        A, c = mask.pupil(lam)
        r2 = c[:, None] ** 2 + c[None, :] ** 2
        W = defocus_um * 1e-3 * r2 / (2 * F * F)     # path, mm
        if phase is not None:
            W = W + phase(c)
        E = A * np.exp(2j * math.pi * W / lam)
        I = np.abs(sfft.fft2(E, s=(N, N), workers=4)) ** 2
        dx = lam * F / (N * DU)
        # Parseval: sum(I) = N^2 sum|A|^2, and |A|^2 area = open area
        img += w * I * dx * dx / (N * N) / (math.pi * R * R)
    return sfft.fftshift(img)


def psf(mask, defocus_um, seeing=2.5, half=128, **kw):
    """Star image on camera pixels, (2*half)^2, as a fraction of the light that
    the bare aperture would collect."""
    img = blur(raw_psf(mask, defocus_um, **kw), seeing)
    c = N // 2
    s = img[c - half * OS:c + half * OS:OS, c - half * OS:c + half * OS:OS]
    return np.maximum(s, 0) * OS * OS      # blur() already averages over a pixel


def derivs(mask, seeing=2.5, at=0.0, h=15.0, **kw):
    """Image and its derivatives: defocus (per um), x, y (per px), flux,
    seeing, background."""
    I0 = psf(mask, at, seeing, **kw)
    dz = (psf(mask, at + h, seeing, **kw) - psf(mask, at - h, seeing, **kw)) / (2 * h)
    gy, gx = np.gradient(I0)
    ds = (psf(mask, at, seeing * 1.05, **kw) - I0) / (0.05 * seeing)
    return I0, [dz, gx, gy, I0, ds, np.ones_like(I0)]


def _bound(var, ds):
    J = np.array([[np.sum(a * b / var) for b in ds] for a in ds])
    s = np.sqrt(np.diag(J))
    return math.sqrt(np.linalg.inv(J / np.outer(s, s))[0, 0]) / s[0]


def crlb(I0, ds, photons, sky=5.0, read=1.5, well=50000.0):
    """Best possible focus error (um, 1 sigma) for software reading one frame.
    `photons` is what the bare aperture would collect. Saturated pixels are dropped."""
    e = I0 * photons + sky
    ok = e < well
    dd = [d[ok] * photons for d in ds[:5]] + [ds[5][ok]]
    return _bound(e[ok] + read ** 2, dd)


def eye(I0, ds, photons, sky=5.0, read=1.5, well=50000.0, jnd=0.04):
    """Focus error for a model eye looking at the stretched picture.
    The picture is asinh-stretched to black..white and the eye adds its own noise,
    `jnd` of full brightness per pixel, so faint or subtle changes do not help.
    Best over a range of stretches. A proxy, not a measured human."""
    e = I0 * photons
    noise = math.sqrt(sky + read ** 2)
    best = np.inf
    for white in np.geomspace(20 * noise, well, 10):
        for soft in (white / 3, white / 30):
            k = math.asinh(white / soft)
            ok = e < white
            g = 1 / (soft * k * np.sqrt(1 + (e / soft) ** 2))      # slope of the stretch
            var = (g * g * (e + noise ** 2) + jnd ** 2)[ok]
            dd = [(d * photons * g)[ok] for d in ds[:5]] + [g[ok]]
            best = min(best, _bound(var, dd))
    return best


def asym(mask, dz=30.0, seeing=2.5, **kw):
    """How much of the light is out of place: |I(q) - I(-q)| summed over the
    image, per light collected by the bare aperture. Zero at focus for any mask."""
    a, b = psf(mask, dz, seeing, **kw), psf(mask, -dz, seeing, **kw)
    return float(np.abs(a - b).sum()) / 2


def glance(mask, dzs=(10, 20, 30, 45, 60, 90), seeing=2.5, core=10, eye_px=0.7, **kw):
    """What a glance has to go on. In focus the picture looks the same turned
    upside down (true of any mask). This returns, per defocus, the largest
    difference between the picture and its upside-down self, as a fraction of the
    brightest part of the pattern outside the star core. The best-matching centre
    is used, so a plain shift of the whole star does not count."""
    from scipy.ndimage import gaussian_filter
    from scipy.optimize import minimize
    n = 128
    c = np.arange(-n, n)
    far = np.hypot(c[:, None], c[None, :]) > core
    kx = 2 * np.pi * np.fft.fftfreq(2 * n)
    out = []
    for dz in dzs:
        a = gaussian_filter(psf(mask, dz, seeing, **kw), eye_px)
        b = gaussian_filter(psf(mask, -dz, seeing, **kw), eye_px)     # = a turned 180 deg
        top = a[far].max()
        fb = np.fft.fft2(b)

        def worst(s):
            m = np.fft.ifft2(fb * np.exp(-1j * (kx[:, None] * s[0] + kx[None, :] * s[1]))).real
            return np.abs(a - m)[far].max() / top
        r = min((minimize(worst, s0, method="Nelder-Mead", options=dict(xatol=.01, fatol=1e-3, initial_simplex=np.array(s0) + np.array([[0, 0], [.4, 0], [0, .4]])))
                 for s0 in ((0., 0.), (0., dz / 60), (0., -dz / 60))), key=lambda r: r.fun)
        out.append(r.fun)
    return np.array(out)


def threshold(dzs, vals, level=0.25):
    """Defocus (um) where the glance cue first reaches `level`."""
    v = np.concatenate([[0], vals])
    z = np.concatenate([[0], dzs])
    i = int(np.argmax(v >= level))
    return float("inf") if v.max() < level else float(z[i - 1] + (level - v[i - 1]) / (v[i] - v[i - 1]) * (z[i] - z[i - 1]))
