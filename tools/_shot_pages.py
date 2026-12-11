#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Живые кадры нескольких страниц одного узла одной картинкой. 0 ₽.

    python3 tools/_shot_pages.py 3 25 26 27     # node=3, страницы (0-based внутри узла)
Печатает номер страницы рядом с текстом — чтобы вердикт давался по тому тексту,
который просили (в адресе ?page= нулевой внутри узла).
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


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    node = int(sys.argv[1])
    pages = [int(x) for x in sys.argv[2:]]
    os.makedirs(OUT, exist_ok=True)
    b = Browser(1600, 1043)
    files = []
    try:
        for page in pages:
            url = BASE + Q + '&node=%d&page=%d' % (node, page)
            b.navigate(url, wait=3.0)
            time.sleep(1.8)
            pn = b.js('(document.getElementById("pageno")||{}).textContent')
            tx = b.js('document.getElementById("text").textContent.slice(0,70)')
            print('#%s | %s' % (pn, tx))
            p = os.path.join(OUT, '_pg_%d_%d.png' % (node, page))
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
    res = os.path.join(OUT, '_shot_node%d.png' % node)
    out.thumbnail((2800, 2800), Image.LANCZOS)
    out.save(res)
    print('склейка:', res, out.size)


if __name__ == '__main__':
    main()
