# -*- coding: utf-8 -*-
"""Починка после _vo_rekey_vn2.py apply: цепочка копий (12<-06, 18<-12 ...)
записала ОДИН звук в несколько ключей с разным текстом.

Берём эталон из git: vn2/audio/vo/<старый ключ>.mp3 (коммит деплоя, старые
номера), кладём в _vo/mp3_vn2/<новый ключ>_0.mp3 и пересобираем wav.

    python3 tools/_vo_rekey_fix_vn2.py           # показать, что будет
    python3 tools/_vo_rekey_fix_vn2.py apply
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
MAN = os.path.join(PROJ, '_vo', 'manifest_vn2.json')
MP3 = os.path.join(PROJ, '_vo', 'mp3_vn2')
RAW = os.path.join(PROJ, '_vo', 'raw_vn2')


def git_blob(path):
    r = subprocess.run(['git', '-C', PROJ, 'show', 'HEAD:' + path],
                       capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout


def main():
    apply = len(sys.argv) > 1 and sys.argv[1] == 'apply'
    man = json.load(open(MAN, encoding='utf-8'))
    rekey = {k: v['rekeyed_from'] for k, v in man.items() if v.get('rekeyed_from')}
    print('записей с rekeyed_from:', len(rekey))
    chains = [k for k, v in rekey.items() if v in rekey]
    print('цепочек (источник сам перенесён):', len(chains))

    ok, bad = 0, []
    for new, old in sorted(rekey.items()):
        src = 'vn2/audio/vo/%s.mp3' % old
        data = git_blob(src)
        if not data:
            bad.append((new, old, 'нет в git'))
            continue
        dst = os.path.join(MP3, new + '_0.mp3')
        ok += 1
        if apply:
            with open(dst, 'wb') as f:
                f.write(data)
    print('восстановить из git:', ok)
    for b in bad:
        print('   БЕДА', b)

    if not apply:
        print('(пробный прогон)')
        return 0

    # wav-мастера пересобираем из mp3 (в git их нет)
    ff = os.path.join(PROJ, '..', '..', '.probe', '.lib', 'imageio_ffmpeg',
                      'binaries', 'ffmpeg-linux-x86_64-v7.0.2')
    ff = os.path.abspath(ff)
    done = 0
    for new in sorted(rekey):
        rec = man[new]
        stem = os.path.splitext(rec['file'])[0]
        mp3 = os.path.join(MP3, stem + '.mp3')
        wav = os.path.join(RAW, stem + '.wav')
        r = subprocess.run([ff, '-y', '-i', mp3, '-ar', '44100', '-ac', '1', wav],
                           capture_output=True, text=True)
        if r.returncode == 0:
            done += 1
        else:
            print('   ffmpeg fail', new, r.stderr.strip()[-200:])
    print('wav пересобрано:', done)
    return 0


if __name__ == '__main__':
    sys.exit(main())
