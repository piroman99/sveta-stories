# -*- coding: utf-8 -*-
"""Живая проверка новых звуков (сирена, писк монитора) и ПРОДОЛЖЕНИЯ звука.

  python3 tools/_sfx_live2.py

1. dvor #80 (сирена) → клик → #81: сирена должна ПРОДОЛЖАТЬСЯ (t растёт),
   а не начинаться с нуля.
2. dvor #81 → клик → #82: страница без @sfx — сирена должна остановиться.
3. ostatsya #101 (писк монитора): играет, музыка приглушена.
Слуха нет — только числа из window.__DBG.
"""
import http.server, json, os, socketserver, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

VN = os.path.join(ROOT, 'vn2')
PORT = 8794
PROBE_S = "JSON.stringify(window.__DBG && window.__DBG.sfx || null)"
PROBE_M = "JSON.stringify(window.__DBG && window.__DBG.music || null)"
PROBE_P = "window.__DBG ? window.__DBG.pos : -1"


def serve():
    os.chdir(VN)

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def sfx(b):
    return json.loads(b.js(PROBE_S) or 'null') or {}


def music(b):
    return json.loads(b.js(PROBE_M) or 'null') or {}


def go(b, node, page, wait=1.2):
    b.navigate('http://127.0.0.1:%d/index.html?node=%d&page=%d' % (PORT, node, page), wait=wait)


def click(b, wait=0.9):
    b.js('document.getElementById("stage").click()')
    time.sleep(wait)


