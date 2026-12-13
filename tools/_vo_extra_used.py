# -*- coding: utf-8 -*-
"""Ссылается ли content.js на «лишние» mp3 (те, которых нет в манифесте)."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)

for folder, man in (('vn', '_vo/manifest.json'), ('vn2', '_vo/manifest_vn2.json')):
    d = os.path.join(PROJ, folder, 'audio', 'vo')
    have = set(f[:-4] for f in os.listdir(d) if f.endswith('.mp3'))
    with open(os.path.join(PROJ, man), encoding='utf-8') as f:
        segs = json.load(f)
    keys = set((segs.get('segments') or segs).keys())
    extra = sorted(have - keys)
    with open(os.path.join(PROJ, folder, 'content.js'), encoding='utf-8') as f:
        c = f.read()
    used = [k for k in extra if ('audio/vo/%s.mp3' % k) in c]
    sizes = {k: os.path.getsize(os.path.join(d, k + '.mp3')) for k in extra}
    print('== %s: лишних %d, из них в content.js %d' % (folder, len(extra), len(used)))
    for k in extra:
        print('   %-18s %7d Б  %s' % (k, sizes[k],
                                      'ИСПОЛЬЗУЕТСЯ' if k in used else 'не используется'))
