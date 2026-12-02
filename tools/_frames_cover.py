#!/usr/bin/env python3
"""Сколько страниц приходится на один кадр — где сцена «затянута».

Читает assets/script.txt новеллы (формат «Зарянки»/«Светы»): узел задаёт кадр
по умолчанию, `@bg имя` меняет кадр страницы и держится до следующего @bg
(на новом узле сбрасывается на кадр узла).

Запуск:  python3 tools/_frames_cover.py [путь_к_script.txt]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse(path):
    nodes = []
    node = None
    bg = None
    pages = []
    for raw in Path(path).read_text(encoding='utf-8').split('\n'):
        s = raw.strip()
        if not s:
            if pages and pages[-1][0] != '':
                pages.append(['', bg])
            continue
        if s.startswith('# node:'):
            if node:
                nodes.append((node, pages))
            parts = [p.strip() for p in s[len('# node:'):].split('|')]
            node = parts[0]
            bg = parts[2] if len(parts) > 2 else None
            pages = []
            continue
        if s.startswith('@bg'):
            bg = s.split()[1]
            continue
        if s.startswith('#') or s.startswith('@music'):
            continue
        if not pages or pages[-1][0] == '':
            pages.append([s, bg])
        else:
            pages[-1][0] += ' ' + s
    if node:
        nodes.append((node, pages))
    return nodes


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'assets' / 'script.txt'
    total = 0
    for name, pages in parse(path):
        pages = [p for p in pages if p[0]]
        total += len(pages)
        runs = []
        for i, (_, bg) in enumerate(pages, 1):
            if runs and runs[-1][0] == bg:
                runs[-1][2] = i
                runs[-1][3] += 1
            else:
                runs.append([bg, i, i, 1])
        print(f'{name}: {len(pages)} стр., кадров {len(runs)}')
        for bg, a, b, n in runs:
            span = f'{a}' if a == b else f'{a}-{b}'
            flag = '  <-- тянется' if n >= 4 else ''
            print(f'   {bg or "(кадр узла)"}: {span} ({n} стр.){flag}')
    print(f'ИТОГО страниц: {total}')


if __name__ == '__main__':
    main()
