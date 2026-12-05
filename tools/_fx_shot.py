#!/usr/bin/env python3
"""Снимки эффектов КОДОМ (@fx) из реальной папки vn2/. 0 ₽.

Мигалки милиции во дворе и тёплый свет в конце коридора — CSS поверх кадра,
проверяем глазами Ивана: два снимка 1600x900.

    python3 tools/_fx_shot.py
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
SHOTS = os.path.join(ROOT, '_shots')
W, H = 1600, 900


def main():
    os.makedirs(SHOTS, exist_ok=True)
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT),
                            '--bind', '127.0.0.1', '--directory', ROOT],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    b = Browser(W, H)
    out = []
    try:
        for tag, node, page, pause in [('fx_migalki', 3, 6, 1.1),
                                       ('fx_svet', 4, 1, 2.2)]:
            url = ('http://127.0.0.1:%d/vn2/index.html?credits=0&instant=1'
                   '&voice=0&music=0&node=%d&page=%d' % (PORT, node, page))
            b.navigate(url, wait=2.0)
            time.sleep(pause)                  # дать анимации раскрутиться
            cls = b.js("document.getElementById('fx').className")
            p = os.path.join(SHOTS, '%s.png' % tag)
            b.shot(p)
            out.append((p, cls))
        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        print('исключений JS:', len(errs))
    finally:
        b.close()
        srv.terminate()
    for p, cls in out:
        print('снимок: %-28s %7d Б  #fx=%r'
              % (os.path.relpath(p, ROOT), os.path.getsize(p), cls))


if __name__ == '__main__':
    main()
