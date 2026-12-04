"""Fraunhofer diffraction simulation of the mask on the telescope.

Polychromatic (450-650 nm, flat spectrum, like a mono camera with an L filter),
with defocus and a Gaussian seeing blur, sampled onto camera pixels.

Uses:
  * render a preview of the star image at several focus offsets;
  * measure, for each grating separately, where its spike sits, and from that
    the offset of the centre spike from the X crossing per micron of defocus;
  * compare the spike brightness along the centre spike and the X spikes.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.ndimage import gaussian_filter

from mask import Params, aperture_fn

N = 4096  # FFT size
OVERSAMPLE = 3  # simulation samples per camera pixel
WAVELENGTHS_NM = np.arange(450, 651, 20)  # enough for spike positions
WAVELENGTHS_FINE_NM = np.arange(450, 651, 4)  # smooth spectra for pictures


def psf(p: Params, defocus_um: float, regions=("half", "upper", "lower"),
        seeing_arcsec: float = 2.0, wavelengths_nm=WAVELENGTHS_NM) -> tuple[np.ndarray, float]:
    """Return (image, du_mm). image is normalised to total open-area power."""
    du = p.pixel_um / OVERSAMPLE * 1e-3  # mm per sample in the focal plane
    f = p.focal_length
    fn = aperture_fn(p, regions)
    img = np.zeros((N, N))
    for lam_nm in wavelengths_nm:
        lam = lam_nm * 1e-6  # mm
        dx = lam * f / (N * du)  # pupil sample, mm
        M = int(math.ceil(p.aperture / dx)) + 4
        if M > N // 2:
            raise ValueError("pupil undersampled; reduce pixel size or raise N")
        c = (np.arange(M) - M / 2 + 0.5) * dx
        X, Y = np.meshgrid(c, c)
        A = fn(X, Y).astype(np.complex128)
        if defocus_um:
            W = (defocus_um * 1e-3) * (X * X + Y * Y) / (2 * f * f)
            A *= np.exp(2j * np.pi * W / lam)
        n_open = np.count_nonzero(A)
        F = np.fft.fft2(A, s=(N, N))
        I = np.abs(F) ** 2
        I *= n_open * dx * dx / I.sum()
        img += np.fft.fftshift(I)
    if seeing_arcsec:
        fwhm_mm = seeing_arcsec * math.pi / 180 / 3600 * f
        img = gaussian_filter(img, fwhm_mm / 2.3548 / du)
    return img, du


def to_pixels(img: np.ndarray) -> np.ndarray:
    k = OVERSAMPLE
    n = img.shape[0] // k * k
    return img[:n, :n].reshape(n // k, k, n // k, k).sum(axis=(1, 3))


def coords(n: int, du: float):
    c = (np.arange(n) - n // 2) * du
    return np.meshgrid(c, c)  # note: row index = y (image y grows downward in arrays)


def spike_offset(img: np.ndarray, du: float, angle_deg: float, s_range=(0.2, 1.2),
                 w_win=0.06) -> float:
    """Signed lateral position (mm) of a spike whose *slots* run along angle_deg.

    The spike runs along the slot normal; we measure its position along the
    slot direction t, i.e. return w such that the spike is the line t.q = w.
    """
    X, Y = coords(img.shape[0], du)
    # Array rows go +y downward after fftshift? FFT image of a real-space
    # pupil keeps orientation (both axes); we keep the same convention as the
    # pupil grid (row index increases with y), so no flip is needed.
    t = math.radians(angle_deg)
    tx, ty = math.cos(t), math.sin(t)
    nx, ny = -math.sin(t), math.cos(t)
    s = X * nx + Y * ny
    w = X * tx + Y * ty
    sel = (np.abs(s) >= s_range[0]) & (np.abs(s) <= s_range[1]) & (np.abs(w) <= w_win)
    wt = img[sel]
    return float((wt * w[sel]).sum() / wt.sum())


def focus_offset(p: Params, defocus_um: float) -> dict:
    """Offset of the centre spike from the X crossing (mm), measured per grating."""
    th = p.angle_deg
    imgs = {r: psf(p, defocus_um, (r,), seeing_arcsec=0)[0] for r in ("half", "upper", "lower")}
    du = p.pixel_um / OVERSAMPLE * 1e-3
    wc = spike_offset(imgs["half"], du, 0.0)
    wu = spike_offset(imgs["upper"], du, th)
    wl = spike_offset(imgs["lower"], du, -th)
    t = math.radians(th)
    A = np.array([[math.cos(t), math.sin(t)], [math.cos(t), -math.sin(t)]])
    xi, yi = np.linalg.solve(A, [wu, wl])
    return {"centre_x": wc, "x_cross": float(xi), "y_cross": float(yi),
            "offset": wc - float(xi)}


def predicted_offset(p: Params, defocus_um: float) -> float:
    """Geometric prediction from the open-area centroids (see DESIGN.md)."""
    from shapely.geometry import Point
    from shapely.ops import unary_union
    from mask import slots

    ap = Point(0, 0).buffer(p.aperture / 2, quad_segs=128)
    s = slots(p)
    cen = {k: unary_union(v).intersection(ap).centroid for k, v in s.items()}
    k = defocus_um * 1e-3 / p.focal_length
    t = math.radians(p.angle_deg)
    # image of a sub-aperture centred at c shifts by -k*c (inverted image).
    wc = -k * cen["half"].x
    wu = -k * (math.cos(t) * cen["upper"].x + math.sin(t) * cen["upper"].y)
    wl = -k * (math.cos(t) * cen["lower"].x - math.sin(t) * cen["lower"].y)
    A = np.array([[math.cos(t), math.sin(t)], [math.cos(t), -math.sin(t)]])
    xi, _ = np.linalg.solve(A, [wu, wl])
    return wc - xi


def spike_profiles(p: Params, defocus_um: float = 0.0, w_win=0.02):
    """Mean brightness along the centre spike and along one X spike."""
    img, du = psf(p, defocus_um)
    X, Y = coords(img.shape[0], du)
    out = {}
    for name, ang in (("centre", 0.0), ("x", p.angle_deg)):
        t = math.radians(ang)
        s = X * -math.sin(t) + Y * math.cos(t)
        w = X * math.cos(t) + Y * math.sin(t)
        sel = np.abs(w) <= w_win
        bins = np.linspace(0, 2.4, 121)
        idx = np.digitize(np.abs(s[sel]), bins)
        prof = np.bincount(idx, weights=img[sel], minlength=len(bins) + 1)[1:len(bins)]
        cnt = np.bincount(idx, minlength=len(bins) + 1)[1:len(bins)]
        out[name] = (0.5 * (bins[1:] + bins[:-1]), prof / np.maximum(cnt, 1))
    return out
