# -*- coding: utf-8 -*-
"""Сдвиг ключей озвучки истории 2 после вставки 3 страниц в узел `uiti`.

Страницы uiti с номером >= 10 переезжают на +3. Ключ сегмента — `<узел>_<pp>_<k>`,
файлы называются `<ключ>_0.mp3` / `<ключ>_0.wav`, в манифесте поле `file` — имя wav.

Сдвиг в ДВА ПРОХОДА (через временные имена): иначе цепочка переносов
(10->13, 13->16 …) записывает один звук в несколько ключей — так уже было
2026-12-09 и лечилось `_vo_rekey_fix_vn2.py`.

    python3 tools/_vo_rekey_shift.py            # показать план
    python3 tools/_vo_rekey_shift.py apply
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
MAN = os.path.join(PROJ, '_vo', 'manifest_vn2.json')
FOLDERS = ('_vo/mp3_vn2', '_vo/raw_vn2')

NODE = 'uiti'
FROM = 10
SHIFT = 3
TMP = '__shift_'


def shift_key(k):
    m = re.match(r'^%s_(\d\d)_(\d)$' % NODE, k)
    if not m:
        return None
    p, seg = int(m.group(1)), int(m.group(2))
    if p < FROM:
        return None
    return '%s_%02d_%d' % (NODE, p + SHIFT, seg)


def main():
    apply = len(sys.argv) > 1 and sys.argv[1] == 'apply'
    man = json.load(open(MAN, encoding='utf-8'))
    moves = {}
    for k in man:
        nk = shift_key(k)
        if nk:
            moves[k] = nk
    print('переносим записей:', len(moves))
    for k in sorted(moves):
        print('  %s -> %s' % (k, moves[k]))
    if not apply:
        print('(пробный прогон)')
        return 0

    for folder in FOLDERS:
        d = os.path.join(PROJ, folder)
        if not os.path.isdir(d):
            print('нет папки:', folder)
            continue
        stage, missing = [], 0
        for k, nk in moves.items():
            ext = '.mp3' if folder.endswith('mp3_vn2') else '.wav'
            src = os.path.join(d, k + '_0' + ext)
            if not os.path.exists(src):
                missing += 1
                continue
            tmp = os.path.join(d, TMP + nk + '_0' + ext)
            os.replace(src, tmp)
            stage.append((tmp, os.path.join(d, nk + '_0' + ext)))
        for tmp, dst in stage:
            os.replace(tmp, dst)
        print('%s: перенесено %d, не найдено %d' % (folder, len(stage), missing))

    new_man = {k: v for k, v in man.items() if k not in moves}
    for k, nk in moves.items():
        v = dict(man[k])
        v['file'] = nk + '_0.wav'
        v['rekeyed_from'] = k
        new_man[nk] = v
    json.dump(new_man, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('манифест перезаписан, записей:', len(new_man))
    return 0


if __name__ == '__main__':
    sys.exit(main())
