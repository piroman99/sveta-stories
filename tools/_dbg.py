#!/usr/bin/env python3
"""Быстрая проверка загрузки страницы сборника (отладка снимков)."""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *a):
        sys.stderr.write('  HTTP %s\n' % (fmt % a))


srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0),
                                      functools.partial(H, directory=ROOT))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]
b = Browser(1600, 900)
try:
    url = ('http://127.0.0.1:%d/vn/index.html?node=mashina&page=0&instant=1&auto=0'
           '&text=1&voice=0&music=0' % port)
    b.navigate(url, wait=3.0)
    print(b.js('JSON.stringify({VN: !!window.VN, nodes: window.VN && window.VN.nodes.length,'
               ' bodies: document.body.className, text: document.querySelector("#text").textContent,'
               ' scr: [...document.querySelectorAll(".screen")].filter(e=>e.classList.contains("show")).map(e=>e.id),'
               ' err: window.__ERR || null})'))
    print('logs:', [json.dumps(m)[:200] for m in b.errors()[:8]])
finally:
    b.close()
    srv.shutdown()
