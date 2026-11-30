#!/usr/bin/env python3
"""Снимок страницы сборника в headless Chromium + замер обложки.

    python3 tools/_shot.py title            [out.png] [W] [H]
    python3 tools/_shot.py <узел> <страница> [out.png] [W] [H]

Поднимает http-сервер над novella/sveta_stories (file:// движок не переваривает)
и снимает кадр в _shots/. Для «title» дополнительно печатает геометрию обложки:
ширину/высоту блока названия и число строк — на телефоне и на 16:9 длинное
название не должно уезжать за экран (своих глаз у меня нет, только цифры).
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                       # novella/sveta_stories
ZTOOLS = os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools')
sys.path.insert(0, ZTOOLS)
from _cdp import Browser                            # noqa: E402

MEASURE = """(() => {
  const q = s => document.querySelector(s);
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height), fs: cs.fontSize,
            lines: Math.round(r.height / (parseFloat(cs.lineHeight) || 1))}; };
  return JSON.stringify({
    vw: innerWidth, vh: innerHeight,
    kicker: box(q('#title .kicker')), tt: box(q('#tt')), epbox: box(q('#tep')),
    start: box(q('#start')),
    overX: document.documentElement.scrollWidth > innerWidth,
    overY: document.documentElement.scrollHeight > innerHeight,
    title: q('#tt') ? q('#tt').textContent : null,
    eptext: q('#tep') ? q('#tep').textContent : null,
    text: q('#text') ? q('#text').textContent.slice(0, 90) : null,
    chapter: q('#chapter') ? q('#chapter').textContent : null,
    bg: (document.querySelector('.bg.on') || {}).style
          ? document.querySelector('.bg.on').style.backgroundImage : null
  });
})()"""


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *a):
        if os.environ.get('SVETA_LOG'):
            sys.stderr.write('  HTTP %s\n' % (fmt % a))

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


def node_index(node):
    """Движок берёт НОМЕР узла (?node=0), а не id — переводим id в номер
    по vn/content.js, иначе parseInt("mashina") = NaN и открывается конец."""
    if node.isdigit():
        return node
    p = os.path.join(ROOT, 'vn', 'content.js')
    src = open(p, encoding='utf-8').read()
    data = json.loads(src.split('window.VN = ', 1)[1].rsplit(';', 1)[0])
    ids = [n['id'] for n in data['nodes']]
    if node not in ids:
        sys.exit('узла %r нет в сборке (есть: %s)' % (node, ', '.join(ids)))
    return str(ids.index(node))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    node = sys.argv[1]
    page = sys.argv[2] if node != 'title' and len(sys.argv) > 2 else '0'
    args = sys.argv[(3 if node != 'title' else 2):]
    out = args[0] if len(args) > 0 else os.path.join(
        ROOT, '_shots', ('title' if node == 'title' else '%s_%s' % (node, page)) + '.png')
    W, Hh = 1600, 900
    if len(args) > 2:
        W, Hh = int(args[1]), int(args[2])
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    srv, port = serve()
    if node == 'title':
        url = 'http://127.0.0.1:%d/vn/index.html?instant=1&music=0' % port
    elif node == 'toc':
        url = 'http://127.0.0.1:%d/vn/index.html?toc=1&instant=1&music=0' % port
    else:
        url = ('http://127.0.0.1:%d/vn/index.html?node=%s&page=%s&instant=1&auto=0'
               '&text=1&voice=0&music=0' % (port, node_index(node), page))
    b = Browser(W, Hh)
    try:
        b.navigate(url, wait=1.6)
        if node not in ('title', 'toc'):
            okw = b.wait_js('window.VN && document.querySelector("#text").textContent.length > 0',
                            timeout=20)
            if not okw:
                print('!!! страница не отрисовалась')
        b.shot(out)
        info = b.js(MEASURE)
        errs = b.errors()
        print('кадр:', out)
        try:
            d = json.loads(info)
            print('вьюпорт: %dx%d  перелив X:%s Y:%s' % (d['vw'], d['vh'],
                                                         d['overX'], d['overY']))
            if node not in ('title', 'toc'):
                print('  глава: %r' % d['chapter'])
                print('  текст: %r' % d['text'])
                print('  фон:   %s' % d['bg'])
            else:
                for k in ('kicker', 'tt', 'epbox', 'start'):
                    v = d[k]
                    if v:
                        print('  %-7s x=%-4d y=%-4d w=%-4d h=%-3d fs=%s'
                              % (k, v['x'], v['y'], v['w'], v['h'], v['fs']))
                print('  надпись: %r / %r' % (d['title'], d['eptext']))
        except Exception:
            print('инфо:', info)
        print('js-ошибок:', len(errs))
        for e in errs[:5]:
            print('  ', e)
    finally:
        b.close()
        srv.shutdown()


if __name__ == '__main__':
    main()
