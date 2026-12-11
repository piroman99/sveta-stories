#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""?pageno=0 — номера нет; без него — есть. Проверка на локальной сборке."""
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

JS = ('JSON.stringify({num:(document.getElementById("pageno")||{}).textContent,'
      'disp:(document.getElementById("pageno")||{}).style.display,'
      'lbl:(document.getElementById("chlabel")||{}).textContent})')


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]
try:
    for extra in ('', '&pageno=0'):
        b = Browser(1200, 700)
        try:
            b.navigate('http://127.0.0.1:%d/vn2/index.html?age=0&credits=0&instant=1'
                       '&voice=0&music=0&node=3&page=5%s' % (port, extra), wait=1.5)
            time.sleep(0.8)
            print('%-12r -> %s' % (extra or '(обычно)', b.js(JS)))
        finally:
            b.close()
finally:
    srv.shutdown()
