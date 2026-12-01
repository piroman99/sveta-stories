# -*- coding: utf-8 -*-
"""Положить в docs/ настоящие снимки живого сайта (для README).

    python3 tools/_make_docs.py
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, 'docs')

PAIRS = [('live_title.png', 'live-cover.png'),
         ('cover_phone.png', 'live-cover-phone.png'),
         ('page_skameyka.png', 'live-page.png')]


def main():
    os.makedirs(DOCS, exist_ok=True)
    for src, dst in PAIRS:
        s = os.path.join(ROOT, '_shots', src)
        if not os.path.exists(s):
            print('нет снимка:', src)
            continue
        d = os.path.join(DOCS, dst)
        shutil.copyfile(s, d)
        print('%-24s -> docs/%-22s %d Б' % (src, dst, os.path.getsize(d)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
