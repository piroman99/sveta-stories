# -*- coding: utf-8 -*-
"""A/B для страницы 86: старый безразличный тейк против нового с сожалением. 0 ₽.

    python3 tools/_ab_dvor86.py [коммит-со-старым-тейком]
Пишет _shots/_ab_dvor86.mp3 (старый — 0.8 с тишины — новый), печатает md5 и
длительности: старый тейк берётся из git, а не с диска (на диске уже новый).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg',
                  'binaries', 'ffmpeg-linux-x86_64-v7.0.2')
OUT = os.path.join(ROOT, '_shots')
REL = 'vn2/audio/vo/dvor_25_1.mp3'
OLD_COMMIT = sys.argv[1] if len(sys.argv) > 1 else '39e2acd'

os.makedirs(OUT, exist_ok=True)
old = os.path.join(OUT, '_ab_old.mp3')
data = subprocess.run(['git', 'show', '%s:%s' % (OLD_COMMIT, REL)],
                      cwd=ROOT, capture_output=True).stdout
if not data:
    sys.exit('нет файла в коммите %s' % OLD_COMMIT)
open(old, 'wb').write(data)
new = os.path.join(ROOT, REL)


def md5(p):
    return subprocess.run(['md5sum', p], capture_output=True, text=True).stdout[:8]


def dur(p):
    r = subprocess.run([FF, '-i', p, '-f', 'null', '-'], capture_output=True, text=True)
    for line in r.stderr.split('\n'):
        if 'Duration' in line:
            t = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = t.split(':')
            return float(h) * 3600 + float(m) * 60 + float(s)
    return -1


sil = os.path.join(OUT, '_ab_sil.mp3')
subprocess.run([FF, '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono',
                '-t', '0.8', '-b:a', '96k', sil], capture_output=True)
lst = os.path.join(OUT, '_ab_list.txt')
open(lst, 'w', encoding='utf-8').write("file '%s'\nfile '%s'\nfile '%s'\n" % (old, sil, new))
res = os.path.join(OUT, '_ab_dvor86.mp3')
r = subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-b:a', '96k', res], capture_output=True, text=True)
if r.returncode:
    sys.exit('ffmpeg: ' + r.stderr[-300:])
print('старый %s %.2f с  |  новый %s %.2f с' % (md5(old), dur(old), md5(new), dur(new)))
print('файл:', res, os.path.getsize(res), 'Б')
