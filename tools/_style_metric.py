#!/usr/bin/env python3
"""Мера «рисованности» кадра — числом, а не на глаз.

    python3 tools/_style_metric.py <картинка> [<картинка> ...]

Своих глаз у меня нет, а вердикт «слишком реально» надо ловить до показа.
Три простые меры, все считаются на уменьшенной до 800 px по ширине картинке:

  flat  — доля пикселей, у которых локальный градиент почти нулевой
          (cel-shading даёт большие однородные заливки → flat высокий,
          фотография шумит текстурой → flat низкий);
  col64 — среднее число уникальных цветов в блоке 64x64
          (фототекстура даёт много, плоская заливка — единицы);
  sat   — средняя насыщенность HSV (аниме 90-х обычно насыщеннее серого фото).

Ориентир — принятые кадры «Обычного дня Светы»: с ними и сравнивать.
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def metrics(path, w=800):
    im = Image.open(path).convert("RGB")
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    a = np.asarray(im).astype(np.int16)
    g = np.asarray(im.convert("L")).astype(np.float32)
    gx = np.abs(np.diff(g, axis=1))[:-1, :]
    gy = np.abs(np.diff(g, axis=0))[:, :-1]
    grad = gx + gy
    flat = float((grad < 2.0).mean())
    hsv = np.asarray(im.convert("HSV")).astype(np.float32)
    sat = float(hsv[:, :, 1].mean() / 255.0)
    # доля ЯВНО ЗЕЛЁНЫХ пикселей: тон 55…115 (из 255) при заметной насыщенности
    # и не в тени — по этому числу ловится «слишком зелено для октября»
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    grn = float(((h > 55) & (h < 115) & (s > 60) & (v > 40)).mean())
    cols = []
    for y in range(0, im.height - 63, 64):
        for x in range(0, im.width - 63, 64):
            blk = a[y:y + 64, x:x + 64].reshape(-1, 3)
            cols.append(len(np.unique(blk, axis=0)))
    return {"flat": flat, "col64": float(np.mean(cols)) if cols else 0.0,
            "sat": sat, "grn": grn, "size": im.size}


def main():
    paths = sys.argv[1:]
    if not paths:
        sys.exit(__doc__)
    print("%-46s %6s %7s %6s %6s" % ("файл", "flat", "col64", "sat", "зелень"))
    for p in paths:
        m = metrics(p)
        print("%-46s %6.3f %7.0f %6.3f %6.3f" % (os.path.basename(p), m["flat"],
                                                  m["col64"], m["sat"], m["grn"]))


if __name__ == "__main__":
    main()
