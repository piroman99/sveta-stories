# -*- coding: utf-8 -*-
"""Живой GitHub Pages истории 2 (/vn2/): открывается, развилка работает, ошибок нет.

    python3 tools/_stories_live2.py [ширина] [высота]

Снимает обложку и экран выбора. Своих глаз нет: вердикт «как выглядит» — за Иваном,
здесь только цифры и скриншоты.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn2/'
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1600
H = int(sys.argv[2]) if len(sys.argv) > 2 else 900
TAG = 'phone' if H > W else '%dx%d' % (W, H)
SHOTS = os.path.join(ROOT, '_shots')
Q = '?instant=1&auto=0&voice=0&music=0'


def main():
    os.makedirs(SHOTS, exist_ok=True)
    bad = []
    b = Browser(W, H)
    try:
        b.navigate(BASE + Q, wait=3.0)
        if not b.wait_js('window.VN && window.VN.nodes', timeout=45):
            print('FAIL: content.js не поднялся')
            return 1
        info = b.js("JSON.stringify({t:window.VN.title, e:window.VN.episode,"
                    " s:window.VN.story, n:window.VN.nodes.length,"
                    " p:window.VN.nodes.reduce((a,x)=>a+x.pages.length,0)})")
        print('живой content.js:', info)
        d = json.loads(info)
        local = json.loads(open(os.path.join(ROOT, 'vn2', 'content.js'), encoding='utf-8')
                           .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
        for k, want in (('t', local['title']), ('s', local['story'])):
            if d[k] != want:
                bad.append('%s: живой %r, в репо %r' % (k, d[k], want))
        if d['n'] != len(local['nodes']):
            bad.append('узлов: живой %d, в репо %d' % (d['n'], len(local['nodes'])))
        p = os.path.join(SHOTS, 'vn2_live_cover_%s.png' % TAG)
        b.shot(p)
        b.js("document.getElementById('start').click()")
        b.wait_js('window.__DBG.started', timeout=25)
        time.sleep(0.8)
        for _ in range(120):
            b.js("document.getElementById('next').click()")
            time.sleep(0.04)
        time.sleep(1.0)
        pos = b.js('window.__DBG.pos')
        fork = b.js("!!document.getElementById('fork') && "
                    "document.getElementById('fork').classList.contains('show')")
        print('страница:', pos, '| панель развилки:', fork)
        if not fork:
            bad.append('панель развилки не показалась')
        p2 = os.path.join(SHOTS, 'vn2_live_fork_%s.png' % TAG)
        b.shot(p2)
        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        print('исключений JS:', len(errs))
        if errs:
            bad.append('js: %s' % str(errs[0])[:200])
        for f in (p, p2):
            print('снимок:', os.path.relpath(f, ROOT), os.path.getsize(f), 'Б')
    finally:
        b.close()
    print('FAIL: %s' % '; '.join(bad) if bad else 'живая страница ok')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())