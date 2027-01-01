"""The same masks on a bright star in a long exposure: full-length arms.

    python experimental/field.py compare            the comparison picture
    python experimental/field.py web NAME [NAME..]  sprites for the web page
    python experimental/field.py arm [NAME..]       the same for the enlarged arm
    python experimental/field.py arms               out/arms.png, from those sprites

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


def blur_filter(seeing=2.5):
    k = sfft.fftfreq(NB, DUB).astype(np.float32)
    k2 = k[:, None] ** 2 + sfft.rfftfreq(NB, DUB)[None, :] ** 2
    sig = seeing * math.pi / 648000 * F / 2.3548
    glow = 0.985 * np.exp(-2 * (math.pi * sig) ** 2 * k2) + 0.015 * np.exp(-2 * math.pi * 0.05 * np.sqrt(k2))
    return glow * np.sinc(k * PX)[:, None] * np.sinc(sfft.rfftfreq(NB, DUB) * PX)[None, :]


def star(mask, dz, nlam=110):
    """Camera pixels, 768 x 768, as a fraction of the bare aperture's light."""
    img = np.zeros((NB, NB), np.float32)
    for lam, w in zip(*spectrum(nlam)):
        dx = lam * F / (NB * DUB)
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
        I = sfft.fft2(E, s=(NB, NB), overwrite_x=True)
        img += (w * dx * dx / (NB * NB) / (math.pi * R * R)) * (I.real ** 2 + I.imag ** 2)
    img = sfft.fftshift(img)
    img = sfft.irfft2(sfft.rfft2(img) * blur_filter(), s=(NB, NB))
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


def arms(names=("known_bahtinov", "trifork", "close_carey", "narrow", "four_lines"), steps=(-50, -20, 0, 20, 50)):
    """out/arms.png, from the pictures made by arm()."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    from figures import STRIPS
    fig, ax = plt.subplots(len(names), len(steps), figsize=(2.9 * len(steps), 3.1 * len(names)), facecolor="k")
    for row, n in zip(ax, names):
        strip = np.asarray(Image.open(HERE / "site" / "arm" / f"{n}.webp").convert("L"))
        for a, z in zip(row, steps):
            k = (z + 100) // 10 * 120
            a.imshow(strip[k:k + 120], cmap="gray", vmin=0, vmax=255, interpolation="bicubic")
            a.set_title(f"{STRIPS[n][0]}, " + (f"{z:+d} µm" if z else "in focus"), color="w", fontsize=10)
            a.axis("off")
    fig.subplots_adjust(0.003, 0.003, 0.997, 0.97, 0.015, 0.09)
    fig.savefig(HERE / "out" / "arms.png", dpi=100, facecolor="k")


def web(names):
    """21 frames, -200 to +200 um in 20 um steps, 400 x 400, stacked."""
    from PIL import Image
    from figures import STRIPS
    for name in names:
        m, fr = Mask(STRIPS[name][1]()), {}
        for z in range(0, 201, 20):
            f = star(m, z)
            for s in (z, -z):
                g = f if s >= 0 else np.roll(f[::-1, ::-1], (1, 1), (0, 1))
                fr[s] = look(g, noise=False)[184:584, 184:584][::-1]
        v = np.concatenate([fr[z] for z in range(-200, 201, 20)])
        Image.fromarray(np.round(v * 255).astype(np.uint8)).save(HERE / "site" / "field" / f"{name}.webp", quality=80, method=6)


def arm(names):
    """One arm enlarged: 21 frames, -100 to +100 um in 10 um steps, 120 x 120 camera
    pixels, 70 to 190 pixels above the star, as bright as the arm allows."""
    from multiprocessing import Pool
    from PIL import Image
    from figures import STRIPS
    names = names or [*STRIPS]
    zs = range(0, 101, 10)
    with Pool(4) as pool:
        got = pool.map(_arm_job, [(n, z) for n in names for z in zs], 1)
    for k, name in enumerate(names):
        up = dict(zip(zs, got[k * len(zs):]))
        top = np.percentile(up[0][0], 99.8)
        v = np.concatenate([up[abs(z)][int(z < 0)][::-1] for z in range(-100, 101, 10)]) / top
        Image.fromarray(np.round(np.clip(v, 0, 1) * 255).astype(np.uint8)).save(HERE / "site" / "arm" / f"{name}.webp", quality=90, method=6)


def _arm_job(a):
    f = star(Mask(_strips()[a[0]][1]()), a[1], 70)
    return [look(g, noise=False, stretch=30)[454:574, 324:444] for g in (f, np.roll(f[::-1, ::-1], (1, 1), (0, 1)))]


def _strips():
    from figures import STRIPS
    return STRIPS


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare()
    elif sys.argv[1] == "arm":
        (HERE / "site" / "arm").mkdir(exist_ok=True)
        arm(sys.argv[2:])
    elif sys.argv[1] == "arms":
        arms()
    else:
        (HERE / "site" / "field").mkdir(exist_ok=True)
        web(sys.argv[2:])
