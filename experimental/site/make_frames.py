"""Pictures for the web page: one sprite per mask, 41 star images from -200 to
+200 um in 10 um steps, 96 x 96 camera pixels each, stacked top to bottom.

    python experimental/site/make_frames.py [NAME ...]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from bench import Mask, psf  # noqa: E402
from figures import STRIPS  # noqa: E402

for name in sys.argv[1:] or STRIPS:
    m = Mask(STRIPS[name][1]())
    frames = {}
    for z in range(0, 201, 10):
        e = psf(m, z, half=48, nlam=13) * 1.5e6
        v = np.arcsinh(np.clip(e, 0, 1500) / 100) / np.arcsinh(15)
        frames[z] = v
        # the other side of focus is the same picture turned by 180 degrees
        frames[-z] = np.roll(v[::-1, ::-1], (1, 1), (0, 1))
    strip = np.concatenate([frames[z][::-1] for z in range(-200, 201, 10)])
    Image.fromarray(np.round(strip * 255).astype(np.uint8)).save(HERE / "frames" / f"{name}.webp", quality=88, method=6)
    cells = m.cells[::-1].astype(float)
    Image.fromarray((cells * 255).astype(np.uint8)).resize((280, 280), Image.BOX).save(
        HERE / "masks" / f"{name}.png", optimize=True)
