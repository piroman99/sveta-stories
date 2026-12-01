# -*- coding: utf-8 -*-
"""Что реально стоит в узле skameyka: кадр каждой страницы (по vn/content.js)."""
import json
import re
import sys

s = open('vn/content.js', encoding='utf-8').read()
data = json.loads(s[s.index('{'):].rstrip().rstrip(';'))

want = sys.argv[1] if len(sys.argv) > 1 else 'skameyka'
for nd in data['nodes']:
    if nd.get('id') != want:
        continue
    print('узел', nd['id'], nd.get('title'), '| кадр узла:', nd.get('bg'))
    for i, pg in enumerate(nd['pages']):
        print('  стр %-2d bg=%-32s vo=%s' % (i + 1, pg.get('bg') or nd.get('bg'),
                                            pg.get('vo') or '-' ))
        print('        %s' % pg['tx'][:100])
