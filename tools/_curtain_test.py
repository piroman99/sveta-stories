#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Вход из меню «в темноту и в свет»: замер по кадрам. 0 ₽.

python3 tools/_curtain_test.py [папка]
Кликает «Начать» на заставке и через 150/400/600/900/1300/1800/2400 мс снимает
среднюю яркость экрана, длину текста и состояние #trans. Доказывает, что
затемнение/осветление реально идут, а печать начинается уже на светлом.
"""
import functools
import http.server
import io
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
MARKS = [150, 400, 600, 900, 1300, 1800, 2400]
Q = '?age=0&credits=0&voice=0&music=0'


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def luma(path):
    im = Image.open(path).convert('L').resize((80, 45))
    px = list(im.getdata())
    return sum(px) / len(px)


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
        print('заставка: яркость %.1f' % luma(os.path.join(OUT, '_curt_000.png'))
              if False else '')
        p0 = os.path.join(OUT, '_curt_before.png')
        b.shot(p0)
        print('до клика      яркость %5.1f' % luma(p0))
        b.js('document.getElementById("start").click()')
        t0 = time.time()
        for ms in MARKS:
            wait = ms / 1000.0 - (time.time() - t0)
            if wait > 0:
                time.sleep(wait)
            p = os.path.join(OUT, '_curt_%04d.png' % ms)
            b.shot(p)
            el = (time.time() - t0) * 1000
            info = b.js('JSON.stringify({len:(document.getElementById("text").textContent||"").length,'
                        'tx:(document.getElementById("text").textContent||"").slice(0,22),'
                        'trans:(document.getElementById("trans")||{}).className,'
                        'hud:document.getElementById("hud").className,'
                        'pos:(window.__dbg||{}).pos})')
            print('%4d мс (факт %4.0f)  яркость %5.1f  %s'
                  % (ms, el, luma(p), info))
    finally:
        b.close()
        srv.shutdown()


if __name__ == '__main__':
    main()
