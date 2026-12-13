# -*- coding: utf-8 -*-
"""Живая проверка @sfx на локальной сборке: звук играет, музыка приглушается.

  python3 tools/_sfx_live.py

Поднимает http.server в vn2/ на 127.0.0.1, гоняет headless Chromium по
?node=3&page=13 (узел dvor, страница «Три выстрела…») и по page=17 (осечка),
читает window.__DBG.music / __DBG.sfx. Слуха у меня нет — только числа.
"""
import http.server, json, os, socketserver, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

VN = os.path.join(ROOT, 'vn2')
PORT = 8793


def serve():
    os.chdir(VN)

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


PROBE_M = "JSON.stringify(window.__DBG && window.__DBG.music || null)"
PROBE_S = "JSON.stringify(window.__DBG && window.__DBG.sfx || null)"


def check(b, page, label, wait=0.7):
    b.navigate('http://127.0.0.1:%d/index.html?node=3&page=%d' % (PORT, page), wait=wait)
    rows = []
    for k in range(8):
        m = json.loads(b.js(PROBE_M) or 'null')
        s = json.loads(b.js(PROBE_S) or 'null')
        rows.append((k * 0.4, m, s))
        time.sleep(0.4)
    errs = [e for e in b.errors() if 'favicon' not in e]
    print('== %s (node=3 page=%d)' % (label, page))
    for t, m, s in rows:
        if not m:
            print('  нет __DBG'); break
        print('  t=%.1f  музыка vol=%.2f duck=%.2f paused=%s t=%.2f  |  sfx %s'
              % (t, m['vol'], m['duck'], m['paused'], m['t'],
                 ('%s paused=%s t=%.2f dur=%.2f ducked=%s'
                  % (s['src'] or '—', s['paused'], s['t'], s['dur'] or 0, s['ducked']))
                 if s else '—'))
    if errs:
        print('  JS-ОШИБКИ:', errs[:5])
    else:
        print('  JS-ошибок нет')


def main():
    httpd = serve()
    try:
        b = Browser(1600, 900)
        try:
            check(b, 13, 'выстрелы')
            check(b, 17, 'осечка')
            check(b, 14, 'соседняя страница (звука быть не должно)')
            # кнопка скорости жива после патча (не должна была пострадать)
            b.navigate('http://127.0.0.1:%d/index.html?node=3&page=13' % PORT, wait=0.8)
            seq = []
            for _ in range(4):
                b.js('document.getElementById("t-rate").click()')
                seq.append(b.js('document.getElementById("t-rate").textContent'))
            print('== кнопка скорости: %s' % ' -> '.join(seq))
            errs = [e for e in b.errors() if 'favicon' not in e]
            print('  JS-ошибок: %d' % len(errs))
            for e in errs[:5]:
                print('   ', e)
        finally:
            b.close()
    finally:
        httpd.shutdown()


if __name__ == '__main__':
    main()
