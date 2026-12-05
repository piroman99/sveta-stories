#!/usr/bin/env python3
"""Перенос движка из «Обычного дня Светы» в сборник. Одноразовый помощник.

    python3 tools/_copy_engine.py

Копирует app.js / style.css / index.html / sw.js / шрифты и музыку. Кадры, озвучка
и тизер НЕ переносятся: у сборника они свои.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                          # novella/sveta_stories
SVETA = os.path.join(os.path.dirname(ROOT), 'sveta')  # novella/sveta

FILES = [('vn/app.js', 'vn/app.js'),
         ('vn/style.css', 'vn/style.css'),
         ('vn/index.html', 'vn/index.html'),
         ('vn/age.js', 'vn/age.js'),
         ('vn/age.css', 'vn/age.css'),
         ('vn/sw.js', 'vn/sw.js'),
         ('vn/img/logo.png', 'vn/img/logo.png'),
         ('vn/img/f06_club_merc.webp', 'vn/img/f06_club_merc.webp'),
         ('assets/music/sveta_main.mp3', 'assets/music/sveta_main.mp3')]
DIRS = [('vn/fonts', 'vn/fonts')]

for src, dst in FILES:
    s = os.path.join(SVETA, src)
    d = os.path.join(ROOT, dst)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copy2(s, d)
    print('%-34s %8d Б' % (dst, os.path.getsize(d)))

for src, dst in DIRS:
    s = os.path.join(SVETA, src)
    d = os.path.join(ROOT, dst)
    os.makedirs(d, exist_ok=True)
    for name in sorted(os.listdir(s)):
        shutil.copy2(os.path.join(s, name), os.path.join(d, name))
        print('%-34s %8d Б' % (os.path.join(dst, name),
                               os.path.getsize(os.path.join(d, name))))
