# -*- coding: utf-8 -*-
"""Убрать из собранной игры осиротевшие файлы (музыка, которой больше нет в content.js).

    python3 tools/_prune_vn.py [--write]

Без `--write` только печатает, что лишнее. Из `assets/` ничего не удаляется —
там черновики и исходники живут намеренно.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VN = os.path.join(ROOT, 'vn')
WRITE = '--write' in sys.argv


def main():
    data = json.loads(open(os.path.join(VN, 'content.js'), encoding='utf-8')
                      .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
    used = set()
    for rel in (data.get('music') or {}).values():
        used.add(rel.replace('\\', '/'))
    for nd in data['nodes']:
        for rel in (nd.get('bg'),) + tuple(p.get('bg') for p in nd.get('pages', [])):
            if rel:
                used.add(rel.replace('\\', '/'))

    adir = os.path.join(VN, 'audio')
    stray = []
    for nm in sorted(os.listdir(adir)):
        rel = 'audio/' + nm
        if rel not in used:
            stray.append(nm)
    print('в content.js занято:', ', '.join(sorted(x for x in used if x.startswith('audio/'))) or '-')
    for nm in stray:
        p = os.path.join(adir, nm)
        print('  лишний: %-32s %d Б' % (nm, os.path.getsize(p)))
        if WRITE:
            os.remove(p)
    if not stray:
        print('  лишних файлов нет')
    return 0


if __name__ == '__main__':
    sys.exit(main())
