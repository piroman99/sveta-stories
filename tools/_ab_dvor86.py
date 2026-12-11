# -*- coding: utf-8 -*-
"""A/B для страницы 86: старый безразличный тейк против нового с сожалением. 0 ₽.

    python3 tools/_ab_dvor86.py
Пишет _shots/_ab_dvor86.mp3 (старый — 0.6 с тишины — новый) и печатает длительности.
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

old = os.path.join(OUT, '_ab_old.mp3')
new = os.path.join(ROOT, 'vn2', 'audio', 'vo', 'dvor_25_1.mp3')
data = subprocess.run(['git', 'show', 'HEAD:vn2/audio/vo/dvor_25_1.mp3'],
                      cwd=ROOT, capture_output=True).stdout
open(old, 'wb').write(data)

sil = os.path.join(OUT, '_ab_sil.mp3')
subprocess.run([FF, '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono',
                '-t', '0.7', '-b:a', '96k', sil], capture_output=True)

lst = os.path.join(OUT, '_ab_list.txt')
open(lst, 'w', encoding='utf-8').write(
    "file '%s'\nfile '%s'\nfile '%s'\n" % (old, sil, new))
res = os.path.join(OUT, '_ab_dvor86.mp3')
r = subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', lst,
                    '-b:a', '96k', res], capture_output=True, text=True)
if r.returncode:
    sys.exit('ffmpeg: ' + r.stderr[-300:])
man = json.load(open(os.path.join(ROOT, '_vo', 'manifest_vn2.json'), encoding='utf-8'))
print('было %.2f с -> стало %.2f с' % (1.29, man['dvor_25_1']['dur']))
print('файл:', res, os.path.getsize(res), 'Б')
