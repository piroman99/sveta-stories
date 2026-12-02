# -*- coding: utf-8 -*-
"""Карточка тизера сборника: титул + «Москва, 1996» (без кнопок и полоски).

    python3 tools/_teaser_card.py            # 1280x720 -> _shots/teaser_card_1280x720.png
    python3 tools/_teaser_card.py 1920 1080

Рисуется headless Chromium'ом из настоящей вёрстки (шрифты и цвета те же, что
в vn/style.css), чтобы карточка не разъезжалась: печатаю геометрию блоков и
проверяю, что ничего не вылезает за кадр.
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
ZT = os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools')
sys.path.insert(0, ZT)
from _cdp import Browser                             # noqa: E402

HTML = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>card</title>
<style>
@font-face{font-family:LatoBold; src:url("vn/fonts/lato-bold.woff2") format("woff2");
  font-weight:400; font-style:normal; font-display:block}
*{margin:0; padding:0; box-sizing:border-box}
html,body{width:100%; height:100%; overflow:hidden}
body{
  background:radial-gradient(62% 62% at 50% 42%, #12161f 0%, #05070b 100%);
  color:#eef0f4; font-family:Georgia,"Times New Roman",serif;
  display:flex; align-items:center; justify-content:center; text-align:center;
}
#card{width:100%; padding:0 8%}
.kicker{
  font-family:LatoBold, sans-serif; font-size:13px; letter-spacing:.34em;
  text-transform:uppercase; color:#9aa3b2; margin-bottom:34px;
}
h1{
  font-size:58px; font-weight:400; letter-spacing:.06em; line-height:1.16;
  text-wrap:balance; max-width:16em; margin:0 auto 10px;
}
.ep{font-size:23px; font-style:italic; color:#9aa3b2; letter-spacing:.02em}
.date{
  font-family:LatoBold, sans-serif; font-size:15px; letter-spacing:.30em;
  text-transform:uppercase; color:#c9d1de; margin-top:52px;
}
.rule{width:56px; height:1px; background:#dc2626; margin:0 auto 22px; opacity:.85}
</style></head>
<body><div id="card">
  <p class="kicker">Света · Истории</p>
  <h1>Как Света провела выходной</h1>
  <p class="ep">и что из этого вышло</p>
  <div class="rule" style="margin-top:46px"></div>
  <p class="date">Москва, 1996</p>
</div></body></html>
"""

JS = """(() => {
  const out = {};
  for (const [k, sel] of [['kicker','.kicker'],['tt','h1'],['ep','.ep'],['date','.date']]) {
    const el = document.querySelector(sel), r = el.getBoundingClientRect();
    out[k] = {y: Math.round(r.y), h: Math.round(r.height), w: Math.round(r.width),
              overX: el.scrollWidth > el.clientWidth + 1};
  }
  const last = document.querySelector('.date').getBoundingClientRect();
  out.vw = innerWidth; out.vh = innerHeight;
  out.bottom = Math.round(last.bottom);
  out.fits = last.bottom <= innerHeight && last.right <= innerWidth &&
             document.documentElement.scrollWidth <= innerWidth;
  return JSON.stringify(out);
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
    W = int(sys.argv[1]) if len(sys.argv) > 2 else 1280
    Hh = int(sys.argv[2]) if len(sys.argv) > 2 else 720
    page = os.path.join(ROOT, '_shots', '_teaser_card.html')
    os.makedirs(os.path.dirname(page), exist_ok=True)
    with open(page, 'w', encoding='utf-8') as fh:
        fh.write(HTML)
    srv, port = serve()
    out = os.path.join(ROOT, '_shots', 'teaser_card_%dx%d.png' % (W, Hh))
    try:
        b = Browser(1600, 1000)
        try:
            b.send('Emulation.setDeviceMetricsOverride', width=W, height=Hh,
                   deviceScaleFactor=1, mobile=False)
            b.navigate('http://127.0.0.1:%d/_shots/_teaser_card.html' % port, wait=1.2)
            b.shot(out)
            d = json.loads(b.js(JS))
        finally:
            b.close()
    finally:
        srv.shutdown()
    print('%dx%d' % (W, Hh))
    for k in ('kicker', 'tt', 'ep', 'date'):
        v = d[k]
        print('  %-7s y=%-4d h=%-3d w=%-4d вылезает=%s' % (k, v['y'], v['h'], v['w'], v['overX']))
    print('  низ карточки y=%d из %d, влезает=%s' % (d['bottom'], d['vh'], d['fits']))
    print('  файл:', os.path.relpath(out, ROOT))
    if not d['fits']:
        raise SystemExit('карточка не влезает в кадр')
    return 0


if __name__ == '__main__':
    sys.exit(main())
