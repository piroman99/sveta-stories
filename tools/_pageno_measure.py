#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Замер #chapter/#chlabel/#pageno: не наезжают ли друг на друга. 0 ₽."""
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

JS = r"""
JSON.stringify(['chapter','chlabel','pageno'].map(function(id){
  var e=document.getElementById(id); if(!e) return [id,'нет'];
  var r=e.getBoundingClientRect(), c=getComputedStyle(e);
  return [id, Math.round(r.left), Math.round(r.top), Math.round(r.width),
          Math.round(r.height), c.display, c.position];
}))
"""


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]
try:
    for w, h, node in ((1600, 900, 0), (390, 844, 0), (1600, 900, 3), (390, 844, 3)):
        b = Browser(w, h)
        try:
            b.navigate('http://127.0.0.1:%d/vn2/index.html?age=0&credits=0&instant=1'
                       '&voice=0&music=0&node=%d&page=0' % (port, node), wait=2.0)
            time.sleep(1.5)
            print('%dx%d узел %d: %s' % (w, h, node, b.js(JS)))
        finally:
            b.close()
finally:
    srv.shutdown()
