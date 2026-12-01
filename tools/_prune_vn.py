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
# картинки, которые берёт не content.js, а index.html/app.js — их не трогаем
KEEP = {'logo.png', 'trans_logo.png'}


def main():
    data = json.loads(open(os.path.join(VN, 'content.js'), encoding='utf-8')
                      .read().split('window.VN = ', 1)[1].rsplit(';', 1)[0])
    used = set()
    for rel in (data.get('music') or {}).values():
        used.add(rel.replace('\\', '/'))
    for nd in data['nodes']:
        rels = [nd.get('bg')] + [p.get('bg') for p in nd.get('pages', [])]
        for p in nd.get('pages', []):
            vo = p.get('vo')
            if isinstance(vo, str):
                rels.append(vo)
            elif isinstance(vo, list):
                rels.extend(vo)
        for rel in rels:
            if rel:
                used.add(rel.replace('\\', '/'))

    # каталоги, где могут остаться файлы прежних версий
    dirs = [os.path.join(VN, 'audio'), os.path.join(VN, 'audio', 'vo'),
            os.path.join(VN, 'img')]
    total = 0
    for d in dirs:
        if not os.path.isdir(d):
            continue
        stray = []
        for nm in sorted(os.listdir(d)):
            p = os.path.join(d, nm)
            if not os.path.isfile(p):
                continue
            rel = os.path.relpath(p, VN).replace('\\', '/')
            if rel not in used and nm not in KEEP:
                stray.append(nm)
        if not stray:
            continue
        print('  в %s:' % os.path.relpath(d, VN))
        for nm in stray:
            p = os.path.join(d, nm)
            print('    лишний: %-34s %7.1f КБ' % (nm, os.path.getsize(p) / 1024.0))
            total += 1
            if WRITE:
                os.remove(p)
    print('занято в content.js: %d файлов' % len(used))
    print('лишних: %d%s' % (total, '' if WRITE else ' (пробный прогон, для удаления — --write)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
