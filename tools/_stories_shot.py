# -*- coding: utf-8 -*-
"""Снимок конкретной страницы ЖИВОГО сайта сборника (для README и проверок).

    python3 tools/_stories_shot.py <узел> <страница> [out.png] [W] [H]

Узел можно задать номером (0..4) или id (`skameyka`). Ждёт, пока кадр реально
загрузится (`#bg-a` с непустым background-image и complete), и пока текст
допечатается — иначе снимок ловит чёрный кадр посреди перехода.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn/index.html'

node = sys.argv[1] if len(sys.argv) > 1 else '0'
page = sys.argv[2] if len(sys.argv) > 2 else '0'
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, '_shots', 'page.png')
W = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
H = int(sys.argv[5]) if len(sys.argv) > 5 else 900

data = json.loads(open(os.path.join(ROOT, 'vn', 'content.js'), encoding='utf-8')
                  .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
ids = [n['id'] for n in data['nodes']]
if node.isdigit():
    i = int(node)
else:
    i = ids.index(node)

READY = """(() => {
  const a = document.querySelector('#bg-a');
  const b = document.querySelector('#bg-b');
  const url = el => el ? (getComputedStyle(el).backgroundImage || '') : '';
  const has = u => u && u !== 'none' && u.indexOf('http') === 0;
  const t = document.querySelector('#text');
  return JSON.stringify({a: has(url(a)), b: has(url(b)),
    text: t ? t.textContent.trim().length : 0,
    shown: !!document.querySelector('#title') && !document.querySelector('#title').classList.contains('show')});
})()"""


def main():
    b = Browser(W, H)
    try:
        url = ('%s?node=%d&page=%s&instant=1&auto=0&text=1&voice=0&music=0'
               % (BASE, i, page))
        b.navigate(url, wait=2.0)
        b.wait_js('window.VN && document.querySelector("#text")', timeout=25)
        b.js('(() => { const s = document.querySelector("#start");'
             ' if (s) s.click(); return 1; })()')
        t0 = time.time()
        while time.time() - t0 < 25:
            st = json.loads(b.js(READY) or '{}')
            if (st.get('a') or st.get('b')) and st.get('text', 0) > 40:
                break
            time.sleep(0.4)
        time.sleep(1.2)                      # переход opacity .5s + печать
        os.makedirs(os.path.dirname(out), exist_ok=True)
        b.shot(out)
        print('узел %s (%s) стр. %s -> %s' % (i, ids[i], page, out))
        print('состояние:', b.js(READY))
        errs = b.errors()
        print('js-ошибок:', len(errs))
        return 0 if not errs else 1
    finally:
        b.close()


if __name__ == '__main__':
    sys.exit(main())
