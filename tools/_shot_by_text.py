#!/usr/bin/env python3
"""Снимок страниц по подстроке текста: локальная сборка vn2. 0 ₽.

    python3 tools/_shot_by_text.py "Света осталась молодой" "Я ей завидую"
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
from _cdp import Browser                          # noqa: E402

PORT = 8147
OUT = os.path.join(ROOT, '_shots')


def main(needles):
    os.makedirs(OUT, exist_ok=True)
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT),
                            '--bind', '127.0.0.1', '--directory', ROOT],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    b = Browser(1600, 900)
    try:
        base = ('http://127.0.0.1:%d/vn2/index.html?age=0&credits=0&instant=1'
                '&voice=0&music=0&auto=0' % PORT)
        b.navigate(base, wait=2.5)
        info = b.js("""(function(){
          var out = [];
          (window.VN ? VN.nodes : []).forEach(function(nd, i){
            (nd.pages||[]).forEach(function(p, j){ out.push([i, j, nd.id, (p.tx||'')]); });
          });
          return out; })()""")
        for k, needle in enumerate(needles):
            hit = [r for r in (info or []) if needle in (r[3] or '')]
            if not hit:
                print('не найдено: %r' % needle)
                continue
            ni, pi, nid, tx = hit[0]
            b.navigate('%s&node=%d&page=%d' % (base, ni, pi), wait=2.2)
            time.sleep(1.2)
            p = os.path.join(OUT, 'text_%d.png' % (k + 1))
            b.shot(p)
            print('%-32s узел %s, стр. %d  -> %s' % (needle, nid, pi + 1,
                                                     os.path.relpath(p, ROOT)))
        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        print('js-исключений:', len(errs))
    finally:
        b.close()
        srv.terminate()


if __name__ == '__main__':
    main(sys.argv[1:] or ['Света осталась молодой'])
