#!/usr/bin/env python3
"""Счёт узлов/страниц/знаков для assets/script2.txt (текст истории 2). 0 ₽.

    python3 tools/_script2_stats.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import _build  # noqa: E402

PATH = os.path.join(ROOT, 'assets', 'script2.txt')

nodes, music, meta = _build.parse_script(PATH)
total = 0
chars = 0
print('музыка:', ', '.join('%s=%s' % m for m in music))
for nd in nodes:
    n = len(nd['pages'])
    total += n
    c = sum(len(p['tx']) for p in nd['pages'])
    chars += c
    bgs = []
    for p in nd['pages']:
        b = p['bg'] or nd['bg']
        if not bgs or bgs[-1] != b:
            bgs.append(b)
    print('  %-10s %-16s %2d стр.  %5d зн.  кадры: %s'
          % (nd['id'], nd['label'], n, c, ' -> '.join(bgs)))
print('ИТОГО: %d узлов / %d страниц / %d знаков' % (len(nodes), total, chars))

words = sum(len(p['tx'].split()) for nd in nodes for p in nd['pages'])
print('слов: %d, абзацев: %d' % (words, total))
