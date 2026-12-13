# -*- coding: utf-8 -*-
"""Уровни для калибровки: голос, сирена, музыка — rms и пик."""
import array, math, os, subprocess, wave

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
TMP = os.path.join(WS, '.tmp', '_lvls.wav')


def rd(p):
    subprocess.run([FF, '-y', '-v', 'error', '-i', p, '-ac', '1', '-ar', '44100',
                    '-c:a', 'pcm_s16le', TMP], check=True)
    with wave.open(TMP, 'rb') as f:
        a = array.array('h')
        a.frombytes(f.readframes(f.getnframes()))
    return a


def db(x):
    return 20 * math.log10(max(1e-9, x))


for n in ['vn2/audio/vo/koridor_00_0.mp3', 'vn2/audio/vo/koridor_01_0.mp3',
          'vn2/audio/vo/koridor_02_0.mp3', 'assets/sfx/sirena_skoraya.mp3',
          'assets/music/stories_posle_pusto.mp3']:
    p = os.path.join(PROJ, n)
    a = rd(p)
    print('%-24s %6.2f с  rms %6.1f  пик %6.1f'
          % (os.path.basename(n), len(a) / 44100.0,
             db(math.sqrt(sum(v * v for v in a) / max(1, len(a))) / 32768.0),
             db(max(abs(v) for v in a) / 32768.0)))
