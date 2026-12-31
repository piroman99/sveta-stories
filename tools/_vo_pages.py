#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Страницы сборника + реплики в «ёлочках» — заготовка для каста озвучки.

    python3 tools/_vo_pages.py            # печатает страницы с репликами
    python3 tools/_vo_pages.py --json     # только сводка

Читает assets/script.txt тем же разборщиком, что и сборка (`_build.parse_script`),
поэтому строки `@bg` / `@music` в текст страницы не попадают.
Пишет data/vo_pages.json:
  [{node, label, p, tx, quotes: [{q, before, after}]}]
Реплики берутся по ВНЕШНИМ ёлочкам: «Это «мерседес»?» — одна реплика, а не две.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import _build                                       # noqa: E402

OUT = os.path.join(ROOT, 'data', 'vo_pages.json')


def iter_quotes(tx):
    """Внешние «ёлочки»: [(начало, конец_после_», текст_без_внешних_кавычек)]."""
    out = []
    depth = 0
    start = -1
    for i, ch in enumerate(tx):
        if ch == '«':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '»':
            if depth:
                depth -= 1
                if depth == 0 and start >= 0:
                    out.append((start, i + 1, tx[start + 1:i]))
                    start = -1
    return out


def main():
    story = 'vn'
    for a in sys.argv[1:]:
        if a in ('vn', 'vn2', 'vn3'):
            story = a
    script = (_build.SCRIPT if story == 'vn'
              else os.path.join(ROOT, 'assets',
                                'script2.txt' if story == 'vn2' else 'script3.txt'))
    out = (OUT if story == 'vn'
           else os.path.join(ROOT, 'data', 'vo_pages_%s.json' % story))
    nodes, _music, _forks = _build.parse_script(script)
    pages = []
    for nd in nodes:
        for i, pg in enumerate(nd['pages']):
            tx = pg['tx']
            quotes = []
            for a, b, q in iter_quotes(tx):
                quotes.append({'q': q,
                               'before': tx[max(0, a - 45):a],
                               'after': tx[b:b + 45]})
            pages.append({'node': nd['id'], 'label': nd['label'], 'p': i,
                          'tx': tx, 'quotes': quotes})
    json.dump(pages, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    nq = sum(len(p['quotes']) for p in pages)
    print('страниц %d, реплик %d -> %s' % (len(pages), nq, os.path.relpath(out, ROOT)))
    if '--json' in sys.argv:
        return 0
    for p in pages:
        print('\n[%s %d] %s' % (p['node'], p['p'], p['tx'][:110]))
        for k, q in enumerate(p['quotes']):
            print('   %d) »%s«   до: %r   после: %r'
                  % (k, q['q'][:60], q['before'][-32:], q['after'][:32]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
