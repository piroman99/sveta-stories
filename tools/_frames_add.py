#!/usr/bin/env python3
"""Добавляет промпты новых кадров в data/frames.json (порядок ключей сохраняется).

    python3 tools/_frames_add.py <файл_с_промптами.json>
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / 'data' / 'frames.json'


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data' / '_new_frames.json'
    new = json.loads(src.read_text(encoding='utf-8'))
    data = json.loads(FRAMES.read_text(encoding='utf-8'))
    added = []
    for k, v in new.items():
        v.setdefault('aspect_ratio', '16:9')
        v.setdefault('resolution', '1K')
        if k in data:
            print('  обновлён:', k)
        else:
            print('  добавлен:', k, '-', len(v['ru']), 'знаков')
            added.append(k)
        data[k] = v
    FRAMES.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('всего кадров в frames.json:', len(data), '| новых:', len(added))


if __name__ == '__main__':
    main()