def main():
    httpd = serve()
    ok = 0
    fail = []
    try:
        b = Browser(1600, 900)
        try:
            # 1. сирена на #80 и продолжение на #81
            go(b, 3, 20)
            s1 = sfx(b)
            print('== #80 сирена: src=%s paused=%s t=%.2f dur=%.2f ducked=%s'
                  % (s1.get('src'), s1.get('paused'), s1.get('t', 0), s1.get('dur') or 0,
                     s1.get('ducked')))
            if 'sirena.mp3' in (s1.get('src') or '') and not s1.get('paused'):
                ok += 1
            else:
                fail.append('#80 сирена не играет')
            t80 = s1.get('t', 0)
            m80 = music(b)
            print('   музыка: vol=%.2f duck=%.2f' % (m80.get('vol', 1), m80.get('duck', 1)))

            click(b)
            p = b.js(PROBE_P)
            s2 = sfx(b)
            print('== #81 (pos=%s): src=%s paused=%s t=%.2f ducked=%s'
                  % (p, s2.get('src'), s2.get('paused'), s2.get('t', 0), s2.get('ducked')))
            if 'sirena.mp3' in (s2.get('src') or '') and s2.get('t', 0) > t80 + 0.3:
                print('   ПРОДОЛЖЕНИЕ: t %.2f -> %.2f (не с нуля)' % (t80, s2.get('t', 0)))
                ok += 1
            else:
                fail.append('#81 сирена не продолжилась (t %.2f -> %.2f)' % (t80, s2.get('t', 0)))

            # 2. страница без @sfx — звук снимается
            click(b)
            p = b.js(PROBE_P)
            s3 = sfx(b)
            m3 = music(b)
            print('== #82 (pos=%s): src=%s paused=%s  музыка vol=%.2f duck=%.2f'
                  % (p, s3.get('src') or '—', s3.get('paused'), m3.get('vol', 1),
                     m3.get('duck', 1)))
            if s3.get('paused') and (m3.get('duck', 1) > 0.9):
                print('   звук снят, музыка вернулась')
                ok += 1
            else:
                fail.append('#82 звук не снят / музыка не вернулась')

            # 3. писк монитора на #101
            go(b, 5, 5)
            s4 = sfx(b)
            m4 = music(b)
            print('== #101 писк: src=%s paused=%s t=%.2f dur=%.2f ducked=%s  музыка duck=%.2f'
                  % (s4.get('src'), s4.get('paused'), s4.get('t', 0), s4.get('dur') or 0,
                     s4.get('ducked'), m4.get('duck', 1)))
            if 'monitor_pisk.mp3' in (s4.get('src') or '') and not s4.get('paused') \
                    and abs((s4.get('dur') or 0) - 8.6) < 0.2:
                ok += 1
            else:
                fail.append('#101 писк не играет или не 8.6 с')

            # 4. сирена скорой за стеной: старт на #91 (до фраз бригады), продолжение
            # на #92 и снятие на #93. ?page=N — СМЕЩЕНИЕ внутри узла (0-based):
            # koridor page=1 = #91, page=2 = #92, page=3 = #93
            go(b, 4, 1)
            s5 = sfx(b)
            m5 = music(b)
            print('== #91 скорая: src=%s paused=%s t=%.2f dur=%.2f ducked=%s  музыка duck=%.2f'
                  % (s5.get('src'), s5.get('paused'), s5.get('t', 0), s5.get('dur') or 0,
                     s5.get('ducked'), m5.get('duck', 1)))
            if 'sirena_skoraya.mp3' in (s5.get('src') or '') and not s5.get('paused') \
                    and abs((s5.get('dur') or 0) - 18.0) < 0.2 \
                    and abs(m5.get('duck', 1) - 0.50) < 0.02:
                ok += 1
            else:
                fail.append('#91 скорая не играет или dur/duck не те')
            t91 = s5.get('t', 0)

            click(b)
            p = b.js(PROBE_P)
            s6 = sfx(b)
            m6 = music(b)
            print('== #92 (pos=%s): src=%s paused=%s t=%.2f ducked=%s  музыка duck=%.2f'
                  % (p, s6.get('src'), s6.get('paused'), s6.get('t', 0), s6.get('ducked'),
                     m6.get('duck', 1)))
            if 'sirena_skoraya.mp3' in (s6.get('src') or '') and not s6.get('paused') \
                    and s6.get('t', 0) > t91 + 0.3:
                print('   ПРОДОЛЖЕНИЕ через фразы бригады: t %.2f -> %.2f'
                      % (t91, s6.get('t', 0)))
                ok += 1
            else:
                fail.append('#92 сирена не продолжилась (t %.2f -> %.2f)'
                            % (t91, s6.get('t', 0)))

            click(b)
            p = b.js(PROBE_P)
            s7 = sfx(b)
            m7 = music(b)
            print('== #93 (pos=%s): src=%s paused=%s t=%.2f  музыка duck=%.2f'
                  % (p, s7.get('src') or '—', s7.get('paused'), s7.get('t', 0),
                     m7.get('duck', 1)))
            if 'sirena_skoraya.mp3' in (s7.get('src') or '') and not s7.get('paused'):
                print('   сирена живёт до конца файла (страницы её не снимают)')
                ok += 1
            else:
                fail.append('#93 сирена оборвалась раньше конца файла')

            # 5. файл кончился — музыка возвращается сама
            t_end = 0.0
            while t_end < 22.0:
                s8 = sfx(b)
                m8 = music(b)
                if s8.get('paused') and m8.get('vol', 1) > 0.9:
                    break
                time.sleep(0.5)
                t_end += 0.5
            print('== конец файла через %.1f с: paused=%s  музыка vol=%.2f'
                  % (t_end, s8.get('paused'), m8.get('vol', 1)))
            if s8.get('paused') and m8.get('vol', 1) > 0.9:
                print('   музыка вернулась')
                ok += 1
            else:
                fail.append('после конца сирены музыка не вернулась')

            errs = [e for e in b.errors() if 'favicon' not in e]
            print('== JS-ошибок: %d' % len(errs))
            for e in errs[:5]:
                print('   ', e)
        finally:
            b.close()
    finally:
        httpd.shutdown()

    print('ИТОГ: %d ok, %d проблем' % (ok, len(fail)))
    for f in fail:
        print('  !', f)
    return 0 if not fail else 1


if __name__ == '__main__':
    sys.exit(main())
