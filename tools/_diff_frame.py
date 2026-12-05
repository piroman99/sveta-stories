#!/usr/bin/env python3
"""Что изменилось в мастере кадра относительно git-версии (bbox правки) + кроп."""
import os
import subprocess
import sys

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REL = sys.argv[1] if len(sys.argv) > 1 else '_frames/f06_club_table_leave_0.png'
OUT = sys.argv[2] if len(sys.argv) > 2 else '_shots/diff_leave.png'

old = subprocess.run(['git', 'show', 'HEAD:' + REL], cwd=ROOT, capture_output=True).stdout
open(os.path.join(ROOT, '_shots', '_old.png'), 'wb').write(old)
a = Image.open(os.path.join(ROOT, '_shots', '_old.png')).convert('RGB')
b = Image.open(os.path.join(ROOT, REL)).convert('RGB')
print('старый %s, новый %s' % (a.size, b.size))
d = ImageChops.difference(a, b).convert('L')
print('bbox правки:', d.getbbox())
px = d.load()
w, h = d.size
changed = sum(1 for y in range(0, h, 2) for x in range(0, w, 2) if px[x, y] > 8)
print('пикселей изменено (каждый 2-й):', changed, 'из', (w // 2) * (h // 2))
# полоса: старый сверху, новый снизу, вокруг bbox
bb = d.getbbox() or (0, 0, w, h)
x0, y0, x1, y1 = bb
pad = 80
box = (max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad))
ca, cb = a.crop(box), b.crop(box)
sheet = Image.new('RGB', (ca.width, ca.height * 2 + 6), (255, 0, 255))
sheet.paste(ca, (0, 0))
sheet.paste(cb, (0, ca.height + 6))
p = os.path.join(ROOT, OUT)
sheet.save(p)
print('кроп %s %dx%d: %s' % (box, sheet.width, sheet.height, OUT))
