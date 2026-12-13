# -*- coding: utf-8 -*-
"""История 2 — SFX, проба: выстрелы во дворе (#? «Три выстрела…») и осечка.

  python3 tools/_sfx_shots.py quote
  python3 tools/_sfx_shots.py gen

Модель elevenlabs-sound-effects-v3, 1.36 ₽/звук (замер 2026-12-13).
Файлы кладём в assets/sfx/<имя>.mp3 (в vn2/audio/sfx поедет после его вердикта).
"""
import os, subprocess, sys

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
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')

SFX = [
    ('vystrely_dvor',
     'Three pistol shots fired in quick succession in an empty snowy city '
     'courtyard at night: two shots close together, then one more; flat, dry, '
     'matter-of-fact cracks with almost no echo, a brief tail between concrete '
     'walls, then silence. No music, no voices, no talking, no footsteps, '
     'no sirens',
     '5'),
    ('osechka',
     'A single dry click of a pistol hammer falling on an empty chamber, one '
     'short sharp metallic snap in a quiet snowy courtyard at night, then '
     'silence. No gunshot, no music, no voices, no talking',
     '3'),
]


def dur(p):
    r = subprocess.run([FF, '-hide_banner', '-i', p], capture_output=True, text=True)
    for ln in (r.stderr or '').splitlines():
        if ln.strip().startswith('Duration:'):
            h, m, s = ln.split('Duration:')[1].split(',')[0].strip().split(':')
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def lufs(p):
    r = subprocess.run([FF, '-hide_banner', '-nostats', '-i', p, '-af',
                        'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    out = (r.stderr or '').strip().splitlines()
    i, lra, peak = None, None, None
    for ln in out:
        s = ln.strip()
        if s.startswith('I:') and 'LUFS' in s:
            i = s
        elif s.startswith('LRA:') and 'LU' in s:
            lra = s
        elif s.startswith('Peak:') and 'dBFS' in s:
            peak = s
    return i, lra, peak


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'quote'
    bal = float(pv.balance().get('balance_rub') or 0)
    print('баланс: %.2f ₽' % bal)
    todo = [s for s in SFX
            if not (os.path.exists(os.path.join(OUT, s[0] + '.mp3'))
                    and os.path.getsize(os.path.join(OUT, s[0] + '.mp3')) > 5000)]
    total = 0.0
    for name, prompt, d in todo:
        p = pv.price(MODEL, prompt, {'duration': d})
        total += float(p.get('priceRub') or 0)
        print('%-16s %.2f ₽  (duration %s с)' % (name, float(p.get('priceRub') or 0), d))
    print('смета: %d звук(ов) = %.2f ₽' % (len(todo), total))
    if mode != 'gen':
        return
    os.makedirs(OUT, exist_ok=True)
    for name, prompt, d in todo:
        print('== %s' % name)
        files, st = pv.generate_to_files(
            MODEL, prompt,
            {'duration': d, 'prompt_influence': 0.55, 'loop': False,
             'output_format': 'mp3_hq'},
            outdir='assets/gen/sfx', name=name, max_price_rub=4)
        mp3 = os.path.join(OUT, name + '.mp3')
        subprocess.run([FF, '-y', '-v', 'error', '-i', files[0],
                        '-ac', '1', '-ar', '44100', '-b:a', '96k', mp3], check=True)
        if os.path.exists(files[0]) and os.path.basename(files[0]) != os.path.basename(mp3):
            os.remove(files[0])
        print('   %.2f ₽  %.2f с  %d B' % (float(st.get('priceRub') or 0),
                                           dur(mp3), os.path.getsize(mp3)))
    print('\nбаланс после: %.2f ₽' % float(pv.balance().get('balance_rub') or 0))
    for name, _, _ in SFX:
        f = os.path.join(OUT, name + '.mp3')
        if os.path.exists(f):
            i, lra, peak = lufs(f)
            print('%-16s %6.2f с  %7d B  %s  %s' % (name, dur(f), os.path.getsize(f), i, peak))


if __name__ == '__main__':
    main()
