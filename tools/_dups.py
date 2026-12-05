#!/usr/bin/env python3
"""Поиск дословных повторов между страницами сценария (история 1 и 2).

Прошлый раз дефект «озвучка съехала» родился из двух одинаковых абзацев
в разных узлах — глазами в собранном тексте их не видно. Скрипт режет
сценарий на страницы так же, как сборщик, и сравнивает:
  * первые/последние предложения СОСЕДНИХ страниц,
  * все пары страниц внутри одного узла и между узлами (порог 0.80).

    python3 tools/_dups.py assets/script2.txt
"""
import os
import re
import sys
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
THRESHOLD = 0.80


def pages(path):
    """(узел, номер, текст) — режем как _build.py: пустая строка = новая страница."""
    out, node, buf, n = [], '(начало)', [], 0
    with open(path, encoding='utf-8') as f:
        for raw in f:
            line = raw.rstrip('\n')
            s = line.strip()
            if s.startswith('# node:'):
                node = s.split(':', 1)[1].strip()
                buf, n = [], 0
                continue
            if s.startswith('#') or s.startswith('@bg') or s.startswith('@fx') \
                    or s.startswith('@music') or s.startswith('# fork:'):
                continue
            if not s:
                if buf:
                    n += 1
                    out.append((node, n, ' '.join(buf)))
                    buf = []
                continue
            buf.append(s)
    if buf:
        n += 1
        out.append((node, n, ' '.join(buf)))
    return out


def sents(text):
    parts = [p.strip() for p in re.split(r'(?<=[.!?…])\s+', text) if p.strip()]
    return parts


def ratio(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def main(path):
    ps = pages(path)
    bad = 0
    print('страниц: %d, узлов: %d' % (len(ps), len({p[0] for p in ps})))
    # 1) соседние страницы: последнее предложение против первого следующего
    for i in range(len(ps) - 1):
        a, b = sents(ps[i][2]), sents(ps[i + 1][2])
        if not a or not b:
            continue
        r = ratio(a[-1], b[0])
        if r >= THRESHOLD:
            bad += 1
            print('СОСЕДИ %.2f  %s/%d -> %s/%d\n    %s\n    %s'
                  % (r, ps[i][0], ps[i][1], ps[i + 1][0], ps[i + 1][1], a[-1][:110], b[0][:110]))
    # 2) все пары: любое предложение против любого другого
    seen = []
    for node, n, text in ps:
        for s in sents(text):
            key = s.lower()
            if len(key) < 25:
                continue
            for (n2, p2, s2) in seen:
                r = ratio(key, s2.lower())
                if r >= THRESHOLD:
                    bad += 1
                    print('ПАРА %.2f  %s/%d  <->  %s/%d\n    %s\n    %s'
                          % (r, node, n, n2, p2, s[:110], s2[:110]))
            seen.append((node, n, s))
    print('ИТОГ: %s' % ('ok, повторов нет' if not bad else 'найдено %d' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'assets', 'script2.txt')))
