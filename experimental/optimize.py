"""Let the computer invent a mask: gradient descent on the focus error itself.

The pupil is a 0.6 mm grid. A blur followed by a sharpening sigmoid keeps
features printable (about 1.2 mm), and the loss is the Cramer-Rao bound on
defocus for a faint star, with position, brightness, seeing and sky unknown.

    python optimize.py START STEPS OUT.npy      START: random:SEED or a mask name
"""

import sys

import jax
import jax.numpy as jnp
import numpy as np

import masks as M
from bench import CELL, D, F, GX, NC, R, spectrum

jax.config.update("jax_enable_x64", False)
DX = 0.6
NP = 154
NQ = 200
DQ = 2.21e-3
x = (np.arange(NP) - NP / 2 + 0.5) * DX
q = (np.arange(NQ) - NQ / 2 + 0.5) * DQ
r2 = x[:, None] ** 2 + x[None, :] ** 2
DISK = jnp.asarray(np.clip((R - np.sqrt(r2)) / DX + 0.5, 0, 1), jnp.float32)
LAM, WT = spectrum(6)
K = [jnp.asarray(np.exp(-2j * np.pi * np.outer(q, x) / (l * F)), jnp.complex64) for l in LAM]
NORM = [w * (DX * DX * DQ) ** 2 / (l * F) ** 2 / (np.pi * R * R) for l, w in zip(LAM, WT)]


def gauss(n, d, sig):
    g = np.exp(-0.5 * ((np.arange(n)[:, None] - np.arange(n)[None, :]) * d / sig) ** 2)
    return jnp.asarray(g / np.exp(-0.5 * (np.arange(-n, n) * d / sig) ** 2).sum(), jnp.float32)


SEE = 2.5 * np.pi / 648000 * F / 2.3548
S1 = gauss(NQ, DQ, np.hypot(SEE, 4.42e-3 / 12 ** 0.5))
S2 = gauss(NQ, DQ, np.hypot(SEE * 1.1, 4.42e-3 / 12 ** 0.5))
FEAT = gauss(NP, DX, 0.55)


def image(A, dz):
    I = 0
    for l, k, n in zip(LAM, K, NORM):
        E = A * jnp.exp(1j * jnp.asarray(2 * np.pi * r2 / (2 * F * F) / l * 1e-3, jnp.float32) * dz)
        U = k @ E @ k.T
        I = I + n * (U.real ** 2 + U.imag ** 2)
    return I


def loss(logit, beta, photons):
    A = DISK * jax.nn.sigmoid(beta * (FEAT @ logit @ FEAT.T))
    Ip, I0, Im = image(A, 20.0), image(A, 0.0), image(A, -20.0)
    I = S1 @ I0 @ S1.T
    dz = S1 @ ((Ip - Im) / 40.0) @ S1.T
    ds = (S2 @ I0 @ S2.T - I) / 0.1
    gy, gx = jnp.gradient(I)
    var = I * photons + (5 + 1.5 ** 2) / 4
    nz = [gx, gy, I, ds, jnp.ones_like(I) * 1e-4]
    v = jnp.stack([dz * 100] + nz).reshape(6, -1) * photons / jnp.sqrt(var).reshape(1, -1)
    s = jnp.sqrt((v ** 2).sum(1))
    J = (v / s[:, None]) @ (v / s[:, None]).T + 1e-5 * jnp.eye(6)
    schur = 1 - J[0, 1:] @ jnp.linalg.solve(J[1:, 1:], J[1:, 0])
    return jnp.log(100 / (s[0] * jnp.sqrt(schur)))      # log sigma, um


vg = jax.jit(jax.value_and_grad(loss))


def start(spec):
    if spec.startswith("random"):
        rng = np.random.default_rng(int(spec.split(":")[1]))
        return jnp.asarray(rng.normal(0, 1.0, (NP, NP)), jnp.float32)
    cells = getattr(M, spec)().astype(float)
    k = round(DX / CELL)
    o = (NC - NP * k) // 2
    return jnp.asarray((cells[o:o + NP * k, o:o + NP * k].reshape(NP, k, NP, k).mean((1, 3)) - 0.5) * 2, jnp.float32)


def run(spec, steps, photons=5e5, lr=0.05):
    L = start(spec)
    m = v = jnp.zeros_like(L)
    for t in range(steps):
        beta = 3 * (8.0 ** (t / steps))
        f, g = vg(L, beta, photons)
        m, v = 0.9 * m + 0.1 * g, 0.99 * v + 0.01 * g * g
        L = L - lr * (m / (1 - 0.9 ** (t + 1))) / (jnp.sqrt(v / (1 - 0.99 ** (t + 1))) + 1e-9)
        L = jnp.clip(L, -1.5, 1.5)
        if t % 50 == 0 or t == steps - 1:
            print(spec, t, f"sigma {float(jnp.exp(f)):.4f} um", flush=True)
    return np.asarray(FEAT @ L @ FEAT.T)


def to_cells(field):
    """Smooth field -> boolean picture on the bench grid."""
    from scipy.ndimage import map_coordinates
    c = (GX[0] / DX + NP / 2 - 0.5)
    yy, xx = np.meshgrid(c, c, indexing="ij")
    return map_coordinates(field, [yy, xx], order=1, mode="nearest") > 0


if __name__ == "__main__":
    np.save(sys.argv[3], run(sys.argv[1], int(sys.argv[2])).astype(np.float32))
