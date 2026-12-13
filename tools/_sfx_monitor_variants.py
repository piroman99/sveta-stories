# -*- coding: utf-8 -*-
"""Два варианта писка монитора + миксы для прослушивания.

  python3 tools/_sfx_monitor_variants.py

A — реже и тише: период 1.8 с, пик 0.32 с, пик −19 dBFS
B — ещё реже:   период 2.4 с, пик 0.40 с, пик −22 dBFS
Собирает assets/sfx/monitor_pisk_a|b.mp3 и out/sfx_demo/monitor_scena_a|b.mp3
(страницы #99–#103 «Осталась», голос+музыка+писк, как в игре).
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import _sfx_scene2 as S  # noqa: E402

BUILD = os.path.join(HERE, '_sfx_monitor_build.py')
SFX = os.path.join(PROJ, 'assets', 'sfx')

VARIANTS = [
    ('a', 1.8, 0.32, -19.0, 0.025, 0.16),
    ('b', 2.4, 0.40, -22.0, 0.030, 0.20),
]

PAGES = [(4, None), (5, None), (6, None), (7, None)]

for tag, period, beep, peak, atk, rel in VARIANTS:
    out = os.path.join(SFX, 'monitor_pisk_%s.mp3' % tag)
    print('== вариант %s' % tag.upper())
    subprocess.run([sys.executable or 'python3', BUILD,
                    '--period', str(period), '--beep', str(beep),
                    '--peak', str(peak), '--atk', str(atk), '--rel', str(rel),
                    '--out', out], check=True)

os.makedirs(S.OUT, exist_ok=True)
for tag, *_ in VARIANTS:
    pages = [(p, ('monitor_pisk_%s' % tag) if p == 5 else None) for p, _ in PAGES]
    print('== микс %s (ostatsya #99–#103)' % tag.upper())
    S.build('monitor_scena_%s.mp3' % tag, 'ostatsya', pages,
            'stories_posle_pusto.mp3', 30.0)
