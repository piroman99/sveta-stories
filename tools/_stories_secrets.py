# -*- coding: utf-8 -*-
"""Проверка публичного репо на утечки: ключи, домашние пути, приватные файлы.

    python3 tools/_stories_secrets.py

Смотрит ТОЛЬКО отслеживаемые git файлы (то, что реально видно на GitHub).
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PATTERNS = [
    (r"/home/ivan", "путь к домашнему каталогу Ивана"),
    (r"/home/nanobot", "путь к моему каталогу"),
    (r"\.pv_key", "файл ключа PlusVibe"),
    (r"PLUSVIBE_API_KEY", "переменная с ключом"),
    (r"BEGIN OPENSSH", "приватный ключ"),
    (r"ssh-(rsa|ed25519)\s+AAAA", "публичный ключ"),
    (r"\bapi[_-]?key\b\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}", "похоже на API-ключ"),
    (r"\bsk-[A-Za-z0-9]{20,}", "похоже на токен sk-…"),
    (r"password\s*[:=]\s*\S+", "похоже на пароль"),
]


def main():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                           text=True).stdout.split()
    hits = []
    for rel in files:
        p = os.path.join(ROOT, rel)
        try:
            if os.path.getsize(p) > 4 * 1024 * 1024:
                continue
            txt = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for pat, why in PATTERNS:
            for m in re.finditer(pat, txt):
                line = txt[:m.start()].count("\n") + 1
                hits.append((rel, line, why, txt.splitlines()[line - 1][:110]))
    print("отслеживаемых файлов: %d" % len(files))
    for rel, line, why, ctx in hits:
        print("  %s:%d  %s\n      %s" % (rel, line, why, ctx.strip()))
    if not hits:
        print("подозрительных строк нет")
    return 0 if not hits else 1


if __name__ == "__main__":
    sys.exit(main())
