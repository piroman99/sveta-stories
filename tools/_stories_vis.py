#!/usr/bin/env python3
"""Публичен ли репо сборника: анонимный GET страницы репозитория и Pages.

    python3 tools/_stories_vis.py

200 на github.com/piroman99/sveta-stories = репо публичный,
404 = приватный (для анонимного запроса GitHub отдаёт 404, не 403).
"""
import sys
import urllib.error
import urllib.request

UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/141.0.0.0 Safari/537.36')

URLS = [
    ('repo', 'https://github.com/piroman99/sveta-stories'),
    ('pages', 'https://piroman99.github.io/sveta-stories/vn/'),
]


def check(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Cache-Control': 'no-cache'})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read(4000)
            return r.status, len(body)
    except urllib.error.HTTPError as e:
        return e.code, 0
    except Exception as e:                       # noqa: BLE001
        return 'ERR %s' % e, 0


def main():
    for name, url in URLS:
        code, size = check(url)
        print('%-6s HTTP %-8s %s' % (name, code, ('%d Б' % size) if size else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
