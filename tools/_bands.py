#!/usr/bin/env python3
"""Раскладка кадра по тонам — чтобы «слишком зелено» было числом.

    python3 tools/_bands.py <картинка> [...]

Печатает доли пикселей (только достаточно насыщенных) по полосам тона:
красно-оранжевый, жёлтый, жёлто-оливковый, зелёный, сине-циановый.
Осенний октябрьский двор: жёлтый и жёлто-оливковый должны доминировать,
зелёного — единицы процентов.
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BANDS = [("красн/оранж", 0, 25), ("жёлтый", 25, 45), ("жёлто-олива", 45, 60),
         ("зелёный", 60, 115), ("син/циан", 115, 200)]


def bands(path, w=800):
    im = Image.open(path).convert("RGB")
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    hsv = np.asarray(im.convert("HSV")).astype(np.int16)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    m = (s > 50) & (v > 40)
    tot = max(int(m.sum()), 1)
    return [(n, 100.0 * float(((h > a) & (h <= b) & m).sum()) / tot) for n, a, b in BANDS]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print("%-40s %s" % ("файл", "  ".join("%-11s" % b[0] for b in BANDS)))
    for p in sys.argv[1:]:
        vals = bands(p)
        print("%-40s %s" % (os.path.basename(p),
                            "  ".join("%-11.1f" % v for _n, v in vals)))


if __name__ == "__main__":
    main()