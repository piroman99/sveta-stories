#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Кадры «по шагам»: встать на страницу и листать стрелкой, проверяя текст. 0 ₽.

    python3 tools/_shot_steps.py 3 25 3      # узел, стартовая страница, сколько кадров
Надёжнее индексов: печатает номер и текст каждого кадра и склеивает их в полосу,
чтобы было видно, что снято именно то, что просили.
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


def state(b):
    pn = b.js('(document.getElementById("pageno")||{}).textContent')
    ch = b.js('(document.getElementById("chlabel")||{}).textContent')
    tx = b.js('document.getElementById("text").textContent.slice(0,70)')
    return pn, ch, tx


def main():
    node, start, n = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    b = Browser(1600, 1043)
    files = []
    try:
        b.navigate(BASE + Q + '&node=%d&page=%d' % (node, start), wait=2.2)
        time.sleep(0.5)
        for i in range(n):
            pn, ch, tx = state(b)
            print('#%-4s %-14s %s' % (pn, ch, tx))
            p = os.path.join(OUT, '_st_%d_%d.png' % (node, start + i))
            b.shot(p)
            files.append(p)
            if i + 1 < n:
                b.js('document.dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowRight",bubbles:true}))')
                time.sleep(0.9)
    finally:
        b.close()
    ims = [Image.open(p).convert('RGB') for p in files]
    w = min(i.width for i in ims)
    pad = 10
    out = Image.new('RGB', (pad + (w + pad) * len(ims), ims[0].height + 2 * pad),
                    (16, 16, 18))
    for i, im in enumerate(ims):
        out.paste(im.crop((0, 0, w, im.height)), (pad + i * (w + pad), pad))
    res = os.path.join(OUT, '_steps_node%d.png' % node)
    out.thumbnail((2800, 2800), Image.LANCZOS)
    out.save(res)
    print('склейка:', res, out.size)


if __name__ == '__main__':
    main()
