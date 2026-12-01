# -*- coding: utf-8 -*-
"""Живая обложка на трёх экранах: не переливается ли за края (телефон, 16:9, Full HD).

    python3 tools/_stories_cover.py

Своих глаз нет — меряю геометрию блоков и сравниваю с шириной экрана.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'zaryanka', 'tools'))
from _cdp import Browser                            # noqa: E402

BASE = 'https://piroman99.github.io/sveta-stories/vn/index.html'
SHOTS = os.path.join(ROOT, '_shots')

MEASURE = """(() => {
  const pick = s => document.querySelector(s);
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
            h: Math.round(r.height)}; };
  const out = {vw: innerWidth, vh: innerHeight,
               kicker: box(pick('.kicker')), title: box(pick('#tt')),
               ep: box(pick('#tep')), start: box(pick('#start'))};
  let wide = 0;
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width && (r.right > innerWidth + 1 || r.left < -1)) wide++;
  });
  out.overflow = wide;
  const t = pick('#tt');
  out.lines = t ? Math.round(t.getBoundingClientRect().height /
      (parseFloat(getComputedStyle(t).lineHeight) || 1)) : null;
  return out;
})()"""


def main():
    os.makedirs(SHOTS, exist_ok=True)
    sizes = [(390, 844, 'phone'), (1280, 720, 'h720'), (1920, 1080, 'fhd')]
    bad = []
    for w, h, tag in sizes:
        b = Browser(w, h)
        try:
            if tag == 'phone':
                # headless игнорирует --window-size для innerWidth — задаём экран через CDP
                b.send('Emulation.setDeviceMetricsOverride', width=w, height=h,
                       deviceScaleFactor=2, mobile=True)
            b.navigate(BASE, wait=2.5)
            m = b.js(MEASURE)
            print('%-6s окно %4dx%-4d (inner %dx%d)  перелив:%d  kicker w=%-4s  title w=%-4s h=%-3s строк=%s'
                  % (tag, w, h, m['vw'], m['vh'], m['overflow'],
                     m['kicker'] and m['kicker']['w'], m['title'] and m['title']['w'],
                     m['title'] and m['title']['h'], m.get('lines')))
            if m['title'] and (m['title']['x'] < -1
                              or m['title']['x'] + m['title']['w'] > m['vw'] + 1):
                bad.append('%s: заголовок шире экрана (x=%d w=%d, экран %d)'
                           % (tag, m['title']['x'], m['title']['w'], m['vw']))
            b.shot(os.path.join(SHOTS, 'cover_%s.png' % tag))
            if m['overflow']:
                bad.append('%s: %d элементов шире экрана' % (tag, m['overflow']))
        finally:
            b.close()
    print('\nИТОГ:', 'ok' if not bad else 'ПРОБЛЕМЫ')
    for x in bad:
        print('  -', x)
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
