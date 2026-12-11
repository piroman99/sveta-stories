#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Два снимка входа «из темноты в свет»: 0 ₽.

python3 tools/_curtain_shots.py [папка]
Снимает через 600 мс (темнота) и 2200 мс (свет + текст) и печатает яркость.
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
from PIL import Image                               # noqa: E402

FOLDER = sys.argv[1] if len(sys.argv) > 1 else 'vn2'
OUT = os.path.join(ROOT, '_shots')
Q = '?age=0&credits=0&voice=0&music=0'


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def luma(path):
    im = Image.open(path).convert('L').resize((80, 45))
    return sum(im.get_flattened_data()) / (80 * 45)


def main():
    os.makedirs(OUT, exist_ok=True)
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0),
                                          functools.partial(H, directory=ROOT))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    b = Browser(1600, 900)
    try:
        b.navigate('http://127.0.0.1:%d/%s/index.html%s' % (port, FOLDER, Q), wait=2.5)
        time.sleep(1.0)
        b.js('document.getElementById("start").click()')
        t0 = time.time()
        for ms in (600, 2200):
            w = ms / 1000.0 - (time.time() - t0)
            if w > 0:
                time.sleep(w)
            p = os.path.join(OUT, '_curt2_%d.png' % ms)
            b.shot(p)
            print('%4d мс  яркость %5.1f  %s' % (ms, luma(p), p))
    finally:
        b.close()
        srv.shutdown()


if __name__ == '__main__':
    main()
