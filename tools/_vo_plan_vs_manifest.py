#!/usr/bin/env python3
"""Сверка data/vo_plan.json с _vo/manifest.json: у какого сегмента в манифесте
лежит не тот текст (тогда играет чужая фраза — озвучка «съехала»).

    python3 tools/_vo_plan_vs_manifest.py       # история 1 (vn)
    python3 tools/_vo_plan_vs_manifest.py vn2   # история 2
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def norm(s):
    s = s.lower()
    s = re.sub(r'[^0-9a-zа-яё]+', ' ', s)
    return ' '.join(s.split())


def main():
    story = sys.argv[1] if len(sys.argv) > 1 else 'vn'
    plan_path = os.path.join(ROOT, 'data',
                             'vo_plan.json' if story == 'vn' else 'vo_plan_%s.json' % story)
    man_path = os.path.join(ROOT, '_vo',
                            'manifest.json' if story == 'vn' else 'manifest_%s.json' % story)
    plan = json.load(open(plan_path, encoding='utf-8'))
    man = json.load(open(man_path, encoding='utf-8'))
    bad = 0
    used = set()
    for rec in plan['pages']:
        for k, seg in enumerate(rec['segs']):
            key = '%s_%02d_%d' % (rec['node'], rec['p'], k)
            used.add(key)
            m = man.get(key)
            if not m:
                print('НЕТ В МАНИФЕСТЕ %-16s план: %s' % (key, norm(seg['text'])[:70]))
                bad += 1
                continue
            if norm(m.get('text', '')) != norm(seg['text']):
                print('ЧУЖОЙ ТЕКСТ      %-16s' % key)
                print('   план: %s' % norm(seg['text'])[:100])
                print('   файл: %s' % norm(m.get('text', ''))[:100])
                bad += 1
            if m.get('role') != seg.get('role'):
                print('ЧУЖАЯ РОЛЬ       %-16s план %s / файл %s'
                      % (key, seg.get('role'), m.get('role')))
                bad += 1
    extra = sorted(set(man) - used)
    if extra:
        print('лишние ключи в манифесте (%d): %s' % (len(extra), ', '.join(extra[:12])))
    print('сегментов в плане: %d, в манифесте: %d, проблем: %d'
          % (sum(len(r['segs']) for r in plan['pages']), len(man), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
