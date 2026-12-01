# -*- coding: utf-8 -*-
"""Проверка двух тем «Светы. Историй» в живом движке (headless Chromium, реальное время).

    python3 tools/_music_check.py

Что проверяем (своих глаз и слуха у меня нет — только цифры):
  1) в content.js оба трека объявлены и файлы есть в vn/audio;
  2) на узлах выходного (0,3) играет тема `vyhodnoy`, на «Понедельнике» (4) — `buden`;
  3) при переходе 3 -> 4 трек меняется ОДИН раз, без откатов currentTime и без паузы.
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

PROBE = "(() => { const m = window.__DBG && window.__DBG.music; return JSON.stringify(m || null); })()"


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def serve():
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0),
                                          functools.partial(H, directory=ROOT))
    srv.daemon_threads = True
    srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def main():
    data = json.loads(open(os.path.join(ROOT, 'vn', 'content.js'), encoding='utf-8')
                      .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
    fails = []

    music = data.get('music') or {}
    for key, rel in music.items():
        p = os.path.join(ROOT, 'vn', rel)
        ok = os.path.exists(p)
        print('трек %-10s %-34s %s %s' % (key, rel, os.path.getsize(p) if ok else '-',
                                         'ok' if ok else 'НЕТ ФАЙЛА'))
        if not ok:
            fails.append('нет файла %s' % rel)
    for nd in data['nodes']:
        print('  узел %-11s тема %s' % (nd['id'], nd['music']))
        if nd['music'] not in music:
            fails.append('узел %s: темы %r нет в D.music' % (nd['id'], nd['music']))

    ids = [n['id'] for n in data['nodes']]
    i_weekend = ids.index('skameyka')
    i_buden = ids.index('ponedelnik')

    srv, port = serve()
    b = Browser(1280, 720)
    try:
        url = ('http://127.0.0.1:%d/vn/index.html?node=%d&page=0&instant=1&auto=0'
               '&text=1&voice=0&music=1' % (port, i_weekend))
        b.navigate(url, wait=2.0)
        b.wait_js('window.VN && document.querySelector("#text").textContent.length > 0',
                  timeout=20)
        b.js('document.querySelector("#start") && document.querySelector("#start").click(), 1')
        time.sleep(1.5)
        seen = []
        for step in range(18):
            st = json.loads(b.js(PROBE) or 'null')
            if st:
                seen.append((step, st.get('key'), round(st.get('t', 0), 2),
                             bool(st.get('paused')), st.get('src')))
            b.js('(() => { const s = document.getElementById("stage");'
                 ' if (s) s.click(); return 1; })()')
            time.sleep(0.7)
        print('\nкадр  тема       t(с)  пауза  файл')
        for step, key, t, paused, src in seen:
            print('%3d   %-9s %6.2f  %-5s  %s' % (step, key, t, paused, src))

        keys = [s[1] for s in seen if s[1]]
        if 'vyhodnoy' not in keys:
            fails.append('тема vyhodnoy не включилась')
        if keys and keys[-1] != 'buden':
            fails.append('на последнем кадре тема %r, ожидалась buden' % keys[-1])
        switch = [i for i in range(1, len(keys)) if keys[i] != keys[i - 1]]
        if len(switch) > 1:
            fails.append('тема переключалась %d раз(а): %s' % (len(switch), keys))
        if any(s[3] for s in seen[1:]):
            fails.append('трек вставал на паузу по ходу листания')
        # currentTime не должен откатываться, кроме момента смены трека
        prev = None
        for i, s in enumerate(seen):
            if prev is not None and s[1] == seen[i - 1][1] and s[2] + 0.3 < seen[i - 1][2]:
                fails.append('трек перезапустился на шаге %d (%s: %.2f -> %.2f)'
                             % (i, s[1], seen[i - 1][2], s[2]))
            prev = s
        errs = b.errors()
        print('\njs-ошибок:', len(errs))
        if errs:
            fails.append('js-ошибки: %s' % errs[:3])
    finally:
        b.close()
        srv.shutdown()

    print('\nИТОГ:', 'ok' if not fails else 'ПРОБЛЕМЫ')
    for f in fails:
        print('  -', f)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
