#!/usr/bin/env python3
"""Снимок экрана выбора развилки (для приёмки глазами Ивана). 0 ₽.

Собирает script2.txt во временную папку (кадры подменены готовыми),
поднимает локальный сервер и снимает кадр в момент выбора.

    python3 tools/_fork_shot.py [ширина] [высота]
"""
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
ALIAS = 'k05e_bench_face'
PORT = 8138
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1600
H = int(sys.argv[2]) if len(sys.argv) > 2 else 900
OUT = os.path.join(ROOT, '_shots', 'fork_%dx%d.png' % (W, H))


def prepare():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    shutil.copytree(os.path.join(ROOT, 'vn'), os.path.join(TMP, 'vn'))
    _build.VN = os.path.join(TMP, 'vn')
    _build.IMG = os.path.join(TMP, 'vn', 'img')
    _build.AUD = os.path.join(TMP, 'vn', 'audio')
    _build.VOAUD = os.path.join(_build.AUD, 'vo')
    _build.MEDIA = os.path.join(TMP, 'vn', 'media')
    _build.VO_PLAN = _build.VO_MAN = os.path.join(TMP, 'нет.json')
    _build.SCRIPT = os.path.join(ROOT, 'assets', 'script2.txt')
    real = _build.ensure_frame

    def alias(name, frames):
        if not os.path.exists(os.path.join(_build.SRC, '%s_0.png' % name)):
            return ALIAS
        return real(name, frames)

    _build.ensure_frame = alias
    keep = sys.argv[:]
    del sys.argv[1:]                 # у _build.main() первый аргумент — путь к тексту
    try:
        _build.main()
    finally:
        sys.argv[:] = keep


def main():
    prepare()
    srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT),
                            '--bind', '127.0.0.1', '--directory', TMP],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    b = Browser(W, H)
    try:
        b.navigate('http://127.0.0.1:%d/vn/index.html?credits=0&instant=1' % PORT, wait=2.5)
        b.js("document.getElementById('start').click()")
        time.sleep(0.8)
        for _ in range(80):
            b.js("document.getElementById('next').click()")
            time.sleep(0.05)
        time.sleep(1.0)
        pos = b.js("window.__DBG.pos")
        print('страница:', pos, '| панель:', b.js(
            "document.getElementById('fork').classList.contains('show')"))
        b.shot(OUT)
        print('снимок:', OUT)
    finally:
        b.close()
        srv.terminate()


if __name__ == '__main__':
    main()
