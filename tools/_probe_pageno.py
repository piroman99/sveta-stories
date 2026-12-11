#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Карта «индекс страницы в узле -> номер в игре» по живой сборке. 0 ₽.

    python3 tools/_probe_pageno.py 3 20 30
Печатает page= и что показывает #pageno, чтобы не спутать соседнюю страницу.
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
    node = int(sys.argv[1])
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    b = Browser(1280, 720)
    try:
        for page in range(lo, hi + 1):
            b.navigate(BASE + Q + '&node=%d&page=%d' % (node, page), wait=2.5)
            time.sleep(0.8)
            pn = b.js('(document.getElementById("pageno")||{}).textContent')
            tx = b.js('document.getElementById("text").textContent.slice(0,44)')
            print('page=%-3d  #%-4s %s' % (page, pn, tx))
    finally:
        b.close()


if __name__ == '__main__':
    main()
