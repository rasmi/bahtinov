"""The small star pictures in the list of masks, made from the pictures in star/. One file
per mask, with two columns (whole pattern, upper arm) and 21 rows from -100 to +100 um in
10 um steps, 80 x 80 pixels each.

    python experimental/site/make_thumbs.py [NAME ...]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SIDE, PARTS = 80, [(200, 200, 600), (340, 60, 320)]       # left, top, size in the 1000 x 1000 pictures

(HERE / "thumbs").mkdir(exist_ok=True)
for name in sys.argv[1:] or sorted(p.name for p in (HERE / "star").iterdir()):
    sheet = Image.new("L", (SIDE * len(PARTS), SIDE * 21))
    for row, z in enumerate(range(-100, 101, 10)):
        v = np.asarray(Image.open(HERE / "star" / name / f"{abs(z)}.webp").convert("L"))
        if z < 0:                                         # turned around the star, in column 500, row 499
            v = np.roll(v[::-1, ::-1], (-1, 1), (0, 1))
        for col, (x, y, n) in enumerate(PARTS):
            s = np.asarray(Image.fromarray(v[y:y + n, x:x + n]).resize((SIDE, SIDE), Image.BOX)) / 255
            # thin lines get dim when they shrink, so brighten them
            sheet.paste(Image.fromarray(np.round(255 * np.minimum(1, 1.25 * s ** 0.75)).astype(np.uint8)), (col * SIDE, row * SIDE))
    sheet.save(HERE / "thumbs" / f"{name}.webp", quality=80, method=6)
