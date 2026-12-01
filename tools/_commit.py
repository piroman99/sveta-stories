#!/usr/bin/env python3
"""Коммит всего дерева сборника с сообщением из файла @.commitmsg.tmp.

    python3 tools/_commit.py            # берёт @.commitmsg.tmp
    python3 tools/_commit.py msg.txt    # или указанный файл

Кириллицу в командной строке гвард режет, поэтому сообщение живёт в файле.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MSG = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else '@.commitmsg.tmp')

env = dict(os.environ)
env['GIT_AUTHOR_NAME'] = env['GIT_COMMITTER_NAME'] = 'nanobot'
env['GIT_AUTHOR_EMAIL'] = env['GIT_COMMITTER_EMAIL'] = 'nanobot@ivan-X99.local'


def git(*args):
    p = subprocess.run(('git',) + args, cwd=ROOT, env=env, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    if out:
        print(out)
    if p.returncode:
        raise SystemExit('rc=%d: git %s' % (p.returncode, ' '.join(args)))
    return p.stdout


msg = open(MSG, encoding='utf-8').read().strip()
git('add', '-A')
git('commit', '-q', '-F', MSG)
print('HEAD:', git('log', '--format=%h %s', '-1').strip())
print('status:', git('status', '--short').strip() or '(чисто)')
