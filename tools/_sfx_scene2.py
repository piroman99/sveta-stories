# -*- coding: utf-8 -*-
"""Миксы для прослушивания новых звуков: сирена (#80-#82) и писк монитора (#101).

  python3 tools/_sfx_scene2.py

Собирает в out/sfx_demo/:
  sirena_scena.mp3   — dvor #79-#82: сирена стартует на #80, ПРОДОЛЖАЕТСЯ на #81
                       (не с нуля), на #82 снимается; музыка приглушена, пока играет
  monitor_scena.mp3  — ostatsya #99-#103: писк монитора на #101, 6.0 с, метроном

Голоса настоящие, пауза между страницами как у читателя (0.5 с). Слуха у меня нет:
файлы нужны Ивану, числа — мне.
"""
import math, os, subprocess, sys, wave, array

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
sys.path.insert(0, HERE)
from _sfx_scene import dur, pcm, write_wav, RATE  # noqa: E402

OUT = os.path.join(PROJ, 'out', 'sfx_demo')
SFX = os.path.join(PROJ, 'assets', 'sfx')
MUSIC = os.path.join(PROJ, 'assets', 'music')
VO = os.path.join(PROJ, 'vn2', 'audio', 'vo')
TMP = os.path.join(WS, '.tmp', 'sfx_scene2')

GAP = 0.5
TAIL = 2.0
ATTACK = 0.25
RELEASE = 0.90
DUCK = 0.30
NODUCK = '--noduck' in sys.argv

SCENES = [
    # (имя, узел, [(страница в узле, sfx или None)], музыка, смещение музыки, пик?)
    ('sirena_scena.mp3', 'dvor',
     [(19, None), (20, 'sirena'), (21, None), (22, None)],
     'stories_buden.mp3', 40.0),
    ('monitor_scena.mp3', 'ostatsya',
     [(4, None), (5, 'monitor_pisk'), (6, None), (7, None)],
     'stories_posle_pusto.mp3', 30.0),
]


def gain_curve_len(n, windows):
    """windows: [(start, dur, duck)] — приглушение на время звука + возврат."""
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


def build(name, node, pages, music, music_in, force_k=None, duck_on=True):
    os.makedirs(TMP, exist_ok=True)
    clips = []
    for page, sfx in pages:
        v = pcm(os.path.join(VO, '%s_%02d_0.mp3' % (node, page)),
                os.path.join(TMP, 'v%d.wav' % page))
        clips.append((page, v, sfx))

    total = sum(len(c[1]) for c in clips) + int(GAP * RATE) * (len(clips) - 1) \
        + int(TAIL * RATE)
    n = total
    mix = [0.0] * n
    pos = 0
    sfx_windows = []
    log = []
    for page, v, sfx in clips:
        for i, s in enumerate(v):
            if pos + i < n:
                mix[pos + i] += s
        if sfx:
            sxa = pcm(os.path.join(SFX, sfx + '.mp3'), os.path.join(TMP, 's_%s.wav' % sfx))
            for i, s in enumerate(sxa):
                if pos + i < n:
                    mix[pos + i] += s
            sfx_windows.append((pos / RATE, len(sxa) / RATE, DUCK))
            log.append('%s на #%d: %.2f с, duck %.0f%%' % (sfx, page, len(sxa) / RATE,
                                                           DUCK * 100))
        pos += len(v) + int(GAP * RATE)

    mus = pcm(os.path.join(MUSIC, music), os.path.join(TMP, 'mus.wav'), ss=music_in,
              t=n / RATE + 0.2)
    gains = gain_curve_len(n, sfx_windows) if duck_on else [1.0] * n
    for i in range(min(len(mus), n)):
        mix[i] += mus[i] * gains[i]

    peak = max((abs(v) for v in mix), default=1.0) / 32768.0
    lim = None
    if peak > 0.95:
        k = 0.95 / peak
    else:
        k = 1.0
    if force_k is not None:
        k = force_k          # один и тот же гейн для duck и noduck — иначе разница врёт
    if abs(k - 1.0) > 1e-9:
        mix = [v * k for v in mix]
        lim = 20 * math.log10(k)
    wav = os.path.join(TMP, 'mix.wav')
    write_wav(wav, mix)
    if not duck_on:
        name = name.replace('.mp3', '_noduck.mp3')
    dst = os.path.join(OUT, name)
    subprocess.run([FF, '-y', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '44100',
                    '-b:a', '128k', dst], check=True)
    print('%-20s %6.2f с  %8d B  лимитер %s' % (name, dur(dst), os.path.getsize(dst),
                                                ('%.1f dB' % lim) if lim is not None else 'нет'))
    for ln in log:
        print('   ', ln)
    return dst, k


def main():
    os.makedirs(OUT, exist_ok=True)
    if NODUCK:
        for name, node, pages, music, m_in in SCENES:
            print('== %s  (%s, страницы %s, музыка %s с %.1f с)'
                  % (name, node, ', '.join('#%d' % p for p, _ in pages), music, m_in))
            build(name, node, pages, music, m_in, duck_on=False)
        return
    # сначала контроль без duck — его гейн берём и для основного микса
    ks = {}
    for name, node, pages, music, m_in in SCENES:
        print('== контроль %s' % name.replace('.mp3', '_noduck.mp3'))
        _, k = build(name, node, pages, music, m_in, duck_on=False)
        ks[name] = k
    for name, node, pages, music, m_in in SCENES:
        print('== %s  (%s, страницы %s, музыка %s с %.1f с)'
              % (name, node, ', '.join('#%d' % p for p, _ in pages), music, m_in))
        build(name, node, pages, music, m_in, force_k=ks[name])


if __name__ == '__main__':
    main()
