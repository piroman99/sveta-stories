# -*- coding: utf-8 -*-
"""Честный объём по собранному content.js: абзацы (страницы движка), знаки, слова.

Считаем ровно то, что видит читатель: поле "tx" каждой страницы. Строки
@bg/@music/@sfx в тексте — не абзацы, поэтому по script.txt числа завышены.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)


def count(folder):
    p = os.path.join(PROJ, folder, 'content.js')
    with open(p, encoding='utf-8') as f:
        s = f.read()
    i = s.find('window.VN = ')
    body = s[i + len('window.VN = '):]
    body = body.rstrip()
    if body.endswith(';'):
        body = body[:-1]
    data = json.loads(body)
    paras = chars = words = 0
    nodes = 0
    for node in data['nodes']:
        nodes += 1
        for pg in node['pages']:
            tx = pg.get('tx') or ''
            if not tx.strip():
                continue
            paras += 1
            chars += len(tx)
            words += len(re.findall(r'[А-Яа-яЁёA-Za-z0-9-]+', tx))
    return nodes, paras, chars, words, data.get('ver')


for folder in ('vn', 'vn2'):
    n, p, c, w, v = count(folder)
    print('%-4s узлов %d, абзацев %3d, знаков %6d, слов %5d, ver %s'
          % (folder, n, p, c, w, v))
