#!/usr/bin/env python3
"""Кроп одного и того же прямоугольника из старого (git) и нового кадра, 1:1, 2 ряда."""
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REL = sys.argv[1]
X0, Y0, X1, Y1 = [int(v) for v in sys.argv[2:6]]
OUT = sys.argv[6] if len(sys.argv) > 6 else '_shots/crop_pair.png'
SCALE = int(sys.argv[7]) if len(sys.argv) > 7 else 2

old = subprocess.run(['git', 'show', 'HEAD:' + REL], cwd=ROOT, capture_output=True).stdout
tmp = os.path.join(ROOT, '_shots', '_old.png')
open(tmp, 'wb').write(old)
a = Image.open(tmp).convert('RGB').crop((X0, Y0, X1, Y1))
b = Image.open(os.path.join(ROOT, REL)).convert('RGB').crop((X0, Y0, X1, Y1))
if SCALE != 1:
    a = a.resize((a.width * SCALE, a.height * SCALE), Image.NEAREST)
    b = b.resize((b.width * SCALE, b.height * SCALE), Image.NEAREST)
sheet = Image.new('RGB', (a.width, a.height * 2 + 4), (255, 0, 255))
sheet.paste(a, (0, 0))
sheet.paste(b, (0, a.height + 4))
sheet.save(os.path.join(ROOT, OUT))
print('%s: %dx%d (x%d), верх = git, низ = сейчас' % (OUT, sheet.width, sheet.height, SCALE))
