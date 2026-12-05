"""Коммит сборника ТОЛЬКО явными путями (в корне репо лежат рабочие png/webp).

    python3 tools/_commit_paths.py "сообщение" path1 path2 ...
    python3 tools/_commit_paths.py @msg.txt path1 path2 ...
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def run(args):
    env = dict(os.environ)
    env.setdefault('GIT_AUTHOR_NAME', 'Ivan S. Karpoukhin')
    env.setdefault('GIT_AUTHOR_EMAIL', 'piroman99@users.noreply.github.com')
    env['GIT_COMMITTER_NAME'] = env['GIT_AUTHOR_NAME']
    env['GIT_COMMITTER_EMAIL'] = env['GIT_AUTHOR_EMAIL']
    p = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    if out:
        print(out)
    if p.returncode:
        sys.exit('rc=%d: %s' % (p.returncode, ' '.join(args)))
    return p


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    msg = sys.argv[1]
    if msg.startswith('@'):
        with open(os.path.join(ROOT, msg[1:]), encoding='utf-8') as fh:
            msg = fh.read().strip()
    paths = sys.argv[2:]
    for rel in paths:
        if not os.path.exists(os.path.join(ROOT, rel)):
            sys.exit('нет такого пути: %s' % rel)
    run(['git', 'add', '--'] + paths)
    run(['git', 'commit', '-q', '-m', msg])
    run(['git', 'log', '--oneline', '-3'])
    run(['git', 'status', '--short', '--branch'])


if __name__ == '__main__':
    main()
