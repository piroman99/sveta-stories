# -*- coding: utf-8 -*-
"""Сверка папок озвучки с манифестами: лишние и недостающие mp3."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)

for folder, man in (('vn', '_vo/manifest.json'), ('vn2', '_vo/manifest_vn2.json')):
    d = os.path.join(PROJ, folder, 'audio', 'vo')
    have = set(f[:-4] for f in os.listdir(d) if f.endswith('.mp3'))
    with open(os.path.join(PROJ, man), encoding='utf-8') as f:
        m = json.load(f)
    segs = m.get('segments') or m
    keys = set(segs.keys()) if isinstance(segs, dict) else set()
    extra = sorted(have - keys)
    miss = sorted(keys - have)
    print('== %s: файлов %d, в манифесте %d' % (folder, len(have), len(keys)))
    print('   лишние (%d): %s' % (len(extra), ', '.join(extra[:12])))
    print('   нет файла (%d): %s' % (len(miss), ', '.join(miss[:12])))
