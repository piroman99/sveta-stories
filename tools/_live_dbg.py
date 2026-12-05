#!/usr/bin/env python3
"""Разбор живого vn2: какие узлы/страницы видит движок и что в адресе."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
from _cdp import Browser                          # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn2/'

b = Browser(1600, 900)
try:
    b.navigate(BASE + '?credits=0&instant=1&voice=0&music=0&node=4&page=6', wait=4.0)
    time.sleep(1.5)
    print('url      :', b.js('location.href'))
    print('узлов    :', b.js('(window.D||{}).nodes ? D.nodes.length : "нет D"'))
    print('имена    :', b.js('(D.nodes||[]).map(function(n){return n.id+":"+n.pages.length}).join(", ")'))
    print('позиция  :', b.js('document.getElementById("pageno") ? document.getElementById("pageno").textContent : "?"'))
    print('кадр-имя :', b.js('document.getElementById("name").textContent'))
    print('fx       :', b.js('document.getElementById("fx").className'))
    print('fork     :', b.js('document.getElementById("fork").className'))
    print('текст    :', b.js('document.getElementById("txt").textContent.slice(0,80)'))
    print('js-ошибки:', [e.get('params', {}).get('exceptionDetails', {}).get('text')
                        for e in b.logs if e.get('method') == 'Runtime.exceptionThrown'])
finally:
    b.close()
