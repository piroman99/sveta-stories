# -*- coding: utf-8 -*-
"""Микс #90–#93 коридора: голоса бригады за стеной + сирена скорой (duck 0.72).

  python3 tools/_sfx_scene3.py

Собирает out/sfx_demo/koridor_scena.mp3 (страницы #90–#93 «Свет в конце»).
Голоса настоящие: koridor_00_0 … koridor_02_3 (на #92 их четыре — закадр и три
реплики бригады), музыка stories_posle_pusto.mp3.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
sys.path.insert(0, HERE)
from _sfx_scene import pcm, write_wav, RATE, dur  # noqa: E402

OUT = os.path.join(PROJ, 'out', 'sfx_demo')
SFX = os.path.join(PROJ, 'assets', 'sfx')
MUSIC = os.path.join(PROJ, 'assets', 'music', 'stories_posle_pusto.mp3')
VO = os.path.join(PROJ, 'vn2', 'audio', 'vo')
TMP = os.path.join(WS, '.tmp', 'sfx_scene3')

GAP = 0.5
TAIL = 1.5
ATTACK = 0.25
RELEASE = 0.90
DUCK = 0.50          # как в @sfx sirena_skoraya 0.50
SFX_NAME = 'sirena_skoraya'
OUT_NAME = 'koridor_scena.mp3'

for _a, _k in (('--duck', 'DUCK'), ('--sfx', 'SFX_NAME'), ('--out', 'OUT_NAME')):
    if _a in sys.argv:
        _v = sys.argv[sys.argv.index(_a) + 1]
        globals()[_k] = float(_v) if _k == 'DUCK' else _v

# страницы коридора: (номер в узле, [(голос, ...)])
PAGES = [
    (0, ['koridor_00_0'], None),
    (1, ['koridor_01_0'], SFX_NAME),
    (2, ['koridor_02_0', 'koridor_02_1', 'koridor_02_2', 'koridor_02_3'], None),
    (3, ['koridor_03_0'], None),
]


def gain_curve(n, windows):
    import math
    out = [1.0] * n
    for start, d, duck in windows:
        d0, d1 = start, start + ATTACK
        d2, d3 = start + d - RELEASE, start + d
        i0, i1 = int(d0 * RATE), int(d1 * RATE)
        i2, i3 = int(d2 * RATE), int(d3 * RATE)
        for i in range(max(0, i0), min(n, i3)):
            if i < i1:
                k = (i - i0) / max(1, i1 - i0)
                v = 1.0 + (duck - 1.0) * (0.5 - 0.5 * math.cos(math.pi * k))
            elif i < i2:
                v = duck
            else:
                k = (i - i2) / max(1, i3 - i2)
                v = duck + (1.0 - duck) * (0.5 - 0.5 * math.cos(math.pi * k))
            if v < out[i]:
                out[i] = v
    return out


def main():
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    clips = []
    for page, voices, sfx in PAGES:
        segs = [pcm(os.path.join(VO, v + '.mp3'), os.path.join(TMP, v + '.wav'))
                for v in voices]
        clips.append((page, segs, sfx))

    total = sum(sum(len(s) for s in segs) for _, segs, _ in clips) \
        + int(GAP * RATE) * (len(clips) - 1) + int(TAIL * RATE)
    mix = [0.0] * total
    pos = 0
    windows = []
    for page, segs, sfx in clips:
        print('#%d: %s' % (page, ', '.join('%.2f с' % (len(s) / RATE) for s in segs)))
        # движок запускает @sfx в момент показа страницы, т.е. ДО её реплик
        if sfx:
            sxa = pcm(os.path.join(SFX, sfx + '.mp3'), os.path.join(TMP, 's.wav'))
            for i, v in enumerate(sxa):
                if pos + i < total:
                    mix[pos + i] += v
            windows.append((pos / RATE, len(sxa) / RATE, DUCK))
            print('   %s: %.2f с, старт %.2f с, duck %.0f%%'
                  % (sfx, len(sxa) / RATE, pos / RATE, DUCK * 100))
        for seg in segs:
            for i, v in enumerate(seg):
                if pos + i < total:
                    mix[pos + i] += v
            pos += len(seg)
        pos += int(GAP * RATE)

    mus = pcm(MUSIC, os.path.join(TMP, 'mus.wav'), ss=20.0, t=total / RATE + 0.2)
    gains = gain_curve(total, windows)
    for i in range(min(len(mus), total)):
        mix[i] += mus[i] * gains[i]

    pk = max((abs(v) for v in mix), default=1.0) / 32768.0
    lim = None
    if pk > 0.95:
        k = 0.95 / pk
        mix = [v * k for v in mix]
        lim = 20 * __import__('math').log10(k)
    wav = os.path.join(TMP, 'mix.wav')
    write_wav(wav, mix)
    dst = os.path.join(OUT, OUT_NAME)
    subprocess.run([FF, '-y', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '44100',
                    '-b:a', '128k', dst], check=True)
    print('%s  %.2f с  %d B  лимитер %s'
          % (OUT_NAME, dur(dst), os.path.getsize(dst), ('%.1f dB' % lim) if lim else 'нет'))


if __name__ == '__main__':
    main()
