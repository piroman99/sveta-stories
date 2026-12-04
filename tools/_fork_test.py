#!/usr/bin/env python3
"""Проверка развилки (история 2) БЕЗ съёмки новых кадров. 0 ₽.

Собирает assets/script2.txt во временную папку, подменяя ещё не снятые кадры
готовыми webp из «Истории 1» (только для теста движка), поднимает локальный
http-сервер и гоняет headless Chromium:

  1) на последней странице «Двора» появляются кнопки «Остаться» / «Уйти»;
  2) «Остаться» ведёт на первый узел финала, «Уйти» — на второй;
  3) после последней страницы финала серия кончается (второй финал не подхватывается);
  4) «Остаться»/«Уйти» НЕ видны в оглавлении;
  5) js-ошибок 0.

    python3 tools/_fork_test.py
"""
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))

import _build                                     # noqa: E402
from _cdp import Browser                          # noqa: E402

TMP = os.path.join(WS, '_forktest')
ALIAS = 'k05e_bench_face'          # готовый кадр, который точно лежит в vn/img
PORT = 8137

ok = []
fail = []


def check(name, cond, extra=''):
    (ok if cond else fail).append(name)
    print('  %-46s %s%s' % (name, 'ok' if cond else 'FAIL', ('  ' + extra) if extra else ''))


def prepare():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    shutil.copytree(os.path.join(ROOT, 'vn'), os.path.join(TMP, 'vn'))
    # во временной сборке контент перезапишем, старый не нужен
    _build.VN = os.path.join(TMP, 'vn')
    _build.IMG = os.path.join(TMP, 'vn', 'img')
    _build.AUD = os.path.join(TMP, 'vn', 'audio')
    _build.VOAUD = os.path.join(_build.AUD, 'vo')
    _build.MEDIA = os.path.join(TMP, 'vn', 'media')
    _build.VO_PLAN = os.path.join(TMP, 'нет.json')
    _build.VO_MAN = os.path.join(TMP, 'нет.json')
    _build.SCRIPT = os.path.join(ROOT, 'assets', 'script2.txt')

    real = _build.ensure_frame

    def alias(name, frames):
        if not os.path.exists(os.path.join(_build.SRC, '%s_0.png' % name)):
            return ALIAS                     # кадра ещё нет — берём готовый (только тест)
        return real(name, frames)

    _build.ensure_frame = alias
    _build.main()


def main():
    prepare()
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT),
                            '--bind', '127.0.0.1', '--directory', TMP],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    data = json.loads(open(os.path.join(TMP, 'vn', 'content.js'), encoding='utf-8')
                      .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
    nodes = data['nodes']
    ids = [n['id'] for n in nodes]
    pages = [len(n['pages']) for n in nodes]
    print('узлы:', list(zip(ids, pages)))
    last_dvor = sum(pages[:ids.index('dvor') + 1]) - 1        # индекс последней стр. «Двора»
    first_uiti = sum(pages[:ids.index('uiti')])
    first_ost = sum(pages[:ids.index('ostatsya')])
    end_ost = first_ost + pages[ids.index('ostatsya')] - 1
    print('двор кончается на %d, «Остаться» с %d, «Уйти» с %d' % (last_dvor, first_ost, first_uiti))

    url = 'http://127.0.0.1:%d/vn/index.html?credits=0' % PORT
    b = Browser(1600, 900)
    try:
        b.navigate(url, wait=2.5)
        # 1) оглавление: финалов в нём нет
        b.js("document.getElementById('toc-open').click()")
        time.sleep(0.6)
        toc = b.js("document.getElementById('toclist').innerText") or ''
        check('в оглавлении нет «Остаться»', 'Остаться' not in toc)
        check('в оглавлении нет «Уйти»', 'Уйти' not in toc)
        check('в оглавлении есть «Двор»', 'Двор' in toc)
        b.js("document.getElementById('toc-x').click()")
        time.sleep(0.3)

        # 2) листаем до последней страницы «Двора»
        b.js("document.getElementById('start').click()")
        time.sleep(1.0)
        for _ in range(2 * (last_dvor + 1) + 4):
            b.js("document.getElementById('next').click()")
            time.sleep(0.03)
        time.sleep(0.8)
        pos = b.js("window.__DBG.pos")
        shown = b.js("document.getElementById('fork').classList.contains('show')")
        labels = b.js("Array.from(document.querySelectorAll('#forklist .fork-b'))"
                      ".map(function(b){return b.textContent;}).join('|')")
        check('дошли до последней страницы «Двора»', pos == last_dvor, 'pos=%s' % pos)
        check('кнопки выбора показаны', shown is True)
        check('подписи кнопок', labels == 'Остаться|Уйти', 'labels=%r' % labels)

        # 3) «Уйти» -> второй финал
        b.js("document.querySelectorAll('#forklist .fork-b')[1].click()")
        time.sleep(1.2)
        pos = b.js("window.__DBG.pos")
        check('«Уйти» ведёт в свой финал', pos == first_uiti, 'pos=%s' % pos)

        # 4) в конце финала — конец серии, а не соседний финал
        for _ in range(2 * pages[ids.index('uiti')] + 6):
            b.js("document.getElementById('next').click()")
            time.sleep(0.03)
        time.sleep(0.8)
        endsh = b.js("document.getElementById('end').classList.contains('show')")
        pos = b.js("window.__DBG.pos")
        check('после «Уйти» серия кончается', endsh is True, 'pos=%s' % pos)

        # 5) второй проход: «Остаться»
        b.navigate(url, wait=2.5)
        b.js("document.getElementById('start').click()")
        time.sleep(1.0)
        for _ in range(2 * (last_dvor + 1) + 4):
            b.js("document.getElementById('next').click()")
            time.sleep(0.03)
        time.sleep(0.8)
        b.js("document.querySelectorAll('#forklist .fork-b')[0].click()")
        time.sleep(1.2)
        pos = b.js("window.__DBG.pos")
        check('«Остаться» ведёт в свой финал', pos == first_ost, 'pos=%s' % pos)
        for _ in range(2 * pages[ids.index('ostatsya')] + 6):
            b.js("document.getElementById('next').click()")
            time.sleep(0.03)
        time.sleep(0.8)
        endsh = b.js("document.getElementById('end').classList.contains('show')")
        pos = b.js("window.__DBG.pos")
        check('после «Остаться» серия кончается', endsh is True, 'pos=%s' % pos)
        check('и не уехали во второй финал', pos == end_ost, 'pos=%s' % pos)

        errs = b.errors()
        check('js-ошибок нет', not errs, str(errs)[:300])
        b.shot(os.path.join(ROOT, '_shots', 'fork.png'))
    finally:
        b.close()
        srv.terminate()
    print('\nok %d / FAIL %d' % (len(ok), len(fail)))
    if fail:
        print('провалено:', ', '.join(fail))
    return 0 if not fail else 1


if __name__ == '__main__':
    sys.exit(main())
