"""Render the 3D previews used in the README, if the models changed.

"uv run build" does this after building. A small software renderer, so it needs no graphics card, display or browser and
gives the same picture everywhere. Each PNG records what it was made from.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "stowaway92"
SIZE = (1400, 1000)
SUPERSAMPLE = 2
DISTANCE = 250.0  # mm, camera to the centre of the part
FOV = 30.0  # degrees, vertical

BLACK, ORANGE = (0x48, 0x48, 0x4A), (0xC0, 0x8A, 0x3E)
# model, picture, camera elevation and azimuth (degrees), colour
VIEWS = [
    ("cap_print.stl", "cap_render_front.png", -60, -120, BLACK),
    ("cap_print.stl", "cap_render_collar.png", 55, -110, BLACK),
    ("fit_test_ring.stl", "fit_test_ring_render.png", 45, -110, BLACK),
    ("dustcap_cnc_fixture.stl", "dustcap_cnc_fixture_render.png", 35, -110, ORANGE),
]
AMBIENT = 0.10
# Each lamp is placed so that it glints off one surface toward the camera: the flat
# face, or the collar wall some degrees around from the camera's side. The slot
# walls face 2 to 48 degrees, so those angles are avoided to keep the slots dark.
# Surface, strength of the plain light, strength and sharpness of the highlight.
LAMPS = [
    ("face", 0.80, 0.09, 30),
    (-50, 0.10, 0.60, 90),
    (68, 0.05, 0.40, 110),
]


def load_stl(path: Path) -> np.ndarray:
    """Triangles of a binary STL, shape (n, 3 corners, xyz)."""
    record = [("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("attribute", "<u2")]
    return np.frombuffer(path.read_bytes(), offset=84, dtype=record)["corners"].astype(float)


def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def render(tri: np.ndarray, el: float, az: float, colour) -> Image.Image:
    w, h = (s * SUPERSAMPLE for s in SIZE)
    tri = tri - (tri.min(axis=(0, 1)) + tri.max(axis=(0, 1))) / 2
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    solid = np.linalg.norm(normal, axis=1) > 1e-12
    tri, normal = tri[solid], unit(normal[solid])

    # Camera axes, then perspective.
    e, a = math.radians(el), math.radians(az)
    back = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    right = unit(np.cross([0, 0, 1], back))
    axes = np.stack([right, np.cross(back, right), back], axis=1)
    cam = tri @ axes
    inv = 1 / (DISTANCE - cam[..., 2])  # 1/depth is linear across the picture
    f = h / 2 / math.tan(math.radians(FOV / 2))
    x, y = w / 2 + f * cam[..., 0] * inv, h / 2 - f * cam[..., 1] * inv

    # Which triangle is nearest at each pixel, and how near.
    nearest, owner = np.zeros((h, w)), np.full((h, w), -1)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    for i in np.flatnonzero(area < 0):  # the ones facing the camera
        px, py = x[i], y[i]
        x0, x1 = max(0, math.ceil(px.min() - 0.5)), min(w, math.floor(px.max() - 0.5) + 1)
        y0, y1 = max(0, math.ceil(py.min() - 0.5)), min(h, math.floor(py.max() - 0.5) + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        gx, gy = np.arange(x0, x1) + 0.5, np.arange(y0, y1)[:, None] + 0.5
        b1 = ((gx - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (gy - py[0])) / area[i]
        b2 = ((px[1] - px[0]) * (gy - py[0]) - (gx - px[0]) * (py[1] - py[0])) / area[i]
        depth = inv[i, 0] + b1 * (inv[i, 1] - inv[i, 0]) + b2 * (inv[i, 2] - inv[i, 0])
        near = nearest[y0:y1, x0:x1]
        hit = (b1 >= 0) & (b2 >= 0) & (b1 + b2 <= 1) & (depth > near)
        near[hit] = depth[hit]
        owner[y0:y1, x0:x1][hit] = i

    # Light each pixel (Blinn-Phong).
    row, col = np.nonzero(owner >= 0)
    n = (normal @ axes)[owner[row, col]]
    view = unit(np.stack([w / 2 - col - 0.5, row + 0.5 - h / 2, np.full(len(row), f)], axis=1))
    light, shine = np.full(len(row), AMBIENT), np.zeros(len(row))
    for surface, plain, glossy, sharpness in LAMPS:
        if surface == "face":
            shiny = np.array([0, 0, math.copysign(1, el)])
        else:
            shiny = np.array([math.cos(a + math.radians(surface)), math.sin(a + math.radians(surface)), 0])
        lamp = 2 * (shiny @ back) * shiny - back  # the mirror direction
        if surface == "face":
            lamp = lamp - 0.45 * right  # off-centre, so the glow fades across the face
        lamp = unit(lamp) @ axes
        facing = np.clip(n @ lamp, 0, None)
        light += plain * facing
        shine += glossy * (facing > 0) * np.clip(np.sum(n * unit(view + lamp), axis=1), 0, None) ** sharpness
    linear = (np.array(colour) / 255) ** 2.2 * light[:, None] + shine[:, None]
    image = np.full((h, w, 3), 255.0)
    image[row, col] = 255 * np.clip(linear, 0, 1) ** (1 / 2.2)
    k = SUPERSAMPLE
    image = image.reshape(SIZE[1], k, SIZE[0], k, 3).mean(axis=(1, 3))
    return Image.fromarray(np.round(image).astype(np.uint8))


def main() -> None:
    for model, picture, el, az, colour in VIEWS:
        # A change to the model or to this renderer means a new picture.
        made_from = (OUT / model).read_bytes() + Path(__file__).read_bytes()
        source = hashlib.sha256(made_from).hexdigest()
        out = OUT / picture
        if out.exists() and Image.open(out).info.get("Source") == source:
            print(f"{picture} is up to date.")
            continue
        info = PngInfo()
        info.add_text("Source", source)
        render(load_stl(OUT / model), el, az, colour).save(out, pnginfo=info, optimize=True)
        print(f"{model} -> {picture}")


if __name__ == "__main__":
    main()
