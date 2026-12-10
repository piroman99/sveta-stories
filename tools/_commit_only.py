#!/usr/bin/env python3
"""Коммит ТОЛЬКО явных путей (без git add -A).

    python3 tools/_commit_only.py <msg-file> <путь> [путь...]
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

if len(sys.argv) < 3:
    raise SystemExit('usage: _commit_only.py <msg-file> <path>...')

msg_arg = sys.argv[1]
if msg_arg.startswith('@'):
    msg_arg = msg_arg[1:]
msg_path = os.path.join(ROOT, msg_arg)
if not os.path.exists(msg_path):
    raise SystemExit('нет файла сообщения: %s' % msg_arg)
paths = sys.argv[2:]

env = dict(os.environ)
env['GIT_AUTHOR_NAME'] = env['GIT_COMMITTER_NAME'] = 'nanobot'
env['GIT_AUTHOR_EMAIL'] = env['GIT_COMMITTER_EMAIL'] = 'nanobot@ivan-X99.local'


def git(*args, check=True):
    p = subprocess.run(('git',) + args, cwd=ROOT, env=env, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    if out:
        print(out)
    if check and p.returncode:
        raise SystemExit('rc=%d: git %s' % (p.returncode, ' '.join(args)))
    return p.stdout


msg = open(msg_path, encoding='utf-8').read().strip()
git('add', '--', *paths)
staged = git('diff', '--cached', '--name-only').strip()
print('--- staged ---')
print(staged or '(ничего)')
if not staged:
    raise SystemExit('нечего коммитить')
git('commit', '-q', '-F', msg_path)
print('HEAD:', git('log', '--format=%h %s', '-1').strip())
print('status:', git('status', '--short').strip() or '(чисто)')
