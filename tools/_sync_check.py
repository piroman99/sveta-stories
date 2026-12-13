# -*- coding: utf-8 -*-
"""Опубликованные сборки == текст? Пересобираем на месте и смотрим git diff.

  python3 tools/_sync_check.py

Сборщик привязан к именам папок ('vn' / 'vn2') — у каждой свой план озвучки,
поэтому временную папку он не принимает. Проверка честнее и проще: собрать
в боевую папку и посмотреть, изменились ли файлы. Пустой diff = сборка
в репо соответствует assets/script*.txt.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
PY = sys.executable or 'python3'


def run(cmd):
    p = subprocess.run(cmd, cwd=PROJ, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def git(*args):
    return run(['git'] + list(args))[1]


def main():
    ok = True
    for script, live in (('assets/script.txt', 'vn'), ('assets/script2.txt', 'vn2')):
        rc, out, err = run([PY, os.path.join(HERE, '_build.py'), script, '--out', live])
        if rc != 0:
            print('== %s: СБОРКА УПАЛА' % script)
            print((out + err)[-1200:])
            ok = False
            continue
        pages = [l.strip() for l in out.split('\n') if 'ИТОГО' in l or ' стр. ' in l]
        print('== %s -> %s/' % (script, live))
        for l in pages[-8:]:
            print('  ', l)
        diff = git('status', '--porcelain', '--', live).strip()
        if diff:
            print('   РАСХОЖДЕНИЕ с репо:')
            for l in diff.split('\n'):
                print('    ', l)
            ok = False
        else:
            print('   в репо то же самое (git diff пуст)')
    print('ИТОГ:', 'ok' if ok else 'есть расхождения')


if __name__ == '__main__':
    main()
