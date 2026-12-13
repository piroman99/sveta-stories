# -*- coding: utf-8 -*-
"""Удалить из папок озвучки mp3, которых нет в манифесте и на которые не
ссылается content.js (остатки ранних вариантов озвучки).

  python3 tools/_vo_cleanup.py [--apply]

Без --apply только показывает. Удаление — через os.remove, не rm.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
APPLY = '--apply' in sys.argv

total = 0
for folder, man in (('vn', '_vo/manifest.json'), ('vn2', '_vo/manifest_vn2.json')):
    d = os.path.join(PROJ, folder, 'audio', 'vo')
    have = set(f[:-4] for f in os.listdir(d) if f.endswith('.mp3'))
    with open(os.path.join(PROJ, man), encoding='utf-8') as f:
        segs = json.load(f)
    keys = set((segs.get('segments') or segs).keys())
    with open(os.path.join(PROJ, folder, 'content.js'), encoding='utf-8') as f:
        c = f.read()
    extra = sorted(have - keys)
    used = [k for k in extra if ('audio/vo/%s.mp3' % k) in c]
    print('== %s: лишних %d, используемых %d' % (folder, len(extra), len(used)))
    for k in extra:
        if k in used:
            print('   ПРОПУСК (используется):', k)
            continue
        p = os.path.join(d, k + '.mp3')
        print('   %s %s (%d Б)' % ('удаляю' if APPLY else 'к удалению', k,
                                   os.path.getsize(p)))
        if APPLY:
            os.remove(p)
            total += 1
print('удалено: %d' % total if APPLY else 'ничего не тронуто (--apply чтобы удалить)')
