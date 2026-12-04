"""Render simulated star images through the mask (writes PNGs)."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mask import Params
from simulate import psf, to_pixels, WAVELENGTHS_FINE_NM


def stretch(img: np.ndarray, sat: float = 3000.0) -> np.ndarray:
    """Imitate a saturated focusing exposure: scale so the core clips hard."""
    ref = np.percentile(img, 99.99)
    return np.clip(np.arcsinh(img / ref * sat) / np.arcsinh(sat), 0, 1)


def render(p: Params, defocus_list, out: Path, half_px: int = 220, title: str = "",
           seeing: float = 2.5):
    fig, axes = plt.subplots(1, len(defocus_list), figsize=(3.6 * len(defocus_list), 4.0),
                             facecolor="black")
    for ax, d in zip(np.atleast_1d(axes), defocus_list):
        img, _ = psf(p, d, seeing_arcsec=seeing, wavelengths_nm=WAVELENGTHS_FINE_NM)
        pix = to_pixels(img)
        c = pix.shape[0] // 2
        crop = pix[c - half_px:c + half_px, c - half_px:c + half_px]
        ax.imshow(stretch(crop), cmap="gray", origin="lower", interpolation="nearest")
        ax.set_title(f"defocus {d:+.0f} µm", color="white", fontsize=11)
        ax.axis("off")
    if title:
        fig.suptitle(title, color="white", fontsize=12)
    fig.tight_layout()
    fig.savefig(out, dpi=150, facecolor="black")
    plt.close(fig)


if __name__ == "__main__":
    cfg = sys.argv[1]
    outdir = Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    p = Params.load(cfg)
    render(p, [-150, -60, 0, 60, 150], outdir / "sim_focus_series.png",
           title=f"{p.name}: simulated star, {p.focal_length:.0f} mm f/"
                 f"{p.focal_length / p.aperture:.2f}, {p.pixel_um} µm pixels, 2\" seeing")
