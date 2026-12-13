# -*- coding: utf-8 -*-
"""Полная картина сцены во дворе: страницы #72-#79 с музыкой, выстрелами и осечкой.

  python3 tools/_sfx_scene.py

Собирает в out/sfx_demo/:
  scena_duck30.mp3 — музыка уходит до 30 % на выстрелах и на осечке
  scena_duck18.mp3 — то же, до 18 %
  scena_noduck.mp3 — без приглушения (контроль)

Порядок и голоса — настоящие: dvor_11_0 … dvor_18_0, пауза между страницами
как у читателя (0.5 с). Sfx стартует вместе с голосом страницы — так будет и
в движке (показ страницы = старт голоса и @sfx одновременно).
"""
import math, os, subprocess, sys, wave, array

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
OUT = os.path.join(PROJ, 'out', 'sfx_demo')
SFX = os.path.join(PROJ, 'assets', 'sfx')
MUSIC = os.path.join(PROJ, 'assets', 'music', 'stories_buden.mp3')
VO = os.path.join(PROJ, 'vn2', 'audio', 'vo')
TMP = os.path.join(WS, '.tmp', 'sfx_scene')
RATE = 44100

MUSIC_IN = 40.0
GAP = 0.5           # пауза между страницами
TAIL = 1.5          # хвост после последней страницы
ATTACK = 0.25
HOLD = 2.20
RELEASE = 0.90

# (номер страницы в узле, sfx или None)
PAGES = [
    (11, None),
    (12, None),
    (13, 'vystrely_dvor'),
    (14, None),
    (15, None),
    (16, None),
    (17, 'osechka'),
    (18, None),
]


def dur(p):
    r = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True)
    for ln in (r.stderr or '').splitlines():
        if ln.strip().startswith('Duration:'):
            h, m, s = ln.split('Duration:')[1].split(',')[0].strip().split(':')
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def pcm(src, dst, ss=None, t=None):
    cmd = [FF, '-y', '-v', 'error']
    if ss:
        cmd += ['-ss', '%.3f' % ss]
    if t:
        cmd += ['-t', '%.3f' % t]
    cmd += ['-i', src, '-ac', '1', '-ar', str(RATE), '-c:a', 'pcm_s16le', dst]
    subprocess.run(cmd, check=True)
    with wave.open(dst, 'rb') as w:
        a = array.array('h')
        a.frombytes(w.readframes(w.getnframes()))
    return a


def write_wav(path, samples):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        a = array.array('h', (max(-32768, min(32767, int(round(v)))) for v in samples))
        w.writeframes(a.tobytes())


def gain_curve(n, windows):
    """windows: [(start_sec, duck)] — окна приглушения."""
    out = [1.0] * n
    for start, duck in windows:
        d0, d1 = start, start + ATTACK
        d2, d3 = d1 + HOLD, d1 + HOLD + RELEASE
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


def build(name, duck):
    os.makedirs(TMP, exist_ok=True)
    clips = []
    for page, sfx in PAGES:
        v = pcm(os.path.join(VO, 'dvor_%d_0.mp3' % page),
                os.path.join(TMP, 'v%d.wav' % page))
        clips.append((page, v, sfx))
    total = sum(len(c[1]) for c in clips) + int(GAP * RATE) * (len(clips) - 1) \
        + int(TAIL * RATE)
    n = total
    mix = [0.0] * n

    # раскладка голосов + позиции sfx
    pos, sfx_windows = 0, []
    for page, v, sfx in clips:
        for i, s in enumerate(v):
            if pos + i < n:
                mix[pos + i] += s
        if sfx:
            sxa = pcm(os.path.join(SFX, sfx + '.mp3'),
                      os.path.join(TMP, 's_%s.wav' % sfx))
            for i, s in enumerate(sxa):
                if pos + i < n:
                    mix[pos + i] += s
            if duck is not None:
                sfx_windows.append((pos / RATE, duck))
        pos += len(v) + int(GAP * RATE)

    # музыка
    mus = pcm(MUSIC, os.path.join(TMP, 'mus.wav'), ss=MUSIC_IN,
              t=n / RATE + 0.2)
    gains = gain_curve(n, sfx_windows) if duck is not None else [1.0] * n
    for i in range(min(len(mus), n)):
        mix[i] += mus[i] * gains[i]

    peak = max((abs(v) for v in mix), default=1.0) / 32768.0
    lim = None
    if peak > 0.95:
        k = 0.95 / peak
        mix = [v * k for v in mix]
        lim = 20 * math.log10(k)
    tmp_wav = os.path.join(TMP, 'mix.wav')
    write_wav(tmp_wav, mix)
    dst = os.path.join(OUT, name)
    subprocess.run([FF, '-y', '-v', 'error', '-i', tmp_wav, '-ac', '1',
                    '-ar', '44100', '-b:a', '128k', dst], check=True)
    print('%-20s %6.2f с  %8d B  лимитер %s  duck-окна %s'
          % (name, dur(dst), os.path.getsize(dst),
             ('%.1f dB' % lim) if lim is not None else 'нет',
             ', '.join('%.2f с/%.0f%%' % (t, d * 100) for t, d in sfx_windows)))
    return dst


def main():
    os.makedirs(OUT, exist_ok=True)
    print('страницы:', ', '.join('#%d' % p for p, _ in PAGES))
    build('scena_duck30.mp3', 0.30)
    build('scena_duck18.mp3', 0.18)
    build('scena_noduck.mp3', None)


if __name__ == '__main__':
    main()
