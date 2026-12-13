# -*- coding: utf-8 -*-
"""Собирает ритмичный писк монитора (метроном) из частоты сгенерированного тона.

Сырьё (elevenlabs): assets/sfx/monitor_pisk_raw.mp3 — ровный тон ~1950 Гц без
ритма. Для строки «писк монитора… ровный, как метроном» нужен МЕТРОНОМ:
короткие пики с периодом 1.0 с на той же частоте + тихий хвост (палата).

  python3 tools/_sfx_monitor_build.py
"""
import os, sys, math, tempfile, subprocess, wave as wv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
sys.path.insert(0, HERE)
from _sfx_analyze import to_wav, read  # noqa

SRC = os.path.join(PROJ, 'assets', 'sfx', 'monitor_pisk.mp3')
RAW = os.path.join(PROJ, 'assets', 'sfx', 'monitor_pisk_raw.mp3')
IN = RAW if os.path.exists(RAW) else SRC
SR = 44100
PERIOD = 1.0
BEEP = 0.14
TAIL = 0.45
TOTAL = 6.0
PEAK_DB = -13.0
TAIL_DB = -12.0        # хвост тише пика

# --- частота тона из сырья ---
tmp = os.path.join(tempfile.gettempdir(), '_sfx_monitor_src.wav')
to_wav(IN, tmp)
a, sr0 = read(tmp)
x = np.array(a, dtype=np.float64) / 32768.0
n = len(x)
win = int(0.5 * sr0)
best, bstart = -1.0, 0
for i in range(0, max(1, n - win), win // 4):
    e = float(np.sum(x[i:i + win] ** 2))
    if e > best:
        best, bstart = e, i
seg = x[bstart:bstart + win] * np.hanning(min(win, n - bstart))
sp = np.abs(np.fft.rfft(seg))
fr = np.fft.rfftfreq(len(seg), 1 / sr0)
band = (fr > 800) & (fr < 4000)
f0 = float(fr[band][np.argmax(sp[band])])

t = np.arange(int(BEEP * SR)) / SR
env = np.ones(len(t))
atk = int(0.008 * SR)
rel = int(0.070 * SR)
env[:atk] = np.linspace(0, 1, atk) ** 2
env[-rel:] = (np.linspace(1, 0, rel) ** 2)
burst = np.sin(2 * np.pi * f0 * t) * env
burst /= np.max(np.abs(burst))

tt = np.arange(int(TAIL * SR)) / SR
tail_env = np.exp(-np.linspace(0, 7, len(tt))) * (1 - np.exp(-np.linspace(0, 60, len(tt))))
tail = np.sin(2 * np.pi * f0 * tt) * tail_env
tail *= (10 ** (TAIL_DB / 20.0)) / np.max(np.abs(tail))

out = np.zeros(int(TOTAL * SR))
k = 0
t0 = 0.10
while t0 + BEEP < TOTAL:
    i = int(t0 * SR)
    out[i:i + len(burst)] += burst
    j = i + len(burst)
    seg_t = tail[:max(0, len(out) - j)]
    out[j:j + len(seg_t)] += seg_t
    k += 1
    t0 += PERIOD

out *= (10 ** (PEAK_DB / 20.0)) / max(1e-9, float(np.max(np.abs(out))))
rms = math.sqrt(float(np.mean(out ** 2)))

pcm = (np.clip(out, -1, 1) * 32767).astype('<i2')
wav = os.path.join(tempfile.gettempdir(), '_sfx_monitor_out.wav')
with wv.open(wav, 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())

subprocess.run([FF, '-y', '-v', 'error', '-i', wav, '-ac', '1', '-ar', str(SR),
                '-b:a', '96k', SRC], check=True)

print('tone %.1f Hz  beeps %d  period %.2f s  beep %.2f s' % (f0, k, PERIOD, BEEP))
print('total %.2f s  peak %.1f dBFS  rms %.1f dBFS  %d B  mono %d Hz 96k'
      % (TOTAL, 20 * math.log10(max(1e-9, float(np.max(np.abs(out))))),
         20 * math.log10(max(1e-9, rms)), os.path.getsize(SRC), SR))
