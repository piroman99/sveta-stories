#!/usr/bin/env python3
"""Обложка сборника: снимок без шума в консоли + геометрия названия.

    python3 tools/_cover.py [W] [H]

Печатает для каждой ширины, сколько строк занимает #tt и не уезжает ли блок
за экран (своих глаз у меня нет — только цифры). Пишет _shots/cover_<W>x<H>.png.
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ZTOOLS = os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools')
sys.path.insert(0, ZTOOLS)
from _cdp import Browser                            # noqa: E402

JS = """(() => {
  const q = s => document.querySelector(s);
  const b = s => { const el = q(s); if (!el) return null; const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize);
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), fs: Math.round(parseFloat(cs.fontSize)),
            lines: Math.round(r.height / lh),
            overX: el.scrollWidth > el.clientWidth + 1}; };
  return JSON.stringify({vw: innerWidth, vh: innerHeight,
    docOverX: document.documentElement.scrollWidth > innerWidth,
    docOverY: document.documentElement.scrollHeight > innerHeight,
    kicker: b('#title .kicker'), tt: b('#tt'), ep: b('#tep'), start: b('#start'),
    ttText: (q('#tt') || {}).textContent, epText: (q('#tep') || {}).textContent});
})()"""


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_a):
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
    sizes = [(1920, 1080), (1600, 900), (1280, 720), (390, 844), (844, 390)]
    if len(sys.argv) > 2:
        sizes = [(int(sys.argv[1]), int(sys.argv[2]))]
    srv, port = serve()
    url = 'http://127.0.0.1:%d/vn/index.html?instant=1&music=0' % port
    os.makedirs(os.path.join(ROOT, '_shots'), exist_ok=True)
    try:
        for W, Hh in sizes:
            b = Browser(1600, 1000)
            try:
                # окно headless не меньше ~500 px по ширине → размер вьюпорта задаём
                # эмуляцией, иначе «телефон» меряется как десктоп
                b.send('Emulation.setDeviceMetricsOverride', width=W, height=Hh,
                       deviceScaleFactor=1, mobile=(W < 600))
                b.navigate(url, wait=1.4)
                out = os.path.join(ROOT, '_shots', 'cover_%dx%d.png' % (W, Hh))
                b.shot(out)
                d = json.loads(b.js(JS))
                print('%dx%d (окно %dx%d) — перелив X:%s Y:%s'
                      % (W, Hh, d['vw'], d['vh'], d['docOverX'], d['docOverY']))
                for k in ('kicker', 'tt', 'ep', 'start'):
                    v = d[k]
                    if v:
                        print('  %-7s y=%-4d w=%-4d h=%-3d fs=%-3d строк=%d вылезает=%s'
                              % (k, v['y'], v['w'], v['h'], v['fs'], v['lines'], v['overX']))
                print('  текст: %r / %r' % (d['ttText'], d['epText']))
                print('  файл:', os.path.relpath(out, ROOT))
            finally:
                b.close()
    finally:
        srv.shutdown()


if __name__ == '__main__':
    main()
