#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Снимки страниц 22–23 «Седьмого ноября» в живой сборке (Pages). 0 ₽.

    python3 tools/_shot_22_23.py
Печатает, что реально в кадре, и склеивает два снимка для приёмки глазами.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
from _cdp import Browser                          # noqa: E402
from PIL import Image                             # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn2/'
Q = '?age=0&credits=0&instant=1&voice=0&music=0&auto=0'
OUT = os.path.join(ROOT, '_shots')
PAGES = [(20, 'p22'), (21, 'p23')]


def main():
    os.makedirs(OUT, exist_ok=True)
    b = Browser(1600, 1043)
    files = []
    try:
        for page, name in PAGES:
            url = BASE + Q + '&node=0&page=%d' % page
            b.navigate(url, wait=3.0)
            time.sleep(2.0)
            tx = b.js('document.getElementById("text").textContent.slice(0,60)')
            pn = b.js('(document.getElementById("pageno")||{}).textContent')
            print(name, '| номер', pn, '|', tx)
            p = os.path.join(OUT, '_shot_%s.png' % name)
            b.shot(p)
            files.append(p)
    finally:
        b.close()
    ims = [Image.open(p).convert('RGB') for p in files]
    w = min(i.width for i in ims)
    pad = 10
    out = Image.new('RGB', (pad + (w + pad) * len(ims), ims[0].height + 2 * pad),
                    (16, 16, 18))
    for i, im in enumerate(ims):
        out.paste(im.crop((0, 0, w, im.height)), (pad + i * (w + pad), pad))
    res = os.path.join(OUT, '_shot_22_23.png')
    out.thumbnail((2600, 2600), Image.LANCZOS)
    out.save(res)
    print('склейка:', res, out.size)


if __name__ == '__main__':
    main()
