# -*- coding: utf-8 -*-
"""Снимок титров на телефоне (390x844) — не перекрывают ли их кнопки."""
import os, shutil, socket, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser

PY = shutil.which('python3') or 'python3'
port = 8778
s = socket.socket(); s.bind(('127.0.0.1', port)); s.close()
srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
try:
    b = Browser(390, 844)
    try:
        for p in (0.20, 0.45, 0.70):
            b.navigate('http://127.0.0.1:%d/vn2/?age=0&voice=0&music=0&node=99&credits=1&crpos=%.2f'
                       % (port, p), wait=4.0)
            time.sleep(1.2)
            out = os.path.join(ROOT, '_shots', 'cr_phone_%02d.png' % int(p * 100))
            b.shot(out)
            print(os.path.basename(out), os.path.getsize(out), 'Б')
        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        print('js-ошибок:', len(errs))
    finally:
        b.close()
finally:
    srv.terminate()
