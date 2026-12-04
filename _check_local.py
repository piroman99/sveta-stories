"""Локальная проверка собранной истории: файлы кадров, озвучки, музыки на месте.

    python3 _check_local.py          # история 1 (vn/)
    python3 _check_local.py vn2      # история 2 (vn2/)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = (sys.argv[1] if len(sys.argv) > 1 else 'vn').strip('/')
data = json.loads(open(os.path.join(ROOT, DIR, 'content.js'), encoding='utf-8')
                  .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
print('папка:', DIR, '| story:', data.get('story'), '| voVer:', data.get('voVer'))
print('узлов:', len(data['nodes']), 'страниц:', sum(len(n['pages']) for n in data['nodes']))
miss_bg, miss_vo, no_vo, pages = [], [], [], 0
for n in data['nodes']:
    for i, p in enumerate(n['pages']):
        pages += 1
        bg = n['bg']
        if not os.path.exists(os.path.join(ROOT, DIR, bg)):
            miss_bg.append('%s %s' % (n['id'], bg))
        pbg = p.get('bg')
        if pbg and not os.path.exists(os.path.join(ROOT, DIR, pbg)):
            miss_bg.append('%s/%d %s' % (n['id'], i, pbg))
        vo = p.get('vo')
        for one in (vo if isinstance(vo, list) else [vo]):
            if not one:
                continue
            base = os.path.join(ROOT, DIR, one.split('?')[0])
            if not os.path.exists(base):
                miss_vo.append('%s/%d %s' % (n['id'], i, one))
        if not vo:
            no_vo.append('%s/%d' % (n['id'], i))
print('кадров без файла:', len(miss_bg), miss_bg[:3])
print('страниц с битой ссылкой на озвучку:', len(miss_vo), miss_vo[:3])
print('страниц без озвучки:', len(no_vo), no_vo[:5])
print('музыка:', list(data.get('music', {}).keys()), '| тизер:', repr(data.get('avm')))
print('заголовок:', repr(data.get('title')), '|', repr(data.get('episode')))