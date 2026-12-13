# -*- coding: utf-8 -*-
"""Абзацы / знаки / слова по script.txt (история 1) — без «страниц движка»."""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)

for name in ('assets/script.txt', 'assets/script2.txt'):
    with open(os.path.join(PROJ, name), encoding='utf-8') as f:
        lines = f.read().split('\n')
    nodes, paras, chars, words = 0, 0, 0, 0
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if s.startswith('# node:'):
            nodes += 1
            continue
        if s.startswith('#'):
            continue
        paras += 1
        chars += len(s)
        words += len(re.findall(r'[А-Яа-яЁёA-Za-z0-9-]+', s))
    print('%-22s узлов %d, абзацев %d, знаков %d, слов %d'
          % (name, nodes, paras, chars, words))
