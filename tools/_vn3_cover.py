"""Сколько кадров не хватает vn3 по правилу «не больше 3 страниц на один кадр»."""
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
folder = sys.argv[1] if len(sys.argv) > 1 else 'vn3'
txt = open(os.path.join(ROOT, folder, 'content.js'), encoding='utf-8').read()
body = re.search(r'window\.VN\s*=\s*(\{.*\})\s*;?\s*$', txt, re.S).group(1)
d = json.loads(body)
runs = []
for nd in d['nodes']:
    bg = nd.get('bg') or ''
    for pg in nd['pages']:
        name = pg.get('bg') or bg
        if runs and runs[-1][0] == name and runs[-1][1] == nd['id']:
            runs[-1][2] += 1
        else:
            runs.append([name, nd['id'], 1])
for lim in (3, 4):
    extra = sum(max(0, math.ceil(r[2] / lim) - 1) for r in runs)
    print('порог %d стр.: серий %d, кадров сейчас %d, нужно ещё %d (всего %d)'
          % (lim, len(runs), len(set(r[0] for r in runs)), extra,
             len(set(r[0] for r in runs)) + extra))
print('итого страниц', sum(r[2] for r in runs), 'серий', len(runs))
