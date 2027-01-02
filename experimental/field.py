"""The same masks on a bright star in a long exposure: full-length arms.

    python experimental/field.py compare            the comparison picture
    python experimental/field.py web [NAME ..]     pictures for the web page
    python experimental/field.py arms              pictures of the upper arm, from those pictures

bench.py shows the first few hundred microns with the exposure set for the inner
pattern, which is what decides focus. In the field you look at a bright star with
a blown-out core and arms hundreds of pixels long. That needs a wide field and
many wavelengths, or the arms break up into dots. The soft glow around the core is
added by hand to look like the real photo in examples/star_64125.png; it carries
no focus information.
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy import fft as sfft

import bench
from bench import D, F, PX, R, Mask, spectrum

HERE = Path(__file__).resolve().parent
NB, OSB = 1536, 2                 # +-384 camera pixels
DUB = PX / OSB


def blur_filter(seeing=2.5, nb=NB):
    k = sfft.fftfreq(nb, DUB).astype(np.float32)
    k2 = k[:, None] ** 2 + sfft.rfftfreq(nb, DUB)[None, :] ** 2
    sig = seeing * math.pi / 648000 * F / 2.3548
    glow = 0.985 * np.exp(-2 * (math.pi * sig) ** 2 * k2) + 0.015 * np.exp(-2 * math.pi * 0.05 * np.sqrt(k2))
    return glow * np.sinc(k * PX)[:, None] * np.sinc(sfft.rfftfreq(nb, DUB) * PX)[None, :]


def star(mask, dz, nlam=110, nb=NB):
    """Camera pixels, nb/2 x nb/2, as a fraction of the bare aperture's light."""
    img = np.zeros((nb, nb), np.float32)
    for lam, w in zip(*spectrum(nlam)):
        dx = lam * F / (nb * DUB)
        m = int(math.ceil(D / dx)) + 4
        e = np.clip((np.arange(m + 1) - m / 2) * dx / bench.CELL + bench.NC / 2, 0, bench.NC)
        i = np.minimum(e.astype(int), bench.NC - 1)
        t = e - i
        a = mask._ii[i] * (1 - t)[:, None] + mask._ii[i + 1] * t[:, None]
        b = a[:, i] * (1 - t) + a[:, i + 1] * t
        A = np.diff(np.diff(b, axis=0), axis=1) * (bench.CELL / dx) ** 2
        c = (np.arange(m) - m / 2 + 0.5) * dx
        q = np.exp(1j * math.pi * dz * 1e-3 * c ** 2 / (F * F) / lam)
        E = (A * q[:, None] * q[None, :]).astype(np.complex64)
        I = sfft.fft2(E, s=(nb, nb), overwrite_x=True)
        img += (w * dx * dx / (nb * nb) / (math.pi * R * R)) * (I.real ** 2 + I.imag ** 2)
    img = sfft.fftshift(img)
    img = sfft.irfft2(sfft.rfft2(img) * blur_filter(nb=nb), s=(nb, nb))
    return np.maximum(img[::OSB, ::OSB], 0) * OSB * OSB


def look(frac, light=4e8, white=6e4, noise=True, seed=0, stretch=200):
    """Exposure, clipping, noise and stretch -> 0..1."""
    e = frac * light
    if noise:
        rng = np.random.default_rng(seed)
        e = rng.poisson(np.minimum(e, 1e7) + 30) - 30 + rng.normal(0, 3, e.shape)
    return np.arcsinh(np.clip(e, 0, white) / (white / stretch)) / np.arcsinh(stretch)


def _job(a):
    from figures import STRIPS
    name, z = a
    return star(Mask(STRIPS[name][1]()), z)


def compare(names=("known_bahtinov", "trifork", "longfork"), steps=(-100, -50, 0, 50, 100), out="field_trifork_vs_bahtinov.png", half=300):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from multiprocessing import Pool
    from figures import STRIPS
    zs = sorted({abs(z) for z in steps})
    with Pool(4) as pool:
        got = dict(zip([(n, z) for n in names for z in zs], pool.map(_job, [(n, z) for n in names for z in zs], 1)))
    fig, ax = plt.subplots(len(names), len(steps), figsize=(3.4 * len(steps), 3.55 * len(names)), facecolor="k", squeeze=False)
    for row, n in zip(ax, names):
        for a, z in zip(row, steps):
            f = got[n, abs(z)]
            f = f if z >= 0 else np.roll(f[::-1, ::-1], (1, 1), (0, 1))
            a.imshow(look(f)[384 - half:384 + half, 384 - half:384 + half], cmap="gray", origin="lower", vmin=0, vmax=1)
            a.set_title(f"{STRIPS[n][0]}, " + (f"{z:+d} µm" if z else "in focus"), color="w", fontsize=12)
            a.axis("off")
    fig.subplots_adjust(0.003, 0.003, 0.997, 0.95, 0.015, 0.08)
    fig.savefig(HERE / "out" / out, dpi=110, facecolor="k")


WIDE, LONG = 2048, 1.5e9        # +-512 camera pixels; an exposure that shows the long arms


def _web_job(a):
    from PIL import Image
    from figures import STRIPS
    name, z = a
    f = star(Mask(STRIPS[name][1]()), z, 110, WIDE)[12:1012, 12:1012]
    out = HERE / "site" / "star" / name
    out.mkdir(parents=True, exist_ok=True)
    v = look(f, LONG, noise=False)[::-1]
    Image.fromarray(np.round(v * 255).astype(np.uint8)).save(out / f"{z}.webp", quality=95, method=6)
    return name, z


def web(names):
    """0 to +100 um in 10 um steps, 1000 x 1000 camera pixels. The page turns these
    pictures by 180 degrees for the other side of focus."""
    from multiprocessing import Pool
    from figures import STRIPS
    with Pool(4) as pool:
        for name, z in pool.imap(_web_job, [(n, z) for n in names or STRIPS for z in range(0, 101, 10)]):
            if z == 100:
                print(name, flush=True)


def arms(names=("known_bahtinov", "dark_lines", "six_degree", "five_lines", "twin_lines"), steps=(-50, -20, 0, 20, 50), out="arms.png"):
    """out/arms.png and out/dark_lines_variations.png: the upper arm, 60 to 460 pixels from the star, from web()."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    from figures import STRIPS
    fig, ax = plt.subplots(len(names), len(steps), figsize=(3.2 * len(steps), 4.35 * len(names)), facecolor="k")
    for row, n in zip(ax, names):
        for a, z in zip(row, steps):
            f = np.asarray(Image.open(HERE / "site" / "star" / n / f"{abs(z)}.webp").convert("L"))
            f = f if z >= 0 else np.roll(f[::-1, ::-1], (-1, 1), (0, 1))
            a.imshow(f[39:439, 350:651], cmap="gray", vmin=0, vmax=255)
            a.set_title(f"{STRIPS[n][0]}, " + (f"{z:+d} µm" if z else "in focus"), color="w", fontsize=11)
            a.axis("off")
    fig.subplots_adjust(0.003, 0.003, 0.997, 0.98, 0.015, 0.06)
    fig.savefig(HERE / "out" / out, dpi=110, facecolor="k")


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare()
    elif sys.argv[1] == "arms":
        arms()
        arms(("dark_lines", "close_dark_lines", "bold_dark_lines", "four_dark_lines", "vanishing_lines"), out="dark_lines_variations.png")
    else:
        web(sys.argv[2:])
