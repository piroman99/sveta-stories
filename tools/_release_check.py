# -*- coding: utf-8 -*-
"""Проверка перед выкладкой: живые ссылки и файлы поста/тизера для ВК."""
import os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)

URLS = [
    'https://piroman99.github.io/sveta-stories/',
    'https://piroman99.github.io/sveta-stories/vn/',
    'https://piroman99.github.io/sveta-stories/vn2/',
    'https://github.com/piroman99/sveta-stories',
]

FILES = [
    'novella/sveta_stories/docs/vk/post_2.txt',
    'novella/sveta_stories/docs/vk/post_2_image_1200x675.png',
    'novella/sveta_stories/out/_for_vk/sveta_teaser_16x9.mp4',
    'novella/sveta_stories/out/_for_vk/sveta_teaser_9x16.mp4',
]


def head(url):
    req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'nanobot'})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, len(r.read(2000))
    except Exception as e:
        return 'ERR', str(e)[:60]


print('== ссылки')
for u in URLS:
    print('  %-52s %s' % (u, head(u)[0]))

print('== файлы выкладки')
root = os.path.dirname(os.path.dirname(PROJ))
for f in FILES:
    p = os.path.join(root, f)
    print('  %-56s %s' % (os.path.basename(f),
                          ('%d Б' % os.path.getsize(p)) if os.path.exists(p) else 'НЕТ'))
