#!/usr/bin/env python3
"""Побайтовая сверка живого Pages сборника с локальной сборкой vn2."""
import hashlib
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 'https://piroman99.github.io/sveta-stories/'

FILES = ['vn2/content.js', 'vn2/media/teaser_v3.mp4'] + [
    'vn2/img/%s.webp' % n for n in (
        'n01_november', 'n03_snow_tuesday', 'n04_yard_shots', 'n04b_pov_vystrel',
        'n05_above', 'n06_police', 'n07_hospital_parents', 'n07_koridor',
        'n08_hospital_mandarins', 'n09_year_later', 'n10_funeral', 'n11_daughter',
        'n12_grave', 'n11_svetina_room', 'n13_coma_voda', 'n14_coma_swadba',
        'n14_coma_karnaval', 'n14_coma_sakura', 'n15_coma_potolok',
        'n16_rehab_vertical', 'n17_computer',
    )
]

WAIT = 900
if '--wait' in sys.argv:
    WAIT = int(sys.argv[sys.argv.index('--wait') + 1])


def md5_local(rel):
    with open(os.path.join(ROOT, rel), 'rb') as fh:
        return hashlib.md5(fh.read()).hexdigest()


def md5_live(rel):
    url = BASE + rel
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return hashlib.md5(r.read()).hexdigest()


t0 = time.time()
bad = list(FILES)
while True:
    bad = []
    for rel in FILES:
        try:
            if md5_live(rel) != md5_local(rel):
                bad.append(rel)
        except Exception as exc:                      # noqa: BLE001
            bad.append('%s (%s)' % (rel, type(exc).__name__))
    if not bad:
        print('ok: %d файлов совпали побайтово за %d с' % (len(FILES), time.time() - t0))
        sys.exit(0)
    if time.time() - t0 > WAIT:
        print('не дождались, расходятся %d:' % len(bad))
        for b in bad:
            print('  ', b)
        sys.exit(1)
    print('ждём Pages: %d из %d не совпали' % (len(bad), len(FILES)), flush=True)
    time.sleep(30)
