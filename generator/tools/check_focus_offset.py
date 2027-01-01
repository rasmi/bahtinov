"""Check focus_offset.py against simulated camera frames with known defocus.

    uv run generator/tools/check_focus_offset.py        # under a minute

Each frame is the simulated star, turned by a camera angle, exposed until the
core saturates, with noise, and cut to 8 bits. The true offset is the one
build.py --sim wrote to summary.json, from images of each grating on its own.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, rotate

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))
import simulate  # noqa: E402
from focus_offset import DEFAULT_CONFIG, PatternError, measure, sensitivity  # noqa: E402
from mask import Params  # noqa: E402

p = Params.load(DEFAULT_CONFIG)
WAVELENGTHS = np.arange(450, 651, 10)  # fine enough for smooth spikes

# (defocus um, camera angle deg, exposure)
FRAMES = [(0, 0, 1), (30, 7, 0.3), (-100, 25, 1), (300, -12, 1)]


def check(i: int, slope: float) -> tuple[str, float]:
    d, angle, exposure = FRAMES[i]
    rng = np.random.default_rng(i)
    img, _ = simulate.psf(p, d, seeing_arcsec=2.5, wavelengths_nm=WAVELENGTHS)
    if angle:
        img = rotate(img, angle, reshape=False, order=1)
    pix = simulate.to_pixels(img)
    # Exposure 1 puts about 30 counts on the spikes 300 px from the star.
    c = pix.shape[0] // 2
    yy, xx = np.indices(pix.shape) - c
    ring = np.hypot(xx, yy)
    ref = np.percentile(pix[(ring > 290) & (ring < 310)], 99)
    counts = pix / ref * 30 * exposure
    halo = gaussian_filter(np.minimum(counts, 5000), 25) * 0.3
    frame = counts + halo + 3
    frame = rng.poisson(frame * 4) / 4 + rng.normal(0, 1.5, frame.shape)
    frame = np.clip(np.round(frame), 0, 255)
    truth = slope * d / p.pixel_um
    label = f"defocus {d:+4d} um, camera {angle:+3d} deg, exposure {exposure}"
    try:
        r = measure(frame, p.angle_deg)
    except PatternError as e:
        return f"{label}: {e}", np.inf
    err = r.offset_px - truth
    return (f"{label}: offset {r.offset_px:+.2f} ± {r.sigma_px:.2f} px, true {truth:+.2f}, "
            f"error {err:+.2f}, {int((frame >= 255).sum())} saturated px"), abs(err)


def main() -> int:
    summary = json.loads((ROOT / "output" / p.name / "summary.json").read_text())
    # Positive defocus moves the centre spike left in the simulated image.
    slope = -summary["sensitivity"]["simulated_um_per_100um"] / 100
    print(f"offset per um of defocus: simulated {abs(slope):.4f}, formula {sensitivity(p):.4f}")
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        results = list(pool.map(check, range(len(FRAMES)), [slope] * len(FRAMES)))
    for text, _ in results:
        print(text)
    ok = all(err < 0.3 for _, err in results)
    print("ok" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
