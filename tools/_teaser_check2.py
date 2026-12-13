# -*- coding: utf-8 -*-
"""Проверка тизера в локальной сборке: путь в content.js, файл, метаданные, играет."""
import json as _j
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

PY = shutil.which('python3') or 'python3'
port = 8790
for _ in range(30):
    s = socket.socket()
    try:
        s.bind(('127.0.0.1', port))
        s.close()
        break
    except OSError:
        s.close()
        port += 1
srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
ok = bad = 0


def check(name, cond, extra=''):
    global ok, bad
    if cond:
        ok += 1
        print('  ok  ', name, extra)
    else:
        bad += 1
        print('  BAD ', name, extra)


try:
    b = Browser(1280, 720)
    try:
        b.navigate('http://127.0.0.1:%d/vn2/?age=0&voice=0&music=0' % port, wait=5.0)
        time.sleep(2.0)
        d = _j.loads(b.js('''JSON.stringify((()=>{const btn=document.getElementById('teaser');
          return {btnHidden: btn ? btn.hidden : null,
                  avm: (window.VN && window.VN.avm) || ''};})())'''))
        print('тизер:', d)
        check('кнопка тизера видна', d.get('btnHidden') is False)
        check('в content.js путь media/teaser_v3.mp4',
              'media/teaser_v3.mp4' in (d.get('avm') or ''), d.get('avm'))
        b.js('document.getElementById("teaser").click()')
        time.sleep(1.0)
        b.js('(document.querySelector("#cage .cage-go")||{click(){}}).click()')   # 18+ карточка движка
        time.sleep(3.5)
        meta = _j.loads(b.js('''JSON.stringify((()=>{const a=document.getElementById('avm');
          return {src:(a.currentSrc||a.src||'').split('/').pop(), d:a.duration||0,
                  w:a.videoWidth||0, h:a.videoHeight||0, paused:a.paused, t:a.currentTime};})())'''))
        print('метаданные:', meta)
        check('файл teaser_v3.mp4', 'teaser_v3.mp4' in (meta.get('src') or ''), meta.get('src'))
        check('длительность 30 с', abs(float(meta.get('d') or 0) - 30.0) < 0.6, str(meta.get('d')))
        check('кадр 1280x720', (meta.get('w'), meta.get('h')) == (1280, 720),
              '%sx%s' % (meta.get('w'), meta.get('h')))
        check('ролик играет', not meta.get('paused') and (meta.get('t') or 0) > 0.3,
              str(meta.get('t')))
        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        check('js-ошибок нет', not errs)
    finally:
        b.close()
finally:
    srv.terminate()
print('ИТОГ: ok=%d bad=%d' % (ok, bad))
sys.exit(1 if bad else 0)
