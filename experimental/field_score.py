"""How lopsided the stretched, bright-star picture looks.

    python field_score.py "M.bahtinov()" "M.trifork()" ...

Like bench.glance, but on the picture as displayed: blown-out pixels are ignored,
brightness runs 0 (black) to 1 (white), and three exposures
and three stretches (2 = nearly linear, 200 = strong) are tried.
Prints the defocus (um) where some spot first differs by 0.15 from its
upside-down twin, with the best centring.
"""

import sys

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter, shift
from scipy.optimize import minimize

import masks as M
from bench import Mask, threshold
from field import look, star

Z = (10, 20, 40, 80)
LIGHT = [(l, k) for k in (2, 15, 200) for l in (4e6, 4e7, 4e8)]      # star light, stretch


def score(mask, level=0.15):
    got = {l: [] for l in LIGHT}
    for z in Z:
        f = star(mask, z, nlam=70)[184:585, 184:585]         # centre pixel is 200
        for l in LIGHT:
            a = look(f, l[0], noise=False, stretch=l[1], white=l[0] / 100 if l[0] < 1e7 else 6e4)
            hot = binary_dilation(a >= 0.999, iterations=2)
            a = gaussian_filter(a, 0.7)
            ok = ~(hot | hot[::-1, ::-1])

            def worst(s):
                b = shift(a, s, order=1)[::-1, ::-1]
                return np.abs(shift(a, s, order=1) - b)[ok].max()
            r = min((minimize(worst, s0, method="Nelder-Mead", options=dict(maxiter=25, initial_simplex=np.array(s0) + np.array([[0, 0], [.3, 0], [0, .3]])))
                     for s0 in ((0., 0.), (0., -z / 120), (0., z / 120))), key=lambda r: r.fun)
            got[l].append(r.fun)
    return {l: (threshold(Z, np.array(v), level), np.round(v, 2)) for l, v in got.items()}


if __name__ == "__main__":
    for e in sys.argv[1:]:
        s = score(Mask(eval(e)))
        print(f"{e:24s} " + "  ".join(f"{l[0]:.0e}/{l[1]}: {t:3.0f}" for l, (t, v) in s.items()), flush=True)
