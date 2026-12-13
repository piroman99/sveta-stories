# -*- coding: utf-8 -*-
"""Замер стыка «последняя страница -> титры» и «титры -> экран конца».

Идём по страницам кликами «далее», пока не откроются титры, затем ждём
окончания ролла. Каждые 40 мс пишем ключ трека, громкость и позицию.

    python3 tools/_cr_fade_probe.py [--live] [--node N --page P]
"""
import json as _j
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402


def arg(name, dflt):
    a = sys.argv
    return int(a[a.index(name) + 1]) if name in a else dflt


node = arg('--node', 6)
page = arg('--page', 18)
live = '--live' in sys.argv
q = '?age=0&instant=1&voice=0&node=%d&page=%d' % (node, page)
URL = ('https://piroman99.github.io/sveta-stories/vn2/' + q) if live else \
      ('file://' + os.path.join(ROOT, 'vn2', 'index.html') + q)

b = Browser(1280, 720)
rows = []
try:
    b.navigate(URL, wait=5.0)
    time.sleep(1.5)
    b.js('''window.__SAMP = []; window.__SAMP_T = setInterval(function(){
      var m = window.__DBG.music;
      window.__SAMP.push([performance.now()/1000, m.key, +m.vol.toFixed(3),
                          +m.t.toFixed(2), m.paused?1:0]);
    }, 40); 1''')
    for i in range(40):
        st = _j.loads(b.js('JSON.stringify({open: window.__CR.state().open})'))
        if st['open']:
            break
        b.js('document.getElementById("next").click()')
        time.sleep(1.0)
    # ждём конец ролла (или 100 с)
    t_end = time.time() + 100
    while time.time() < t_end:
        st = _j.loads(b.js('JSON.stringify({open: window.__CR.state().open})'))
        if not st['open']:
            break
        time.sleep(0.5)
    time.sleep(1.5)
    rows = _j.loads(b.js('JSON.stringify(window.__SAMP)'))
    b.js('clearInterval(window.__SAMP_T)')
finally:
    b.close()

if not rows:
    raise SystemExit('замер пуст')
t0 = rows[0][0]
prev = None
for t, key, vol, ct, paused in rows:
    cur = (key, paused)
    mark = ''
    if prev is not None and cur != prev:
        mark = '   <=== СМЕНА: %s paused=%d vol=%.3f t=%.2f' % (key, paused, vol, ct)
    prev = cur
    if mark or vol < 0.999:
        print('%7.2f  %-8s vol=%.3f  t=%6.2f  paused=%d%s' % (t - t0, key, vol, ct, paused, mark))
print('--- итог: последняя запись', rows[-1][1], 'vol=%.3f' % rows[-1][2],
      't=%.2f' % rows[-1][3], 'paused=%d' % rows[-1][4])
