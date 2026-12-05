#!/usr/bin/env python3
"""Сверить живой GitHub Pages сборника «Света. Истории» с локальной сборкой.

    python3 tools/_stories_pages.py            # история 1: vn/
    python3 tools/_stories_pages.py vn2        # история 2: vn2/
    python3 tools/_stories_pages.py vn2 --wait 480

Сравнивает по md5 content.js, index.html, app.js, все кадры (фон узла и кадр
страницы @bg) и все mp3 из audio/ (музыка + озвучка). У каждой истории своя
папка и свой адрес: /vn/ и /vn2/. «ok» без сверки md5 не считается совпадением.
"""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 'https://piroman99.github.io/sveta-stories/'
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/141.0.0.0 Safari/537.36')

FILES = ['content.js', 'index.html', 'app.js', 'style.css', 'age.js', 'age.css']
DIR = 'vn'          # папка сборки, переопределяется первым аргументом


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read()


def local_md5(rel):
    with open(os.path.join(ROOT, rel), 'rb') as fh:
        return hashlib.md5(fh.read()).hexdigest()


def wanted():
    rels = [DIR + '/' + f for f in FILES]
    raw = open(os.path.join(ROOT, DIR, 'content.js'), encoding='utf-8').read()
    data = json.loads(raw.split('window.VN = ', 1)[1].rsplit(';', 1)[0])
    for nd in data['nodes']:
        cand = [DIR + '/' + nd['bg']]
        for pg in nd.get('pages', []):
            if pg.get('bg'):
                cand.append(DIR + '/' + pg['bg'])
            vo = pg.get('vo')
            if isinstance(vo, str):
                cand.append(DIR + '/' + vo)
            elif isinstance(vo, list):
                cand.extend(DIR + '/' + v for v in vo)
        for rel in cand:
            if rel not in rels:
                rels.append(rel)
    for sub in ('audio', os.path.join('audio', 'vo'), 'media'):
        adir = os.path.join(ROOT, DIR, sub)
        if not os.path.isdir(adir):
            continue
        for nm in sorted(os.listdir(adir)):
            if nm.endswith(('.mp3', '.ogg', '.m4a', '.mp4', '.webm')):
                rel = DIR + '/' + sub.replace(os.sep, '/') + '/' + nm
                if rel not in rels:
                    rels.append(rel)
    avm = data.get('avm')
    if avm and (DIR + '/' + avm) not in rels:
        rels.append(DIR + '/' + avm)          # тизер по D.avm — сверяем и его байты
    return rels


def probe():
    out = []
    for rel in wanted():
        try:
            b = fetch(BASE + rel)
        except urllib.error.HTTPError as e:
            out.append((rel, 'HTTP %d' % e.code, None, None))
            continue
        except Exception as e:                       # noqa: BLE001
            out.append((rel, 'ERR %s' % e, None, None))
            continue
        out.append((rel, 'ok %d Б' % len(b), hashlib.md5(b).hexdigest(), local_md5(rel)))
    return out


def main():
    global DIR
    argv = list(sys.argv[1:])
    if argv and not argv[0].startswith('--'):
        DIR = argv.pop(0).strip('/')
    wait = 0
    if '--wait' in argv:
        wait = int(argv[argv.index('--wait') + 1])
    t0 = time.time()
    while True:
        rows = probe()
        same = [r for r in rows if r[2] and r[2] == r[3]]
        diff = [r for r in rows if r[2] and r[2] != r[3]]
        err = [r for r in rows if not r[2]]
        print('[%4.0f с] %s: совпало %d / отличается %d / ошибок %d'
              % (time.time() - t0, DIR, len(same), len(diff), len(err)))
        for r in diff:
            print('   отличается: %s (живой %s, локальный %s)' % (r[0], r[2][:8], r[3][:8]))
        for r in err:
            print('   %s -> %s' % (r[0], r[1]))
        if not diff and not err:
            print('\nPages == локальная сборка (%s)' % DIR)
            for r in rows:
                print('   %-40s %s' % (r[0], r[1]))
            return 0
        if time.time() - t0 > wait:
            print('\nне дождались за %d с — Pages отстаёт либо сайт ещё не включён' % wait)
            return 1
        time.sleep(20)


if __name__ == '__main__':
    sys.exit(main())
