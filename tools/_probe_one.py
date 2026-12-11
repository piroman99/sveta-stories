#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Одна страница живой сборки с подробностями: номер, текст, позиция движка.

    python3 tools/_probe_one.py 3 27
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
from _cdp import Browser                          # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn2/'
Q = '?age=0&credits=0&instant=1&voice=0&music=0&auto=0'


def main():
    node, page = int(sys.argv[1]), int(sys.argv[2])
    b = Browser(1280, 720)
    try:
        url = BASE + Q + '&node=%d&page=%d' % (node, page)
        b.navigate(url, wait=3.5)
        time.sleep(2.0)
        print('url      ', url)
        print('pageno   ', b.js('(document.getElementById("pageno")||{}).textContent'))
        print('chlabel  ', b.js('(document.getElementById("chlabel")||{}).textContent'))
        print('text     ', b.js('document.getElementById("text").textContent.slice(0,80)'))
        print('dbg      ', b.js('JSON.stringify(window.__dbg||{})'))
        print('hash     ', b.js('location.hash'))
    finally:
        b.close()


if __name__ == '__main__':
    main()
