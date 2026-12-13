# -*- coding: utf-8 -*-
"""Пересчёт уже сгенерированной сирены скорой под нужный фильтр и уровень.

  python3 tools/_sfx_ambulance_post.py [--lowpass 2500] [--peak -24.5]

Читает assets/sfx/sirena_skoraya_raw.mp3 (чистая генерация) и пишет
assets/sfx/sirena_skoraya.mp3 — без новых трат.
"""
import math, os, subprocess, sys, wave, array

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
OUT = os.path.join(PROJ, 'assets', 'sfx')
RAW = os.path.join(OUT, 'sirena_skoraya_raw.mp3')
DST = os.path.join(OUT, 'sirena_skoraya.mp3')
TMP = os.path.join(WS, '.tmp', '_amb2.wav')


def arg(name, default):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def arg_s(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    lowpass = arg('--lowpass', 2500)
    peak_db = arg('--peak', -24.5)
    dst = arg_s('--out', DST)
    os.makedirs(os.path.dirname(TMP), exist_ok=True)
    subprocess.run([FF, '-y', '-v', 'error', '-i', RAW,
                    '-af', 'lowpass=f=%d:poles=2' % int(lowpass),
                    '-ac', '1', '-ar', '44100', '-c:a', 'pcm_s16le', TMP], check=True)
    with wave.open(TMP, 'rb') as w:
        a = array.array('h')
        a.frombytes(w.readframes(w.getnframes()))
        rate = w.getframerate()
    pk = 20 * math.log10(max(1e-9, max(abs(v) for v in a) / 32768.0))
    rms = 20 * math.log10(max(1e-9, math.sqrt(sum(v * v for v in a) / len(a)) / 32768.0))
    gain = peak_db - pk
    subprocess.run([FF, '-y', '-v', 'error', '-i', TMP, '-af', 'volume=%.2fdB' % gain,
                    '-ac', '1', '-ar', '44100', '-b:a', '96k', dst], check=True)
    print('lowpass %d Гц, пик %.1f → %.1f dBFS (гейн %.1f), rms %.1f → %.1f dBFS'
          % (lowpass, pk, peak_db, gain, rms, rms + gain))
    print('%s: %.2f с  %d B' % (os.path.basename(dst), len(a) / rate,
                                os.path.getsize(dst)))


if __name__ == '__main__':
    main()
