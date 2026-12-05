#!/usr/bin/env python3
"""Сверка живой страницы с локальной сборкой: content.js (текст страниц,
озвучка, voVer) и наличие аудиофайлов."""
import hashlib
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://piroman99.github.io/sveta-stories/'


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0',
                                               'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else 'vn'
    local_path = os.path.join(ROOT, folder, 'content.js')
    local = open(local_path, 'rb').read()
    live = get(BASE + folder + '/content.js')
    print('content.js локально %d Б  md5 %s' % (len(local), hashlib.md5(local).hexdigest()[:10]))
    print('content.js живой    %d Б  md5 %s' % (len(live), hashlib.md5(live).hexdigest()[:10]))
    print('совпадает:', local == live)
    m = re.search(rb'window\.VN\s*=\s*(\{.*\})\s*;?\s*$', live, re.S)
    d = json.loads(m.group(1).decode('utf-8'))
    print('живой voVer:', d.get('voVer'))
    for nd in d['nodes']:
        vopages = sum(1 for p in nd['pages'] if p.get('vo'))
        print('  %-10s %2d стр., с озвучкой %2d' % (nd['id'], len(nd['pages']), vopages))
    # первый сегмент каждой страницы: существует ли файл на живой странице
    bad = 0
    for nd in d['nodes']:
        for i, p in enumerate(nd['pages']):
            vo = p.get('vo')
            if not vo:
                continue
            names = vo if isinstance(vo, list) else [vo]
            for n in names:
                url = BASE + folder + '/' + n
                try:
                    data = get(url)
                except Exception as e:
                    print('НЕТ АУДИО %-28s %s' % (n, e))
                    bad += 1
                    continue
                if len(data) < 2000:
                    print('ПУСТОЕ АУДИО %-26s %d Б' % (n, len(data)))
                    bad += 1
                    continue
                # Содержимое, а не только HTTP 200: в 2026-12-05 «Кино» отдавало
                # живой файл, в котором лежала озвучка другой страницы.
                loc = os.path.join(ROOT, folder, n.replace('/', os.sep))
                if os.path.exists(loc):
                    lp = open(loc, 'rb').read()
                    if hashlib.md5(lp).hexdigest() != hashlib.md5(data).hexdigest():
                        print('ДРУГОЕ АУДИО %-25s живой %d Б / локальный %d Б'
                              % (n, len(data), len(lp)))
                        bad += 1
    print('битых аудиоссылок: %d' % bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
