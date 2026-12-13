# -*- coding: utf-8 -*-
"""Проверка титров истории 2 на ЛОКАЛЬНОЙ сборке: тема титров, ролл, снимок.

    python3 tools/_cr_check.py

Поднимает http.server на 127.0.0.1:8761 в папке проекта, открывает vn2 в
режиме скриншота сразу на титрах и читает состояние музыки из __CR.state().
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

PORT = 8761
SHOTS = os.path.join(ROOT, '_shots')


def free_port(p):
    s = socket.socket()
    try:
        s.bind(('127.0.0.1', p))
        return True
    except OSError:
        return False
    finally:
        s.close()


port = PORT
while not free_port(port):
    port += 1
PY = shutil.which('python3') or 'python3'          # sys.executable в песочнице пустой
srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
BASE = 'http://127.0.0.1:%d/vn2/' % port
ok = 0
bad = 0
try:
    b = Browser(1600, 900)
    try:
        # реальный путь: последняя страница финала «Уйти» (узел 6, 28 стр.) -> конец
        b.navigate(BASE + '?age=0&instant=1&voice=0&node=6&page=27', wait=5.0)
        time.sleep(2.5)
        before = b.js('window.__CR && window.__CR.state()')
        print('до конца:', before and before.get('key'))
        b.js('document.getElementById("next").click()')
        time.sleep(2.5)
        st = b.js('window.__CR && window.__CR.state()')
        cr_h = b.js('(document.getElementById("crlist")||{}).offsetHeight||0')
        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        print('титры открыты:', st and st.get('open'), '| высота ролла:', cr_h, 'px')
        print('музыка:', st)
        p = os.path.join(SHOTS, 'cr_credits.png')
        b.shot(p)
        print('снимок', os.path.basename(p), os.path.getsize(p), 'Б')

        def check(name, cond):
            global ok, bad
            if cond:
                ok += 1
                print('  ok  ', name)
            else:
                bad += 1
                print('  BAD ', name)

        check('титры показаны', bool(st and st.get('open')))
        check('играет трек тизера', 'stories_teaser_cue_a_0.mp3' in (st or {}).get('src', ''))
        check('музыка не на паузе', not (st or {}).get('paused', True))
        check('громкость полная', abs(float((st or {}).get('vol', 0)) - 1.0) < 0.05)
        check('ключ темы cr', (st or {}).get('key') == 'cr')
        check('js-ошибок нет', not errs)

        # закрыть титры -> музыка возвращается к теме сцены
        b.js('window.__CR.close()')
        time.sleep(1.5)
        st2 = b.js('window.__CR && window.__CR.state()')
        print('после закрытия:', st2)
        check('после титров тема вернулась', 'stories_teaser' not in (st2 or {}).get('src', ''))

        # вертикальный кадр: титры не должны перекрываться кнопками
        b2 = Browser(390, 844)
        try:
            b2.navigate(BASE + '?age=0&instant=1&voice=0&node=99&credits=1&crpos=0.35', wait=5.0)
            time.sleep(2.5)
            p2 = os.path.join(SHOTS, 'cr_credits_phone.png')
            b2.shot(p2)
            print('снимок', os.path.basename(p2), os.path.getsize(p2), 'Б')
            errs2 = [e for e in b2.logs if e.get('method') == 'Runtime.exceptionThrown']
            check('телефон: js-ошибок нет', not errs2)
        finally:
            b2.close()
    finally:
        b.close()
finally:
    srv.terminate()
print('ИТОГ: ok=%d bad=%d' % (ok, bad))
sys.exit(1 if bad else 0)
