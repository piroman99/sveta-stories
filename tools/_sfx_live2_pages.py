# -*- coding: utf-8 -*-
"""Живая проверка на GitHub Pages: выстрелы/сирена #80-#81, писк #101,
скорая за стеной #91-#92.

  python3 tools/_sfx_live2_pages.py

Метаданные mp3 приходят не мгновенно (dur=0.00 сразу после навигации — это
не поломка, а недогруженный файл), поэтому каждая проверка ждёт условия,
а не фиксированные 2.5 с.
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


def wait_sfx(b, pred, timeout=20.0, step=0.4):
    """Ждёт, пока __DBG.sfx удовлетворит предикату; возвращает последний снимок."""
    t = 0.0
    s = sfx(b)
    while t < timeout and not pred(s):
        time.sleep(step)
        t += step
        s = sfx(b)
    return s


b = Browser(1600, 900)
ok, fail = 0, []
try:
    # 1. выстрелы: сирена мигалки на #80, продолжение на #81
    b.navigate(BASE + '?node=3&page=20', wait=2.0)
    s = wait_sfx(b, lambda x: 'sirena.mp3' in (x.get('src') or '') and not x.get('paused'))
    print('== #80 мигалка: %s paused=%s t=%.2f dur=%.2f ducked=%s' %
          (s.get('src'), s.get('paused'), s.get('t', 0), s.get('dur') or 0, s.get('ducked')))
    if 'sirena.mp3' in (s.get('src') or '') and not s.get('paused'):
        ok += 1
    else:
        fail.append('#80')
    t0 = s.get('t', 0)
    b.js('document.getElementById("stage").click()')
    s2 = wait_sfx(b, lambda x: x.get('t', 0) > t0 + 0.3, timeout=6.0)
    print('== #81: %s paused=%s t=%.2f' % (s2.get('src'), s2.get('paused'), s2.get('t', 0)))
    if 'sirena.mp3' in (s2.get('src') or '') and s2.get('t', 0) > t0 + 0.3:
        ok += 1
    else:
        fail.append('#81 continue')

    # 2. писк монитора на #101
    b.navigate(BASE + '?node=5&page=5', wait=2.0)
    s3 = wait_sfx(b, lambda x: abs((x.get('dur') or 0) - 8.6) < 0.2)
    m3 = music(b)
    print('== #101 писк: %s paused=%s t=%.2f dur=%.2f ducked=%s  музыка duck=%.2f' %
          (s3.get('src'), s3.get('paused'), s3.get('t', 0), s3.get('dur') or 0,
           s3.get('ducked'), m3.get('duck', 1)))
    if 'monitor_pisk.mp3' in (s3.get('src') or '') and abs((s3.get('dur') or 0) - 8.6) < 0.2:
        ok += 1
    else:
        fail.append('#101')

    # 3. скорая за стеной: старт на #91, продолжение через фразы бригады на #92
    b.navigate(BASE + '?node=4&page=1', wait=2.0)
    s4 = wait_sfx(b, lambda x: 'sirena_skoraya.mp3' in (x.get('src') or '')
                  and abs((x.get('dur') or 0) - 18.0) < 0.2)
    m4 = music(b)
    print('== #91 скорая: %s paused=%s t=%.2f dur=%.2f ducked=%s  музыка duck=%.2f' %
          (s4.get('src'), s4.get('paused'), s4.get('t', 0), s4.get('dur') or 0,
           s4.get('ducked'), m4.get('duck', 1)))
    if 'sirena_skoraya.mp3' in (s4.get('src') or '') and not s4.get('paused') \
            and abs((s4.get('dur') or 0) - 18.0) < 0.2 \
            and abs(m4.get('duck', 1) - 0.50) < 0.02:
        ok += 1
    else:
        fail.append('#91 скорая / duck 0.50')
    t91 = s4.get('t', 0)

    b.js('document.getElementById("stage").click()')
    s5 = wait_sfx(b, lambda x: x.get('t', 0) > t91 + 0.3, timeout=6.0)
    print('== #92 (продолжение): %s paused=%s t=%.2f' % (s5.get('src'), s5.get('paused'),
                                                         s5.get('t', 0)))
    if 'sirena_skoraya.mp3' in (s5.get('src') or '') and s5.get('t', 0) > t91 + 0.3:
        ok += 1
    else:
        fail.append('#92 продолжение')

    errs = [e for e in b.errors() if 'favicon' not in e]
    print('JS-ошибок: %d' % len(errs))
finally:
    b.close()

print('ИТОГ: %d ok, %d проблем' % (ok, len(fail)))
for f in fail:
    print('  !', f)
