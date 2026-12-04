#!/usr/bin/env python3
"""Кроп руки с листом в нативном разрешении — проверка числа пальцев."""
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
src = ROOT / '_frames' / (sys.argv[1] if len(sys.argv) > 1 else 'k05d_bench_leaf_0.png')
x0, y0, x1, y1 = (float(v) for v in sys.argv[2:6]) if len(sys.argv) > 5 else (0.55, 0.45, 0.85, 0.98)
scale = float(sys.argv[6]) if len(sys.argv) > 6 else 3.0
out = ROOT / '_frames' / '_peek_hand.png'

im = Image.open(src)
w, h = im.size
box = (int(w * x0), int(h * y0), int(w * x1), int(h * y1))
c = im.crop(box)
cw, ch = c.size
c = c.resize((int(cw * scale), int(ch * scale)), Image.LANCZOS)
c.save(out)
print(src.name, im.size, '->', box, '->', c.size, '->', out.name)
