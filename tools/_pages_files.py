#!/usr/bin/env python3
"""Побайтовая сверка произвольных файлов живого Pages с локальными.

    python3 tools/_pages_files.py --wait 300 vn/content.js vn/app.js ...
"""
import hashlib
import os
import sys
import time
import urllib.request

BASE = 'https://piroman99.github.io/sveta-stories/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

args = [a for a in sys.argv[1:] if not a.startswith('--') and not a.isdigit()]
wait = 0
if '--wait' in sys.argv:
    wait = int(sys.argv[sys.argv.index('--wait') + 1])


def md5(b):
    return hashlib.md5(b).hexdigest()


def local(rel):
    with open(os.path.join(ROOT, rel), 'rb') as f:
        return f.read()


def remote(rel):
    req = urllib.request.Request(BASE + rel, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


t0 = time.time()
while True:
    bad = []
    for rel in args:
        lb = local(rel)
        try:
            rb = remote(rel)
        except Exception as e:
            bad.append('%s: %s' % (rel, e))
            continue
        if md5(lb) != md5(rb):
            bad.append('%s: %d vs %d Б' % (rel, len(lb), len(rb)))
    if not bad:
        print('ok: %d файлов совпали побайтово за %d с' % (len(args), time.time() - t0))
        break
    if time.time() - t0 > wait:
        print('НЕ совпали (%d):' % len(bad))
        for b in bad:
            print('  ' + b)
        sys.exit(1)
    print('ждём Pages: %d из %d не совпали' % (len(bad), len(args)))
    time.sleep(20)
