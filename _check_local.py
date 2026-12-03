import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
data = json.loads(open(os.path.join(ROOT, 'vn', 'content.js'), encoding='utf-8')
                  .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
print('voVer:', data.get('voVer'))
print('узлов:', len(data['nodes']), 'страниц:', sum(len(n['pages']) for n in data['nodes']))
miss_bg, miss_vo, pages = [], [], 0
for n in data['nodes']:
    for i, p in enumerate(n['pages']):
        pages += 1
        bg = p.get('bg')
        if bg and not os.path.exists(os.path.join(ROOT, 'vn', bg)):
            miss_bg.append('%s/%d %s' % (n['id'], i, bg))
        vo = p.get('vo')
        for one in (vo if isinstance(vo, list) else [vo]):
            if not one:
                continue
            base = os.path.join(ROOT, 'vn', one.split('?')[0])
            if not os.path.exists(base):
                miss_vo.append('%s/%d %s' % (n['id'], i, one))
        if not vo:
            miss_vo.append('%s/%d БЕЗ ГОЛОСА' % (n['id'], i))
print('страниц с кадром без файла:', len(miss_bg), miss_bg[:3])
print('страниц без озвучки/файла:', len(miss_vo), miss_vo[:3])
print('музыка:', list(data.get('music', {}).keys()), '| тизер:', repr(data.get('avm')))
for n in data['nodes']:
    if n['id'] == 'skameyka':
        for i, p in enumerate(n['pages'], 1):
            if i >= 13:
                print('  %2d %-22s %s' % (i, (p.get('bg') or '-').split('/')[-1], p['tx'][:70]))
