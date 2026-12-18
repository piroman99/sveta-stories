"""Проверка сборки: объём, кадры, покрытие кадра страницами, озвучка.

    python3 tools/_vn3_check.py [vn|vn2|vn3]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(folder):
    txt = open(os.path.join(ROOT, folder, 'content.js'), encoding='utf-8').read()
    m = re.search(r'window\.VN\s*=\s*', txt)
    body = txt[m.end():].strip()
    if body.endswith(';'):
        body = body[:-1]
    return json.loads(body)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else 'vn3'
    VN = os.path.join(ROOT, folder)
    d = load(folder)
    nodes = d['nodes']
    pages = chars = words = 0
    runs = []
    missing = []
    for nd in nodes:
        bg = nd.get('bg') or ''
        for pg in nd['pages']:
            pages += 1
            tx = pg.get('tx') or ''
            chars += len(tx)
            words += len([w for w in re.split(r'\s+', tx) if w])
            name = pg.get('bg') or bg
            rel = name if name.startswith('img/') else 'img/%s.webp' % name
            if rel not in missing and not os.path.exists(os.path.join(VN, rel)):
                missing.append(rel)
            if not runs or runs[-1][0] != rel or runs[-1][1] != nd['id']:
                runs.append([rel, nd['id'], 1, pages])
            else:
                runs[-1][2] += 1
    print('%s: узлов %d, страниц %d, знаков %d, слов %d' % (folder, len(nodes), pages, chars, words))
    print('кадров задействовано:', len(set(r[0] for r in runs)))
    long = [r for r in runs if r[2] >= 4]
    longest = max(runs, key=lambda r: r[2])
    print('серий по 4+ страницы на один кадр: %d (максимум %d стр. — %s, %s, с ~%d)'
          % (len(long), longest[2], os.path.basename(longest[0]), longest[1], longest[3]))
    for r in sorted(long, key=lambda x: -x[2])[:25]:
        print('  %-28s %-10s %2d стр. (с ~%d)' % (os.path.basename(r[0]), r[1], r[2], r[3]))
    if missing:
        print('НЕТ ФАЙЛОВ:', missing)
    vo = d.get('voVer')
    print('voVer:', vo if vo else 'нет озвучки')
    aud = os.path.join(VN, 'audio', 'vo')
    n = len(os.listdir(aud)) if os.path.isdir(aud) else 0
    print('mp3 в audio/vo:', n)
    print('music:', sorted((d.get('music') or {}).keys()))
    print('teaser:', d.get('avm') or 'нет')
    return 0


if __name__ == '__main__':
    sys.exit(main())
