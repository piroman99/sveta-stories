# -*- coding: utf-8 -*-
"""Снимки ролла титров на локальной сборке в нескольких точках (?crpos).

    python3 tools/_cr_shots.py vn2 [0.10 0.30 0.55 0.80]
"""
import os
import shutil
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

folder = sys.argv[1] if len(sys.argv) > 1 else 'vn2'
poss = [float(x) for x in sys.argv[2:]] or [0.12, 0.35, 0.62, 0.85]
SHOTS = os.path.join(ROOT, '_shots')
PY = shutil.which('python3') or 'python3'
port = 8765
for _ in range(20):
    s = socket.socket()
    try:
        s.bind(('127.0.0.1', port))
        s.close()
        break
    except OSError:
        port += 1
        s.close()
srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
BASE = 'http://127.0.0.1:%d/%s/' % (port, folder)
try:
    b = Browser(1600, 900)
    try:
        for p in poss:
            # instant=1 НЕ ставим: он вешает #stage.nofx, а тот гасит анимацию
            # ролла (правило #stage.nofx *{animation:none!important}) — титры
            # на снимке будут пустым кадром. Для остановки ролла есть ?crpos.
            b.navigate(BASE + '?age=0&voice=0&music=0&node=99&credits=1&crpos=%.2f' % p,
                       wait=4.0)
            time.sleep(1.6)
            out = os.path.join(SHOTS, 'cr_%s_%02d.png' % (folder, int(p * 100)))
            b.shot(out)
            print('%-34s %7d Б' % (os.path.basename(out), os.path.getsize(out)))
        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        print('js-ошибок:', len(errs))
    finally:
        b.close()
finally:
    srv.terminate()
