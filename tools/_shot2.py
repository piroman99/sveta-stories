#!/usr/bin/env python3
"""Снимки истории 2 из РЕАЛЬНОЙ папки vn2/ (для приёмки глазами). 0 ₽.

Никаких временных сборок: снимается то, что лежит в vn2/ (то есть то, что
уедет на Pages). Кадры, которых ещё нет, там заменены тем, что написано на
самом кадре («кадр ещё не снят») — так видно, где ждём съёмку.

    python3 tools/_shot2.py 1600 900     # ноутбук
    python3 tools/_shot2.py 390 844      # телефон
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

PORT = 8139
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1600
H = int(sys.argv[2]) if len(sys.argv) > 2 else 900
TAG = 'phone' if H > W else '%dx%d' % (W, H)
SHOTS = os.path.join(ROOT, '_shots')
Q = '?instant=1&auto=0&voice=0&music=0&text=1'


def main():
    os.makedirs(SHOTS, exist_ok=True)
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT),
                            '--bind', '127.0.0.1', '--directory', ROOT],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    b = Browser(W, H)
    out = []
    try:
        url = 'http://127.0.0.1:%d/vn2/index.html' % PORT + Q
        b.navigate(url, wait=3.0)
        missing = b.js('window.__DBG ? window.__DBG.pos : "нет __DBG"')
        print('стартовый индекс:', missing)
        p = os.path.join(SHOTS, 'vn2_cover_%s.png' % TAG)
        b.shot(p)
        out.append(p)

        b.js("document.getElementById('start').click()")
        b.wait_js('window.__DBG.started', timeout=20)
        time.sleep(1.0)
        for i, step in enumerate([1, 2]):
            for _ in range(step):
                b.js("document.getElementById('next').click()")
                time.sleep(0.35)
            p = os.path.join(SHOTS, 'vn2_page%d_%s.png' % (i + 1, TAG))
            b.shot(p)
            out.append(p)

        for _ in range(90):
            b.js("document.getElementById('next').click()")
            time.sleep(0.05)
        time.sleep(1.0)
        pos = b.js('window.__DBG.pos')
        fork = b.js("!!document.getElementById('fork') && "
                    "document.getElementById('fork').classList.contains('show')")
        print('страница:', pos, '| панель развилки:', fork)
        p = os.path.join(SHOTS, 'vn2_fork_%s.png' % TAG)
        b.shot(p)
        out.append(p)

        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        print('исключений JS:', len(errs))
    finally:
        b.close()
        srv.terminate()
    for p in out:
        print('снимок:', os.path.relpath(p, ROOT), os.path.getsize(p), 'Б')


if __name__ == '__main__':
    main()
