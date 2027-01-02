"""Scoreboard: one line per mask.

    python score.py NAME [NAME ...]        names from masks.py; default: all below

software  best possible error (um) from one frame of a faint star
glance    defocus (um) at which the picture first looks lopsided (bench.glance)
"""

import sys

import masks as M
from bench import Mask, crlb, derivs, glance, threshold

ALL = {
    "bahtinov": M.bahtinov, "bahtinov_classic": M.bahtinov_classic, "carey": M.carey, "ymask": M.ymask,
    "tri_bahtinov": M.tri_bahtinov, "hartmann3": M.hartmann3,
    "zipper": M.zipper, "zipper_cross": M.zipper_cross, "arc": M.arc, "scissors": lambda: M.scissors(3),
    "fork_cross": lambda: M.fork_cross(3), "triangle": M.triangle, "seagull": M.seagull,
    "chevron": M.chevron, "bead": M.bead, "trifork": M.trifork, "longfork": M.longfork,
    "trifork_arcs": lambda: M.tripod(rho=400), "dark_lines": M.dark_lines, "close_dark_lines": M.close_dark_lines, "bold_dark_lines": M.bold_dark_lines,
    "four_dark_lines": M.four_dark_lines, "vanishing_lines": M.vanishing_lines,
    "six_degree": M.six_degree, "five_lines": M.five_lines,
    "twin_lines": M.twin_lines, "close_carey": M.close_carey, "narrow": M.narrow,
    "four_lines": M.four_lines, "ten_arms": lambda: M._wedges(10, 4, 2.55),
}
Z = (10, 20, 30, 45, 60, 90)

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        m = Mask(ALL[n]())
        g = glance(m, Z, nlam=7)
        print(f"{n:17s} software {crlb(*derivs(m, nlam=7), 5e5):6.2f}   glance {threshold(Z, g):5.0f}", flush=True)
