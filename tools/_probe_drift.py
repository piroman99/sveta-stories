#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Почему прямой вход на страницу уезжает: следим за номером по времени. 0 ₽.

    python3 tools/_probe_drift.py 3 27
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
        b.navigate(BASE + Q + '&node=%d&page=%d' % (node, page), wait=0.9)
        t0 = time.time()
        for k in range(8):
            pn = b.js('(document.getElementById("pageno")||{}).textContent')
            tx = b.js('document.getElementById("text").textContent.slice(0,40)')
            print('%5.1f с  #%-4s %s' % (time.time() - t0, pn, tx))
            time.sleep(0.6)
    finally:
        b.close()


if __name__ == '__main__':
    main()
