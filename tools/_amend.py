#!/usr/bin/env python3
"""Правка сообщения последнего коммита (только текст, дерево не трогается).

    python3 tools/_amend.py .commitmsg.tmp
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

arg = sys.argv[1] if len(sys.argv) > 1 else '.commitmsg.tmp'
if arg.startswith('@'):
    arg = arg[1:]
path = os.path.join(ROOT, arg)
if not os.path.exists(path):
    raise SystemExit('нет файла сообщения: %s' % arg)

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


tree_before = git('rev-parse', 'HEAD^{tree}').strip()
git('commit', '--amend', '-q', '-F', path, '--only', '--allow-empty')
tree_after = git('rev-parse', 'HEAD^{tree}').strip()
print('tree same:', tree_before == tree_after)
print('HEAD:', git('log', '--format=%h %s', '-1').strip())
