#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Полоса кадров входа «из темноты в свет»: 0 ₽.

python3 tools/_curtain_strip.py [папка] [файл-полосы]
Снимает 6 моментов после клика «Начать» и склеивает в одну картинку
с подписями времени, чтобы вердикт давался глазами, а не по описанию.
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
from PIL import Image, ImageDraw                    # noqa: E402

FOLDER = sys.argv[1] if len(sys.argv) > 1 else 'vn2'
OUT = os.path.join(ROOT, '_shots')
STRIP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, '_curtain_strip.png')
MARKS = (300, 600, 900, 1200, 1800, 3000)
Q = '?age=0&credits=0&voice=0&music=0'


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def luma(im):
    g = im.convert('L').resize((80, 45))
    px = list(g.get_flattened_data())
    return sum(px) / len(px)


def main():
    os.makedirs(OUT, exist_ok=True)
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0),
                                          functools.partial(H, directory=ROOT))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    b = Browser(1280, 720)
    shots = []
    try:
        b.navigate('http://127.0.0.1:%d/%s/index.html%s' % (port, FOLDER, Q), wait=2.5)
        time.sleep(1.0)
        b.js('document.getElementById("start").click()')
        t0 = time.time()
        for ms in MARKS:
            w = ms / 1000.0 - (time.time() - t0)
            if w > 0:
                time.sleep(w)
            p = os.path.join(OUT, '_cs_%04d.png' % ms)
            b.shot(p)
            im = Image.open(p).convert('RGB')
            print('%4d мс  яркость %5.1f' % (ms, luma(im)))
            shots.append((ms, im.resize((426, 240), Image.LANCZOS)))
    finally:
        b.close()
        srv.shutdown()

    pad, lab = 8, 22
    w, h = shots[0][1].size
    strip = Image.new('RGB', (pad + (w + pad) * len(shots),
                              pad + h + lab + pad), (18, 18, 20))
    d = ImageDraw.Draw(strip)
    for i, (ms, im) in enumerate(shots):
        x = pad + i * (w + pad)
        strip.paste(im, (x, pad))
        d.text((x + 2, pad + h + 4), '%d ms' % ms, fill=(230, 230, 230))
    strip.save(STRIP)
    print('полоса:', STRIP, strip.size)


if __name__ == '__main__':
    main()
