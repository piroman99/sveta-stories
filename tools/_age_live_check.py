"""Сверка age.js/age.css на Pages с локальными файлами (все три сборки)."""
import hashlib
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/141.0.0.0 Safari/537.36')
BASE = 'https://piroman99.github.io/sveta-stories/'
RELS = ['vn/age.js', 'vn/age.css', 'vn2/age.js', 'vn2/age.css']


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read()


def main():
    bad = 0
    for rel in RELS:
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            print('MISSING local', rel)
            bad += 1
            continue
        loc = hashlib.md5(open(path, 'rb').read()).hexdigest()
        try:
            b = fetch(BASE + rel)
        except Exception as e:  # noqa: BLE001
            print('ERR', rel, e)
            bad += 1
            continue
        live = hashlib.md5(b).hexdigest()
        ok = live == loc
        bad += 0 if ok else 1
        print(('ok   ' if ok else 'FAIL ') + rel, len(b), 'live', live[:8], 'local', loc[:8])
    print('---')
    print('bad =', bad)
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
