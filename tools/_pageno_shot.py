#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Снимки локальной сборки: как выглядит номер страницы (#pageno). 0 ₽.

python3 tools/_pageno_shot.py [папка]   # по умолчанию vn2
Снимает альбом 1600x900 и портрет 390x844 на двух страницах, читает текст
#chlabel/#pageno и считает, что номер совпадает с ожидаемым.
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

FOLDER = sys.argv[1] if len(sys.argv) > 1 else 'vn2'
OUT = os.path.join(ROOT, '_shots')
Q = '?age=0&credits=0&instant=1&voice=0&music=0'
SHOTS = [
    ('pageno_1600_p1', 1600, 900, Q + '&node=0&page=0', 2.5),
    ('pageno_1600_dvor', 1600, 900, Q + '&node=3&page=5', 2.5),
    ('pageno_390_p1', 390, 844, Q + '&node=0&page=0', 2.5),
    ('pageno_390_dvor', 390, 844, Q + '&node=3&page=5', 2.5),
]


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    os.makedirs(OUT, exist_ok=True)
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0),
                                          functools.partial(H, directory=ROOT))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    try:
        for tag, w, h, q, pause in SHOTS:
            b = Browser(w, h)
            try:
                b.navigate('http://127.0.0.1:%d/%s/index.html%s' % (port, FOLDER, q),
                           wait=2.5)
                time.sleep(pause)
                info = b.js(
                    'JSON.stringify({lbl:(document.getElementById("chlabel")||{}).textContent,'
                    'num:(document.getElementById("pageno")||{}).textContent,'
                    'pos:(window.__dbg||{}).pos,'
                    'rect:(function(){var e=document.getElementById("pageno");'
                    'if(!e)return null;var r=e.getBoundingClientRect();'
                    'return [Math.round(r.left),Math.round(r.top),Math.round(r.width),'
                    'Math.round(r.height)];})()})')
                p = os.path.join(OUT, tag + '.png')
                b.shot(p)
                errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
                print('%-16s %dx%d  %s  js-ошибок=%d  %d Б'
                      % (tag, w, h, info, len(errs), os.path.getsize(p)))
            finally:
                b.close()
    finally:
        srv.shutdown()


if __name__ == '__main__':
    main()
