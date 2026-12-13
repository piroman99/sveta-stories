# -*- coding: utf-8 -*-
"""Собирает ритмичный писк монитора (метроном) из частоты сгенерированного тона.

Сырьё (elevenlabs): assets/sfx/monitor_pisk_raw.mp3 — ровный тон ~1956 Гц без
ритма. Для строки «писк монитора… ровный, как метроном» нужен МЕТРОНОМ:
короткие пики на той же частоте + тихий хвост (палата).

  python3 tools/_sfx_monitor_build.py                      — в assets/sfx/monitor_pisk.mp3
  python3 tools/_sfx_monitor_build.py --period 1.8 --beep 0.30 --peak -19 \\
      --out assets/sfx/monitor_pisk_a.mp3                  — вариант с параметрами

Параметры (Иван 2026-12-13: «слишком часто, слишком короткий и слишком громкий»):
  --period  секунд между пиками (было 1.0)
  --beep    длина пика (было 0.14)
  --peak    пик, dBFS (было −13.0)
  --atk/--rel  атака/спад пика, секунды (мягче — не «тыкает»)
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


def arg(name, default, cast=float):
    if name in sys.argv:
        return cast(sys.argv[sys.argv.index(name) + 1])
    return default


RAW = os.path.join(PROJ, 'assets', 'sfx', 'monitor_pisk_raw.mp3')
OUT = arg('--out', os.path.join(PROJ, 'assets', 'sfx', 'monitor_pisk.mp3'), str)
SR = 44100
PERIOD = arg('--period', 1.0)
BEEP = arg('--beep', 0.14)
TAIL = arg('--tail', 0.45)
TOTAL = arg('--total', 6.0)
PEAK_DB = arg('--peak', -13.0)
TAIL_DB = arg('--tail_db', -14.0)     # хвост относительно пика
ATK = arg('--atk', 0.008)
REL = arg('--rel', 0.070)

# --- частота тона из сырья ---
tmp = os.path.join(tempfile.gettempdir(), '_sfx_monitor_src.wav')
to_wav(RAW, tmp)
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
atk = max(1, int(ATK * SR))
rel = max(1, int(REL * SR))
env[:atk] = np.sin(np.linspace(0, np.pi / 2, atk)) ** 2
env[-rel:] = np.cos(np.linspace(0, np.pi / 2, rel)) ** 2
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

os.makedirs(os.path.dirname(OUT), exist_ok=True)
subprocess.run([FF, '-y', '-v', 'error', '-i', wav, '-ac', '1', '-ar', str(SR),
                '-b:a', '96k', OUT], check=True)

print('%s' % os.path.basename(OUT))
print('  tone %.1f Hz  пиков %d  период %.2f с  пик %.2f с  атака %.0f мс  спад %.0f мс'
      % (f0, k, PERIOD, BEEP, ATK * 1000, REL * 1000))
print('  %.2f с  пик %.1f dBFS  rms %.1f dBFS  %d B  моно %d Hz 96k'
      % (TOTAL, 20 * math.log10(max(1e-9, float(np.max(np.abs(out))))),
         20 * math.log10(max(1e-9, rms)), os.path.getsize(OUT), SR))
