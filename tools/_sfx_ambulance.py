# -*- coding: utf-8 -*-
"""Сирена скорой за стеной (#92, коридор): генерирует и глушит «через стену».

  python3 tools/_sfx_ambulance.py quote    — цена
  python3 tools/_sfx_ambulance.py gen      — сгенерировать + обработать

Текст #92: «Голоса шли сбоку, приглушённые, будто через стену». Значит сирена
тоже ЗА СТЕНОЙ: генерируем чистую, потом режем верх фильтром (стена) и держим
тихо — она фон под тремя голосами бригады, а не событие.

Выход: assets/sfx/sirena_skoraya.mp3 (8 с, моно 44.1k/96k).
"""
import math, os, subprocess, sys, wave, array

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
KEY = os.path.join(WS, 'novella', 'zaryanka', '.pv_key')
if not os.environ.get('PLUSVIBE_API_KEY') and os.path.exists(KEY):
    os.environ['PLUSVIBE_API_KEY'] = open(KEY, encoding='utf-8').read().strip()
import pv  # noqa: E402

MODEL = 'elevenlabs-sound-effects-v3'
OUT = os.path.join(PROJ, 'assets', 'sfx')
NAME = 'sirena_skoraya'
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')

PROMPT = ('A distant ambulance siren heard from far away behind a building in a snowy '
          'Moscow city at night: two-tone wailing siren of a Russian emergency ambulance, '
          'muffled and quiet, passing somewhere beyond the courtyard and slowly fading, '
          'no music, no voices, no talking')
DUR = '10'

PEAK_DB = -24.5        # тихо: фон под голосами бригады (они глушены на −10 дБ, rms −32)
LOWPASS = 2500         # «через стену»: у голосов срез 3400 Гц, сирена дальше — ниже


def dur(p):
    r = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True)
    for ln in (r.stderr or '').splitlines():
        if ln.strip().startswith('Duration:'):
            h, m, s = ln.split('Duration:')[1].split(',')[0].strip().split(':')
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def to_wav(src, dst, extra=None):
    cmd = [FF, '-y', '-v', 'error', '-i', src]
    if extra:
        cmd += extra
    cmd += ['-ac', '1', '-ar', '44100', '-c:a', 'pcm_s16le', dst]
    subprocess.run(cmd, check=True)


def peak_dbfs(wav):
    with wave.open(wav, 'rb') as w:
        a = array.array('h')
        a.frombytes(w.readframes(w.getnframes()))
    return 20 * math.log10(max(1e-9, max(abs(v) for v in a) / 32768.0))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'quote'
    print('баланс: %.2f ₽' % float(pv.balance().get('balance_rub') or 0))
    pr = pv.price(MODEL, PROMPT, {'duration': DUR, 'loop': False})
    print('%s  %s с  %.2f ₽' % (NAME, DUR, float(pr.get('priceRub') or 0)))
    if mode != 'gen':
        return

    os.makedirs(OUT, exist_ok=True)
    files, st = pv.generate_to_files(
        MODEL, PROMPT,
        {'duration': DUR, 'prompt_influence': 0.55, 'loop': False,
         'output_format': 'mp3_hq'},
        outdir='assets/gen/sfx', name=NAME, max_price_rub=8)
    print('   сгенерировано за %.2f ₽' % float(st.get('priceRub') or 0))

    raw = os.path.join(OUT, NAME + '_raw.mp3')
    subprocess.run([FF, '-y', '-v', 'error', '-i', files[0], '-ac', '1',
                    '-ar', '44100', '-b:a', '96k', raw], check=True)
    if os.path.exists(files[0]) and os.path.basename(files[0]) != os.path.basename(raw):
        os.remove(files[0])

    # «через стену»: срез верха + тихий уровень
    tmp_wav = os.path.join(WS, '.tmp', '_amb.wav')
    os.makedirs(os.path.dirname(tmp_wav), exist_ok=True)
    to_wav(raw, tmp_wav, ['-af', 'lowpass=f=%d:poles=2' % LOWPASS])
    pk = peak_dbfs(tmp_wav)
    gain = PEAK_DB - pk
    dst = os.path.join(OUT, NAME + '.mp3')
    subprocess.run([FF, '-y', '-v', 'error', '-i', tmp_wav,
                    '-af', 'volume=%.2fdB' % gain, '-ac', '1', '-ar', '44100',
                    '-b:a', '96k', dst], check=True)
    print('   сырьё пик %.1f dBFS → %.1f dBFS (гейн %.1f дБ), lowpass %d Гц'
          % (pk, PEAK_DB, gain, LOWPASS))
    print('   %s: %.2f с  %d B' % (os.path.basename(dst), dur(dst), os.path.getsize(dst)))
    print('баланс после: %.2f ₽' % float(pv.balance().get('balance_rub') or 0))


if __name__ == '__main__':
    main()
