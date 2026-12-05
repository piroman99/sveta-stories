#!/usr/bin/env python3
"""Снимки ЖИВОГО vn2 (Pages) — как Иван смотрит с телефона. 0 ₽."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
from _cdp import Browser                          # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn2/'
Q = '?age=0&credits=0&instant=1&voice=0&music=0'
OUT = os.path.join(ROOT, '_shots')
SHOTS = [
    ('live_fork_1600', 1600, 900, Q + '&node=4&page=5', 3.0),
    ('live_fx_svet', 1600, 900, Q + '&node=4&page=2', 2.0),
    ('live_fork_390', 390, 844, Q + '&node=4&page=5', 3.0),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    for tag, w, h, q, pause in SHOTS:
        b = Browser(w, h)
        try:
            b.navigate(BASE + q, wait=3.0)
            time.sleep(pause)
            cls = b.js("document.getElementById('fx').className")
            pos = b.js("(window.__dbg||{}).pos")
            shown = b.js("document.getElementById('fork').classList.contains('show')")
            p = os.path.join(OUT, tag + '.png')
            b.shot(p)
            errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
            print('%-16s %dx%d  fx=%r  выбор=%s  js-ошибок=%d  %d Б'
                  % (tag, w, h, cls, shown, len(errs), os.path.getsize(p)))
        finally:
            b.close()


if __name__ == '__main__':
    main()
