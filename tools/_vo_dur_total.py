# -*- coding: utf-8 -*-
"""Длительность озвучки по папкам (сумма mp3) + md5 финальных тизеров."""
import hashlib, os, subprocess, wave

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
TMP = os.path.join(WS, '.tmp', '_durk.wav')


def dur(path):
    subprocess.run([FF, '-y', '-v', 'error', '-i', path, '-ac', '1', '-ar', '8000',
                    '-c:a', 'pcm_s16le', TMP], check=True)
    with wave.open(TMP, 'rb') as w:
        return w.getnframes() / float(w.getframerate())


for folder in ('vn', 'vn2'):
    d = os.path.join(PROJ, folder, 'audio', 'vo')
    files = sorted(f for f in os.listdir(d) if f.endswith('.mp3'))
    total = sum(dur(os.path.join(d, f)) for f in files)
    print('%-4s сегментов %3d  суммарно %7.1f с = %d мин %02d с'
          % (folder, len(files), total, int(total // 60), int(total % 60)))

print('== тизеры')
for p in ('out/_for_vk/sveta_teaser_16x9.mp4', 'out/_for_vk/sveta_teaser_9x16.mp4',
          'out/sveta_anon_alive_16x9_cue_a0_c18.mp4',
          'out/sveta_anon_alive_9x16_cue_a0_c18.mp4'):
    full = os.path.join(PROJ, p)
    if not os.path.exists(full):
        print('  %-44s НЕТ' % p)
        continue
    with open(full, 'rb') as f:
        h = hashlib.md5(f.read()).hexdigest()
    print('  %-44s %9d Б  md5 %s' % (os.path.basename(p), os.path.getsize(full), h[:8]))
