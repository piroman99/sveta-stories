#!/usr/bin/env python3
"""Показать стиль и пару промптов из data/frames.json (чтение, 0 ₽)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, 'data', 'frames.json'), encoding='utf-8'))
print('ключей:', len(d))
print('--- style ---')
print(d.get('style', ''))
print('--- примеры ---')
for k in ('k03_yard_merc_night', 'k05e_bench_face', 'k00b_kitchen'):
    if k in d:
        v = d[k]
        print('##', k, type(v).__name__)
        print(json.dumps(v, ensure_ascii=False, indent=1)[:1200])
