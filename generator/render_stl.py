"""Render the 3D previews used in the README, if the models changed.

"uv run build" does this after building. A small software renderer, so it needs no graphics card, display or browser and
gives the same picture everywhere. Each PNG records the model it shows.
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
AMBIENT = 0.25
LAMP = (-0.5, 0.9, 0.8)  # direction from the part: right, up, toward the camera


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

    # Flat shading from a lamp beside the camera.
    light = AMBIENT + (1 - AMBIENT) * np.clip(normal @ axes @ unit(LAMP), 0, None)
    shade = 255 * ((np.array(colour) / 255) ** 2.2 * light[:, None]) ** (1 / 2.2)

    image = np.full((h, w, 3), 255.0)
    nearest = np.zeros((h, w))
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
        image[y0:y1, x0:x1][hit] = shade[i]
    k = SUPERSAMPLE
    image = image.reshape(SIZE[1], k, SIZE[0], k, 3).mean(axis=(1, 3))
    return Image.fromarray(np.round(image).astype(np.uint8))


def main() -> None:
    for model, picture, el, az, colour in VIEWS:
        source = hashlib.sha256((OUT / model).read_bytes()).hexdigest()
        out = OUT / picture
        if out.exists() and Image.open(out).info.get("Source") == f"{model} sha256:{source}":
            print(f"{picture} is up to date.")
            continue
        info = PngInfo()
        info.add_text("Source", f"{model} sha256:{source}")
        render(load_stl(OUT / model), el, az, colour).save(out, pnginfo=info, optimize=True)
        print(f"{model} -> {picture}")


if __name__ == "__main__":
    main()
