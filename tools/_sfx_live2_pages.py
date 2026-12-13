# -*- coding: utf-8 -*-
"""Живая проверка на GitHub Pages: сирена #80/#81 и писк #101.

  python3 tools/_sfx_live2_pages.py
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn2/index.html'
PROBE_S = "JSON.stringify(window.__DBG && window.__DBG.sfx || null)"
PROBE_M = "JSON.stringify(window.__DBG && window.__DBG.music || null)"


def sfx(b):
    return json.loads(b.js(PROBE_S) or 'null') or {}


def music(b):
    return json.loads(b.js(PROBE_M) or 'null') or {}


b = Browser(1600, 900)
ok, fail = 0, []
try:
    b.navigate(BASE + '?node=3&page=20', wait=2.5)
    s = sfx(b)
    print('== #80 сирена: %s paused=%s t=%.2f dur=%.2f ducked=%s' %
          (s.get('src'), s.get('paused'), s.get('t', 0), s.get('dur') or 0, s.get('ducked')))
    if 'sirena.mp3' in (s.get('src') or '') and not s.get('paused'):
        ok += 1
    else:
        fail.append('#80')
    t0 = s.get('t', 0)
    b.js('document.getElementById("stage").click()')
    time.sleep(1.0)
    s2 = sfx(b)
    print('== #81: %s paused=%s t=%.2f' % (s2.get('src'), s2.get('paused'), s2.get('t', 0)))
    if 'sirena.mp3' in (s2.get('src') or '') and s2.get('t', 0) > t0 + 0.3:
        ok += 1
    else:
        fail.append('#81 continue')

    b.navigate(BASE + '?node=5&page=5', wait=2.5)
    s3 = sfx(b)
    m3 = music(b)
    print('== #101 писк: %s paused=%s t=%.2f dur=%.2f ducked=%s  музыка duck=%.2f' %
          (s3.get('src'), s3.get('paused'), s3.get('t', 0), s3.get('dur') or 0,
           s3.get('ducked'), m3.get('duck', 1)))
    if 'monitor_pisk.mp3' in (s3.get('src') or '') and abs((s3.get('dur') or 0) - 8.6) < 0.2:
        ok += 1
    else:
        fail.append('#101')
    errs = [e for e in b.errors() if 'favicon' not in e]
    print('JS-ошибок: %d' % len(errs))
finally:
    b.close()

print('ИТОГ: %d ok, %d проблем' % (ok, len(fail)))
for f in fail:
    print('  !', f)
