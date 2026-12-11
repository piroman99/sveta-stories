# -*- coding: utf-8 -*-
"""Снимок вставки в `uiti`: страницы 11–13 из НАСТОЯЩЕЙ папки vn2/.

    python3 tools/_shot_uiti.py [W] [H]
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
from _cdp import Browser                          # noqa: E402

PORT = 8141
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1600
H = int(sys.argv[2]) if len(sys.argv) > 2 else 1043
SHOTS = os.path.join(ROOT, '_shots')

PAGES = [int(x) for x in (sys.argv[3:] or ['11', '12', '13'])]


def main():
    os.makedirs(SHOTS, exist_ok=True)
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT),
                            '--bind', '127.0.0.1', '--directory', ROOT],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    out = []
    try:
        for idx in PAGES:
            q = ('?node=uiti&page=%d&instant=1&auto=0&voice=0&music=0&text=1'
                 '&preload=0' % (idx - 1))
            b = Browser(W, H)
            try:
                b.navigate('http://127.0.0.1:%d/vn2/index.html%s' % (PORT, q), wait=3.0)
                time.sleep(1.2)
                pos = b.js('window.__DBG ? window.__DBG.pos : "нет __DBG"')
                bg = b.js("(document.querySelector('.bg.on')||{}).className || ''")
                errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
                p = os.path.join(SHOTS, 'uiti_%02d_%dx%d.png' % (idx, W, H))
                b.shot(p)
                out.append(p)
                print('стр.', idx, 'pos', pos, 'фон', bg, 'js-ошибок', len(errs))
            finally:
                b.close()
    finally:
        srv.terminate()
    for p in out:
        print('снимок:', os.path.relpath(p, ROOT), os.path.getsize(p), 'Б')


if __name__ == '__main__':
    main()
