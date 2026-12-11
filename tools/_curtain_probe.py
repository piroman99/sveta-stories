#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Точный замер входа из меню: сэмплы из САМОЙ страницы (без задержки снимков). 0 ₽.

python3 tools/_curtain_probe.py [папка]
Кликает «Начать», затем каждые 40 мс пишет: время от клика, прозрачность
затемнения (#trans opacity), длину показанного текста, время голоса.
Печатает сводку: когда стало темно, когда пошёл свет, когда первая буква,
когда заговорил голос — и что в этот момент было на экране.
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
Q = '?age=0&credits=0&voice=1&music=0'

REC = r"""
window.__rec = [];
window.__t0 = 0;
window.__go = function () {
  window.__t0 = performance.now();
  var tick = function () {
    var t = document.getElementById('trans');
    var v = document.getElementById('voice');
    var tx = (document.getElementById('text').textContent || '');
    window.__rec.push({
      t: Math.round(performance.now() - window.__t0),
      op: t ? +(+getComputedStyle(t).opacity).toFixed(2) : -1,
      cls: t ? t.className : '',
      len: tx.length,
      head: tx.slice(0, 14),
      vt: v ? +(v.currentTime || 0).toFixed(2) : -1,
      vp: v ? !v.paused : false
    });
    if (window.__rec.length < 200) setTimeout(tick, 40);
  };
  tick();
};
"""


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0),
                                          functools.partial(H, directory=ROOT))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    b = Browser(1280, 720)
    try:
        b.navigate('http://127.0.0.1:%d/%s/index.html%s' % (port, FOLDER, Q), wait=2.5)
        time.sleep(1.2)
        b.js(REC)
        b.js('window.__go(); document.getElementById("start").click()')
        time.sleep(8.5)
        rec = b.js('JSON.stringify(window.__rec)')
        import json
        rows = json.loads(rec)
        print('сэмплов: %d' % len(rows))
        dark = next((r['t'] for r in rows if r['op'] >= 0.85), None)
        light0 = next((r['t'] for r in rows if 'up' in r['cls']), None)
        first = next((r for r in rows if r['len'] > 0), None)
        spoke = next((r for r in rows if r['vp'] and r['vt'] > 0.05), None)
        print('темно (op>=.85):      %s мс' % dark)
        print('свет пошёл:            %s мс' % light0)
        print('первая буква:          %s мс  («%s»)' % (first['t'], first['head']) if first else 'первой буквы нет')
        print('голос заговорил:       %s мс, на экране %d букв («%s»)'
              % (spoke['t'], spoke['len'], spoke['head']) if spoke else 'голос не заговорил')
        # где темно, где светло
        for r in rows[::3]:
            print('  %5d мс  op=%4.2f %-9s len=%3d vt=%5.2f %s'
                  % (r['t'], r['op'], r['cls'] or '-', r['len'], r['vt'], r['head']))
    finally:
        b.close()
        srv.shutdown()


if __name__ == '__main__':
    main()
