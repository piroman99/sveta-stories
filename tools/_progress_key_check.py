#!/usr/bin/env python3
"""Проверка: у каждой истории СВОЙ ключ прогресса (баг 2026-12-04).

Две истории лежат на одном origin (piroman99.github.io), а ключ прогресса был
один — дочитал одну, вторая считает себя пройденной. Здесь это проверяется
по-настоящему: два каталога отдаются ОДНИМ http-сервером (значит один origin
и один localStorage), в headless Chromium читаем несколько страниц «Историй»
и смотрим, какой ключ появился, а потом открываем «Обычный день Светы» и
требуем, чтобы её прогресс был пуст.

    python3 tools/_progress_key_check.py
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                        # novella/sveta_stories
NOVELLA = os.path.dirname(ROOT)                     # novella
ZTOOLS = os.path.join(NOVELLA, 'zaryanka', 'tools')
sys.path.insert(0, ZTOOLS)
from _cdp import Browser                            # noqa: E402

MOUNTS = {'/sveta/': os.path.join(NOVELLA, 'sveta', 'vn'),
          '/stories/': os.path.join(ROOT, 'vn'),
          '/stories2/': os.path.join(ROOT, 'vn2')}

ok_n, bad_n = 0, 0


def ok(msg):
    global ok_n
    ok_n += 1
    print('  ok   %s' % msg)


def bad(msg):
    global bad_n
    bad_n += 1
    print('  FAIL %s' % msg)


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def translate_path(self, path):
        p = urllib.parse.urlsplit(path).path
        for prefix in sorted(MOUNTS, key=len, reverse=True):
            if p.startswith(prefix):
                rest = p[len(prefix):]
                base = MOUNTS[prefix]
                full = os.path.normpath(os.path.join(base, rest))
                if not full.startswith(base):
                    return os.path.join(base, 'index.html')
                return full
        return os.path.join(ROOT, 'vn', 'index.html')


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def keys(b):
    return sorted(b.js('Object.keys(localStorage)') or [])


def read(b, url, label):
    """Открывает историю, возвращает максимум прогресса ДО старта (-1 = пусто)."""
    b.navigate(url, wait=0.4)
    if not b.wait_js('window.__DBG && window.__DBG.pos >= 0 && !window.__DBG.started', timeout=25):
        bad('%s: движок не поднялся' % label)
        return None
    pre = b.js('window.__TOC.max')     # заставка: прогресс ещё не тронут
    b.js('document.getElementById("start").click()')
    b.wait_js('window.__DBG.started', timeout=15)
    return pre


def check_sveta_empty(b, url):
    """Шаг 2: у «Светы» прогресс должен быть пуст на заставке."""
    b.navigate(url, wait=0.4)
    if not b.wait_js('window.__DBG && window.__DBG.pos >= 0 && !window.__DBG.started', timeout=25):
        bad('sveta: движок не поднялся')
        return False
    mx = b.js('window.__TOC.max')
    if mx == -1:
        ok('sveta: на заставке прогресс пуст (-1), чужая история не засчитана')
    else:
        bad('sveta: подхватила чужой прогресс, max = %r' % mx)
    b.js('document.getElementById("start").click()')
    b.wait_js('window.__DBG.started', timeout=15)
    return True


def advance(b, n, label):
    """Кликает «далее» n раз, возвращает достигнутую позицию."""
    for _ in range(n):
        b.js('document.getElementById("next").click()')
        time.sleep(0.35)
    pos = b.js('window.__DBG.pos')
    return pos


def main():
    port = serve()
    base = 'http://127.0.0.1:%d' % port
    q = '?instant=1&auto=0&voice=0&music=0&text=1'
    b = Browser(1280, 720)
    try:
        # 1) «Как Света провела выходной» — читаем 4 страницы
        if read(b, base + '/stories/' + q, 'stories') is not None:
            pos = advance(b, 4, 'stories')
            ks = keys(b)
            if pos >= 3:
                ok('stories: дошли до позиции %d' % pos)
            else:
                bad('stories: позиция %r, клики «далее» не листают' % pos)
            if 'sveta.progress.v2.stories' in ks:
                ok('stories: пишет в свой ключ sveta.progress.v2.stories')
            else:
                bad('stories: ключа sveta.progress.v2.stories нет, есть %r' % ks)
            if any(k.endswith('.v2.sveta') for k in ks):
                bad('stories: появился чужой ключ «Светы»')
            else:
                ok('stories: чужой ключ «Светы» не появился')
            st_max = b.js('window.__TOC.max')
            print('       stories max = %r' % st_max)

        # 1b) история 2 (/stories2/ -> vn2) — свой ключ, прогресс истории 1 не тронут
        if read(b, base + '/stories2/' + q, 'stories2') is not None:
            pos = advance(b, 5, 'stories2')
            ks = keys(b)
            if pos >= 4:
                ok('stories2: дошли до позиции %d' % pos)
            else:
                bad('stories2: позиция %r, клики «далее» не листают' % pos)
            if 'sveta.progress.v2.stories_vn2' in ks:
                ok('stories2: пишет в свой ключ sveta.progress.v2.stories_vn2')
            else:
                bad('stories2: ключа sveta.progress.v2.stories_vn2 нет, есть %r' % ks)
            st2 = b.js('JSON.parse(localStorage.getItem("sveta.progress.v2.stories")||"null")')
            if st2 and st2.get('max') == st_max:
                ok('stories2: прогресс истории 1 не тронут (max %r)' % st_max)
            else:
                bad('stories2: прогресс истории 1 изменился: %r -> %r' % (st_max, st2))

        # 2) «Обычный день Светы» на том же origin — прогресс обязан быть пустым
        if check_sveta_empty(b, base + '/sveta/' + q):
            pos2 = advance(b, 3, 'sveta')
            ks = keys(b)
            st = b.js('JSON.parse(localStorage.getItem("sveta.progress.v2.stories")||"null")')
            sv = b.js('JSON.parse(localStorage.getItem("sveta.progress.v2.sveta")||"null")')
            if pos2 >= 2 and sv and sv.get('max') == pos2:
                ok('sveta: пишет в свой ключ sveta.progress.v2.sveta (max %r)' % sv['max'])
            else:
                bad('sveta: ключ sveta.progress.v2.sveta = %r при позиции %r' % (sv, pos2))
            if st and st.get('max') == st_max:
                ok('sveta: прогресс «Историй» не тронут (max %r)' % st_max)
            else:
                bad('sveta: прогресс «Историй» изменился: %r -> %r' % (st_max, st))
            print('       ключи: %r' % ks)

        # 3) ?story= перекрывает идентификатор
        b.navigate(base + '/stories/' + q + '&story=demo', wait=0.5)
        if b.wait_js('window.__DBG && window.__DBG.pos >= 0', timeout=25):
            b.js('document.getElementById("start").click()')
            b.wait_js('window.__DBG.started', timeout=15)
            advance(b, 2, 'demo')
            ks = keys(b)
            if 'sveta.progress.v2.demo' in ks:
                ok('?story=demo: отдельный ключ sveta.progress.v2.demo')
            else:
                bad('?story=demo: ключа нет, есть %r' % ks)

        # 4) в контенте каждой сборки проставлен свой story
        b.navigate(base + '/sveta/' + q, wait=0.4)
        b.wait_js('window.VN && window.VN.story', timeout=20)
        st1 = b.js('String(window.VN.story||"")')
        b.navigate(base + '/stories/' + q, wait=0.4)
        b.wait_js('window.VN && window.VN.story', timeout=20)
        st2 = b.js('String(window.VN.story||"")')
        b.navigate(base + '/stories2/' + q, wait=0.4)
        b.wait_js('window.VN && window.VN.story', timeout=20)
        st3 = b.js('String(window.VN.story||"")')
        if st1 == 'sveta' and st2 == 'stories' and st3 == 'stories_vn2':
            ok('content.js: story = %r / %r / %r' % (st1, st2, st3))
        else:
            bad('content.js: story = %r / %r / %r, ждали sveta / stories / stories_vn2'
                % (st1, st2, st3))

        errs = [e for e in b.logs if e.get('method') == 'Runtime.exceptionThrown']
        if errs:
            bad('исключений JS: %d (первое: %s)' % (len(errs), errs[0])[:300])
        else:
            ok('исключений JS нет')
    finally:
        try:
            b.p.terminate()
        except Exception:
            pass
        if getattr(b, 'profile', None):
            import shutil
            shutil.rmtree(b.profile, ignore_errors=True)
    print('\n%d ok, %d FAIL' % (ok_n, bad_n))
    return 0 if bad_n == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
