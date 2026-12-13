# -*- coding: utf-8 -*-
"""Проверка миксов: ducking виден вычитанием duck − noduck, окна 0.5 с.

  python3 tools/_sfx_scene2_check.py
"""
import math, os, subprocess, sys, wave, array

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
D = os.path.join(PROJ, 'out', 'sfx_demo')
TMP = os.path.join(WS, '.tmp')


def pcm(mp3, tag):
    wav = os.path.join(TMP, '_sc2_%s.wav' % tag)
    subprocess.run([FF, '-y', '-v', 'error', '-i', mp3, '-ac', '1', '-ar', '22050',
                    '-c:a', 'pcm_s16le', wav], check=True)
    with wave.open(wav, 'rb') as w:
        rate = w.getframerate()
        a = array.array('h')
        a.frombytes(w.readframes(w.getnframes()))
    return a, rate


def rms(ch):
    if not ch:
        return -99.0
    return 20 * math.log10(max(math.sqrt(sum(v * v for v in ch) / len(ch)) / 32768.0, 1e-9))


def check(name, duck_win):
    a, rate = pcm(os.path.join(D, name), 'a')
    b, _ = pcm(os.path.join(D, name.replace('.mp3', '_noduck.mp3')), 'b')
    n = min(len(a), len(b))
    step = int(rate * 0.5)
    inside, outside = [], []
    print('== %s   (duck ожидается %.2f–%.2f с)' % (name, duck_win[0], duck_win[1]))
    for i in range(0, n - step, step):
        t = i / rate
        da, db = a[i:i + step], b[i:i + step]
        diff = [x - y for x, y in zip(da, db)]
        d = rms(diff)
        mark = '  <-- duck' if duck_win[0] <= t < duck_win[1] else ''
        print('%5.1f  duck %6.1f  noduck %6.1f  разница %7.1f%s' % (t, rms(da), rms(db), d, mark))
        if duck_win[0] + 0.25 <= t < duck_win[1] - 0.5:
            inside.append(d)
        elif t < duck_win[0] - 0.5 or t > duck_win[1] + 1.0:
            outside.append(d)
    print('   в окне duck: разница %.1f…%.1f dB (медиана %.1f)'
          % (min(inside), max(inside), sorted(inside)[len(inside) // 2]))
    print('   вне окна:    разница %.1f…%.1f dB (медиана %.1f)'
          % (min(outside), max(outside), sorted(outside)[len(outside) // 2]))


def main():
    check('sirena_scena.mp3', (11.5, 20.0))     # страница #80 начинается ~11.5 с
    check('monitor_scena.mp3', (8.5, 15.0))      # писк стартует с страницы #101 (~8.5 с)
    return 0


if __name__ == '__main__':
    sys.exit(main())
