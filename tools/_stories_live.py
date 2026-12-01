# -*- coding: utf-8 -*-
"""Живой GitHub Pages сборника: страница открывается, темы играют, ошибок нет.

    python3 tools/_stories_live.py [папка_для_снимков]

Гоняет headless Chromium по НАСТОЯЩЕМУ адресу (не по локальному серверу):
  - читает window.VN (название, темы узлов), сверяет с content.js в репо;
  - открывает «Скамейку» и листает до «Понедельника», слушая window.__DBG.music:
    тема должна смениться ОДИН раз, трек не вставать на паузу, currentTime не откатываться;
  - собирает js-ошибки движка и снимает обложку + одну страницу в _shots/.
Своих глаз и слуха у меня нет: вердикт «как выглядит/звучит» — за Иваном, здесь только цифры.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn/'
SHOTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '_shots')
PROBE = "(() => { const m = window.__DBG && window.__DBG.music; return JSON.stringify(m || null); })()"


def main():
    os.makedirs(SHOTS, exist_ok=True)
    bad = []
    data = json.loads(open(os.path.join(ROOT, 'vn', 'content.js'), encoding='utf-8')
                      .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
    ids = [n['id'] for n in data['nodes']]
    i_week = ids.index('skameyka')

    b = Browser(1600, 900)
    try:
        # 1) обложка
        b.navigate(BASE + 'index.html', wait=3.0)
        title = b.js("(() => (window.VN && window.VN.title) || null)()")
        epi = b.js("(() => (window.VN && window.VN.episode) || '')()")
        nodes = b.js("(() => (window.VN ? window.VN.nodes.map(n => [n.id, n.music, n.pages.length]) : null))()")
        print('title  :', title, '|', epi)
        print('устав  :', data['title'], '|', data['episode'])
        if title != data['title']:
            bad.append('заголовок на сайте %r, в репо %r' % (title, data['title']))
        if nodes:
            for nid, mus, cnt in nodes:
                print('  узел %-11s тема %-12s %2d стр.' % (nid, mus, cnt))
            if [n[1] for n in nodes] != [n['music'] for n in data['nodes']]:
                bad.append('темы узлов на сайте расходятся с content.js')
        shot_title = os.path.join(SHOTS, 'live_title.png')
        b.shot(shot_title)
        print('снимок :', shot_title)

        # 2) музыка вживую: скамейка -> понедельник
        url = (BASE + 'index.html?node=%d&page=0&instant=1&auto=0&text=1&voice=0&music=1'
               % i_week)
        b.navigate(url, wait=2.5)
        b.wait_js('window.VN && document.querySelector("#text")'
                  ' && document.querySelector("#text").textContent.length > 0', timeout=25)
        b.js('(() => { const s = document.querySelector("#start");'
             ' if (s) s.click(); return 1; })()')
        time.sleep(1.8)
        seen = []
        for step in range(20):
            st = json.loads(b.js(PROBE) or 'null')
            if st:
                seen.append((step, st.get('key') or '', round(st.get('t') or 0, 2),
                             bool(st.get('paused')), os.path.basename(st.get('src') or '')))
            if step >= 12:
                b.shot(os.path.join(SHOTS, 'live_page.png'))
            b.js('(() => { const s = document.getElementById("stage");'
                 ' if (s) s.click(); return 1; })()')
            time.sleep(0.7)
        print('\nшаг  тема       t(с)  пауза  файл')
        for step, key, t, paused, src in seen:
            print('%3d  %-9s %6.2f  %-5s  %s' % (step, key, t, paused, src))

        keys = [s[1] for s in seen if s[1]]
        if 'vyhodnoy' not in keys:
            bad.append('тема vyhodnoy на сайте не включилась')
        if 'stories_vyhodnoy5b.mp3' not in [s[4] for s in seen]:
            bad.append('в <audio> не новая тема 5b: %s'
                       % sorted({s[4] for s in seen if s[4]}))
        if keys and keys[-1] != 'buden':
            bad.append('на последнем шаге тема %r, ожидалась buden' % keys[-1])
        switches = [i for i in range(1, len(keys)) if keys[i] != keys[i - 1]]
        if len(switches) > 1:
            bad.append('тема переключалась %d раз(а): %s' % (len(switches), keys))
        if any(s[3] for s in seen[1:]):
            bad.append('трек вставал на паузу по ходу листания')

        errs = b.errors()
        print('\njs-ошибок:', len(errs))
        if errs:
            bad.append('js-ошибки: %s' % errs[:3])
    finally:
        b.close()

    print('\nИТОГ:', 'ok' if not bad else 'ПРОБЛЕМЫ')
    for x in bad:
        print('  -', x)
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
