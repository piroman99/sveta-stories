#!/usr/bin/env python3
"""Печать оглавления сборки: узлы, число страниц, первые символы страниц.

    python3 tools/_outline.py            # кратко: узлы и счётчики
    python3 tools/_outline.py full       # ещё и начало каждой страницы
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'vn', 'content.js')

full = len(sys.argv) > 1 and sys.argv[1] == 'full'
s = open(SRC, encoding='utf-8').read()
data = json.loads(s[s.index('window.VN = ') + len('window.VN = '):].strip().rstrip(';'))

total = 0
for n in data['nodes']:
    total += len(n['pages'])
    print('%-11s %-18s %2d стр.  %s' % (n['id'], n['label'], len(n['pages']),
                                        n['bg'].split('/')[-1]))
    if full:
        for i, p in enumerate(n['pages']):
            head = p['tx'].replace('\n', ' / ')
            print('   %d: %s%s' % (i + 1, head[:110], '…' if len(head) > 110 else ''))
print('итого %d узлов / %d страниц' % (len(data['nodes']), total))
print('название: %s — %s' % (data['title'], data['episode']))
