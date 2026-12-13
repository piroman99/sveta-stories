# -*- coding: utf-8 -*-
"""Уровни: голос страницы vs писк монитора vs сирена (RMS/LUFS-подобное)."""
import math, os, subprocess, sys, wave, array

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
TMP = os.path.join(WS, '.tmp')


def rms_of(path):
    wav = os.path.join(TMP, '_lv.wav')
    subprocess.run([FF, '-y', '-v', 'error', '-i', path, '-ac', '1', '-ar', '22050',
                    '-c:a', 'pcm_s16le', wav], check=True)
    with wave.open(wav, 'rb') as w:
        a = array.array('h')
        a.frombytes(w.readframes(w.getnframes()))
        rate = w.getframerate()
    if not a:
        return -99.0, 0.0, -99.0
    r = math.sqrt(sum(v * v for v in a) / len(a)) / 32768.0
    pk = max(abs(v) for v in a) / 32768.0
    return 20 * math.log10(max(r, 1e-9)), len(a) / rate, 20 * math.log10(max(pk, 1e-9))


FILES = [
    ('голос ostatsya_05_0', os.path.join(PROJ, 'vn2/audio/vo/ostatsya_05_0.mp3')),
    ('голос ostatsya_04_0', os.path.join(PROJ, 'vn2/audio/vo/ostatsya_04_0.mp3')),
    ('писк monitor_pisk', os.path.join(PROJ, 'assets/sfx/monitor_pisk.mp3')),
    ('сирена sirena', os.path.join(PROJ, 'assets/sfx/sirena.mp3')),
    ('сирена skoraya', os.path.join(PROJ, 'assets/sfx/sirena_skoraya.mp3')),
    ('голос koridor_02_0', os.path.join(PROJ, 'vn2/audio/vo/koridor_02_0.mp3')),
    ('голос koridor_02_1', os.path.join(PROJ, 'vn2/audio/vo/koridor_02_1.mp3')),
    ('голос koridor_02_2', os.path.join(PROJ, 'vn2/audio/vo/koridor_02_2.mp3')),
    ('голос koridor_02_3', os.path.join(PROJ, 'vn2/audio/vo/koridor_02_3.mp3')),
    ('выстрелы vystrely_dvor', os.path.join(PROJ, 'assets/sfx/vystrely_dvor.mp3')),
    ('музыка pusto', os.path.join(PROJ, 'assets/music/stories_posle_pusto.mp3')),
    ('музыка buden', os.path.join(PROJ, 'assets/music/stories_buden.mp3')),
]
for label, p in FILES:
    if not os.path.exists(p):
        print('%-26s НЕТ ФАЙЛА' % label)
        continue
    r, d, pk = rms_of(p)
    print('%-26s %6.2f с  rms %6.1f dBFS  пик %6.1f dBFS' % (label, d, r, pk))
