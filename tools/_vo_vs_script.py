#!/usr/bin/env python3
"""Сверка data/vo_plan.json с текущим assets/script.txt: у какой страницы
текст плана не совпадает с текстом страницы (озвучка «съехала»)."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from _build import parse_script  # noqa: E402


def norm(s):
    s = s.lower()
    s = re.sub(r'[^0-9a-zа-яё]+', ' ', s)
    return ' '.join(s.split())


def main():
    script = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else 'assets/script.txt')
    story = sys.argv[2] if len(sys.argv) > 2 else 'vn'
    nodes, music, meta = parse_script(script)
    plan_name = 'vo_plan.json' if story == 'vn' else 'vo_plan_%s.json' % story
    plan = json.load(open(os.path.join(ROOT, 'data', plan_name), encoding='utf-8'))
    pages = {}
    for n in nodes:
        for i, p in enumerate(n['pages']):
            pages[(n['id'], i)] = p
    bad = 0
    for rec in plan['pages']:
        key = (rec['node'], rec['p'])
        page = pages.get(key)
        if page is None:
            print('НЕТ СТРАНИЦЫ  %s/%02d  план: %s' % (rec['node'], rec['p'], rec['segs'][0]['text'][:60]))
            bad += 1
            continue
        page_text = norm(page['tx'])
        plan_text = norm(' '.join(s['text'] for s in rec['segs']))
        if page_text != plan_text:
            bad += 1
            print('РАСХОЖДЕНИЕ   %s/%02d' % (rec['node'], rec['p']))
            print('   страница: %s' % page_text[:110])
            print('   план    : %s' % plan_text[:110])
    print('страниц в плане: %d, страниц в тексте: %d, расхождений: %d'
          % (len(plan['pages']), len(pages), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
