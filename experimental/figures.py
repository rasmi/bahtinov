"""Pictures for the README.

    uv run experimental/figures.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import masks as M
from bench import Mask, psf

OUT = Path(__file__).resolve().parent / "out"


def sheet(ms, path, dzs, half=45, light=1.5e6, white=1500, nlam=13, dpi=90):
    """One row per mask: its shape, then the star at each defocus (um)."""
    rng = np.random.default_rng(0)
    w = len(dzs) + 1
    fig, ax = plt.subplots(len(ms), w, figsize=(1.9 * w, 2.05 * len(ms)), facecolor="k", squeeze=False)
    for i, (row, (name, cells)) in enumerate(zip(ax, ms.items())):
        m = Mask(cells, name)
        row[0].imshow(m.cells[::4, ::4], cmap="gray", origin="lower")
        row[0].set_title(name, color="w", fontsize=10)
        for a, z in zip(row[1:], dzs):
            e = psf(m, z, half=half, nlam=nlam) * light
            e = rng.poisson(e + 5) - 5 + rng.normal(0, 1.5, e.shape)
            a.imshow(np.arcsinh(np.clip(e, 0, white) / (white / 15)), cmap="gray", origin="lower")
            if i == 0:
                a.set_title(f"{z:+d} µm" if z else "in focus", color="w", fontsize=10)
    for a in ax.flat:
        a.axis("off")
    fig.subplots_adjust(0.005, 0.005, 0.995, 1 - 0.3 / (2.05 * len(ms)), 0.02, 0.12)
    fig.savefig(path, dpi=dpi, facecolor="k")
    plt.close(fig)


STEPS = (-100, -60, -30, 0, 30, 60, 100)
# file name: (title, mask). Each gets its own strip, all at the same exposure.
STRIPS = {
    "known_bahtinov": ("Bahtinov (ours)", M.bahtinov), "known_carey": ("Carey", M.carey),
    "known_ymask": ("Y-mask", M.ymask), "known_tri_bahtinov": ("tri-Bahtinov", M.tri_bahtinov),
    "known_hartmann3": ("3-hole Hartmann", M.hartmann3),
    "zipper": ("Zipper", M.zipper), "zipper_cross": ("Zipper cross", M.zipper_cross),
    "arc": ("Arcs", M.arc), "scissors": ("Scissors", lambda: M.scissors(3)),
    "fork_cross": ("Fork cross", lambda: M.fork_cross(3)), "triangle": ("Triangle", M.triangle),
    "seagull": ("Seagull", M.seagull), "chevron": ("Chevron", M.chevron),
    "bead": ("Bead on a wire", M.bead), "bead_cross": ("Bead cross", M.bead_cross),
    "spiral": ("Spiral", M.spiral), "arc_s": ("S-arcs", M.arc_s),
    "sunburst": ("Sunburst", M.sunburst),
    "trifork_arcs": ("Curved Trifork", lambda: M.tripod(rho=400)),
    "longfork": ("Long-arm Trifork (1°)", M.longfork),
    "dark_lines": ("Dark lines", M.dark_lines), "close_dark_lines": ("Close dark lines", M.close_dark_lines),
    "bold_dark_lines": ("Bold dark lines", M.bold_dark_lines), "four_dark_lines": ("Four dark lines", M.four_dark_lines),
    "vanishing_lines": ("Vanishing lines", M.vanishing_lines),
    "six_degree": ("6° Bahtinov", M.six_degree),
    "five_lines": ("Five lines", M.five_lines),
    "twin_lines": ("Twin lines", M.twin_lines), "close_carey": ("Close Carey", M.close_carey), "narrow": ("Narrow Bahtinov (2°)", M.narrow),
    "four_lines": ("Four lines", M.four_lines),
    "ten_arms": ("Ten arms", lambda: M._wedges(10, 4, 2.55)), "trifork": ("Trifork", M.trifork),
}


def main():
    OUT.mkdir(exist_ok=True)
    for k in sys.argv[1:] or [*STRIPS, "compare", "far"]:
        if k in STRIPS:
            title, f = STRIPS[k]
            sheet({title: f()}, OUT / f"{k}.png", STEPS, nlam=13, dpi=75)
        elif k == "compare":
            sheet({"Bahtinov (ours)": M.bahtinov(), "Trifork (new)": M.trifork()},
                  OUT / "trifork_vs_bahtinov.png", STEPS, dpi=130)
        elif k == "far":
            sheet({"Bahtinov (ours)": M.bahtinov(), "Trifork (new)": M.trifork()},
                  OUT / "far.png", (-1000, -500, -300, 300, 500, 1000), half=65, light=5e6)


if __name__ == "__main__":
    main()
