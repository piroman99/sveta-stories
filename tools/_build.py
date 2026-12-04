#!/usr/bin/env python3
"""Сборка vn/content.js для сборника «Света. Истории» из assets/script.txt.

    python3 tools/_build.py

Читает:
  assets/script.txt   — узлы (# node: id | Название | кадр) и страницы (пустая строка = новая)
  data/frames.json    — ключ кадра = имя файла в _frames/<имя>_0.png
Пишет:
  vn/img/<имя>.webp   — кадры (пересжимаются только если исходник новее)
  vn/content.js       — контент в схеме движка «Зарянки»

Движок (app.js/style.css/index.html) скопирован из novella/sveta (а тот — из
novella/zaryanka/vn2). Правки движка — только по слову Ивана.

Кадр, у которого нет исходника `_frames/<имя>_0.png`, но уже лежит готовый
`vn/img/<имя>.webp`, считается ПЕРЕИСПОЛЬЗОВАННЫМ (0 ₽) и не отбрасывается.
"""
import json
import hashlib
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # novella/sveta_stories
SCRIPT = os.path.join(ROOT, 'assets', 'script.txt')
FRAMES = os.path.join(ROOT, 'data', 'frames.json')
SRC = os.path.join(ROOT, '_frames')
MUSDIR = os.path.join(ROOT, 'assets', 'music')
VN = os.path.join(ROOT, 'vn')
IMG = os.path.join(VN, 'img')
AUD = os.path.join(VN, 'audio')
VO_PLAN = os.path.join(ROOT, 'data', 'vo_plan.json')
VO_MAN = os.path.join(ROOT, '_vo', 'manifest.json')
VO_MP3 = os.path.join(ROOT, '_vo', 'mp3')
VOAUD = os.path.join(AUD, 'vo')
# Тизер сборника: принят Иваном 2026-12-03 («Да, норм, цепляет, вставляй»).
# В репо едет готовый файл (out/ в .gitignore), кнопка «Тизер» живёт по D.avm.
TEASER = os.path.join(ROOT, 'out', 'stories_teaser_buden_v3.mp4')
MEDIA = os.path.join(VN, 'media')

# Название истории 1 — формулировка Ивана 2026-12-01. Две половины: первая в <h1>,
# вторая строкой ниже; на обложке и в титрах читается одним названием.
TITLE = 'Как Света провела выходной'
EPISODE = 'и что из этого вышло'
BYLINE = 'Москва, 1996'
CREDITS = [
    {'h': 'Над рассказом работали',
     'rows': ['Иван Карпухин · piroman99', 'nanobot 🐈'],
     'notes': ['Сюжет, правки и отбор кадров — Иван; текст, кадры и сборка — nanobot']},
    {'h': 'Кадры и музыка',
     'rows': ['Иллюстрации|gpt-image-2', 'Тема|lyria-3-5'],
     'notes': ['Кадры 16:9 по промптам из data/frames.json; две темы — выходной и будень']},
    {'h': 'Сделано на',
     'rows': ['Движок|«Зарянка» · веб-новелла'],
     'notes': ['Москва, октябрь 1996. Все персонажи вымышлены.']},
    {'h': 'Лицензия',
     'rows': ['MIT'],
     'notes': ['© 2026 Иван Карпухин (Ivan S. Karpoukhin)']},
]


def repo_url():
    """Ссылка на репо — из git remote, не по памяти."""
    import subprocess
    try:
        out = subprocess.run(['git', '-C', ROOT, 'remote', 'get-url', 'origin'],
                             capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        return ''
    if out.startswith('git@github.com:'):
        out = 'https://github.com/' + out[len('git@github.com:'):]
    return out[:-4] if out.endswith('.git') else out


def parse_script(path):
    nodes = []
    cur = None
    buf = []
    music = []          # [(ключ, файл)] из строк "# music: ключ | файл.mp3"
    state = {'bg': None, 'music': None}

    def flush():
        nonlocal buf
        text = '\n'.join(buf).strip()
        if cur is not None and text:
            cur['pages'].append({'tx': text, 'bg': state['bg']})
        buf = []

    with open(path, encoding='utf-8') as fh:
        for raw in fh:
            line = raw.rstrip('\n')
            if line.startswith('#'):
                body = line.lstrip('#').strip()
                if body.startswith('node:'):
                    flush()
                    parts = [p.strip() for p in body[len('node:'):].split('|')]
                    if len(parts) != 3:
                        sys.exit('битая строка узла: %r' % line)
                    cur = {'id': parts[0], 'label': parts[1], 'bg': parts[2],
                           'music': None, 'pages': []}
                    nodes.append(cur)
                    state['bg'] = None      # @bg живёт до следующего @bg, но не через узел
                elif body.startswith('music:'):
                    parts = [p.strip() for p in body[len('music:'):].split('|')]
                    if len(parts) != 2:
                        sys.exit('битая строка музыки: %r' % line)
                    music.append((parts[0], parts[1]))
                continue
            if line.strip().startswith('@music '):
                flush()
                key = line.strip()[len('@music '):].strip()
                if cur is None:
                    sys.exit('@music вне узла: %r' % line)
                cur['music'] = key     # тема узла, действует до конца узла
                continue
            if line.strip().startswith('@bg '):
                flush()
                state['bg'] = line.strip()[4:].strip()
                continue
            if not line.strip():
                flush()
                continue
            buf.append(line)
    flush()
    return nodes, music


def ensure_music(key, fname):
    """assets/music/<fname> -> vn/audio/<fname>. Путь для content.js или None."""
    src = os.path.join(MUSDIR, fname)
    if not os.path.exists(src):
        print('  музыка %-20s нет файла assets/music/%s — пропускаю' % (key, fname))
        return None
    os.makedirs(AUD, exist_ok=True)
    dst = os.path.join(AUD, fname)
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
        with open(src, 'rb') as fi, open(dst, 'wb') as fo:
            fo.write(fi.read())
        print('  музыка %-20s %s -> %.2f МБ' % (key, fname, os.path.getsize(dst) / 1048576.0))
    return 'audio/%s' % fname


def ensure_teaser():
    """out/stories_teaser_buden_v3.mp4 -> vn/media/teaser_v3.mp4.

    Возвращает путь для content.js (D.avm) или None, если файла нет — тогда
    кнопки «▶ Тизер» скрыты (движок сам прячет их по пустому avm).
    """
    if not os.path.exists(TEASER):
        print('  тизер — нет файла out/%s, кнопки скрыты' % os.path.basename(TEASER))
        return None
    os.makedirs(MEDIA, exist_ok=True)
    dst = os.path.join(MEDIA, 'teaser_v3.mp4')
    if not os.path.exists(dst) or os.path.getmtime(TEASER) > os.path.getmtime(dst):
        with open(TEASER, 'rb') as fi, open(dst, 'wb') as fo:
            fo.write(fi.read())
        print('  тизер %-26s -> %.2f МБ' % (os.path.basename(TEASER),
                                          os.path.getsize(dst) / 1048576.0))
    return 'media/teaser_v3.mp4'


def ensure_frame(name, frames):
    """_frames/<name>_0.png -> vn/img/<name>.webp.

    Возвращает имя webp без расширения или None, если кадра ещё нет ни в каком
    виде (узел тогда не попадает в сборку). Готовый webp без исходника —
    переиспользованный кадр из «Обычного дня Светы», он остаётся как есть.
    """
    if name not in frames:
        sys.exit('кадра %s нет в data/frames.json' % name)
    src = os.path.join(SRC, '%s_0.png' % name)
    dst = os.path.join(IMG, name + '.webp')
    if not os.path.exists(src):
        if os.path.exists(dst):
            print('  кадр %-24s переиспользован (готовый webp, 0 ₽)' % name)
            return name
        return None
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
        im = Image.open(src).convert('RGB')
        im.save(dst, 'WEBP', quality=90, method=5)
        print('  кадр %-24s %dx%d -> %.0f КБ' % (name, im.width, im.height,
                                                 os.path.getsize(dst) / 1024))
    return name


def ensure_vo():
    """data/vo_plan.json + _vo/manifest.json + _vo/mp3 -> {(узел, стр): (vo, vwho)}.

    Озвучка не обязательна: пока плана нет — страницы просто без голоса.
    """
    if not (os.path.exists(VO_PLAN) and os.path.exists(VO_MAN)):
        return {}, 0
    plan = json.load(open(VO_PLAN, encoding='utf-8'))
    man = json.load(open(VO_MAN, encoding='utf-8'))
    os.makedirs(VOAUD, exist_ok=True)
    out = {}
    sigs = {}
    missing = 0
    for rec in plan['pages']:
        vo, who, ok = [], [], True
        sig = []
        for k, seg in enumerate(rec['segs']):
            key = '%s_%02d_%d' % (rec['node'], rec['p'], k)
            m = man.get(key)
            if not m:
                ok = False
                missing += 1
                break
            dst = os.path.join(VOAUD, key + '.mp3')
            src = os.path.join(VO_MP3, os.path.splitext(m['file'])[0] + '.mp3')
            if os.path.exists(src):
                if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
                    with open(src, 'rb') as fi, open(dst, 'wb') as fo:
                        fo.write(fi.read())
            elif not os.path.exists(dst):
                ok = False
                missing += 1
                break
            vo.append('audio/vo/%s.mp3' % key)
            who.append(seg['role'])
            sig.append('%s:%s' % (key, m.get('sha', '')))
        if not ok:
            continue
        out[(rec['node'], rec['p'])] = (vo[0] if len(vo) == 1 else vo,
                                        who[0] if len(who) == 1 else who)
        sigs[(rec['node'], rec['p'])] = ','.join(sig)
    # voVer = кеш-бастинг URL аудио: в хеш идёт sha сегмента, иначе после
    # переозвучки имя файла то же и браузер играет старый mp3 (баг 2026-12-01).
    ver = 0
    if sigs:
        h = hashlib.md5()
        for k in sorted(sigs):
            h.update(('%s|%s' % (k, sigs[k])).encode('utf-8'))
        ver = int(h.hexdigest()[:8], 16)
    print('  озвучка %-20s страниц %d из %d%s'
          % ('', len(out), len(plan['pages']),
             ', не хватает сегментов: %d' % missing if missing else ''))
    return out, ver


def main():
    os.makedirs(IMG, exist_ok=True)
    nodes, music = parse_script(SCRIPT)
    if not nodes:
        sys.exit('в script.txt нет ни одного узла')
    frames = json.load(open(FRAMES, encoding='utf-8'))

    music_map = {}
    for key, fname in music:
        rel = ensure_music(key, fname)
        if rel:
            music_map[key] = rel
    music_key = list(music_map)[0] if music_map else None
    vo, vo_ver = ensure_vo()
    teaser = ensure_teaser()

    out_nodes = []
    total = 0
    skipped = []
    chapters = []
    for nd in nodes:
        bg = ensure_frame(nd['bg'], frames)
        if bg is None:
            skipped.append(nd)
            continue
        pages = []
        for pi, page in enumerate(nd['pages']):
            out = {'tx': page['tx']}
            if page['bg']:
                pbg = ensure_frame(page['bg'], frames)
                if pbg is None:
                    sys.exit('кадр страницы %s не снят' % page['bg'])
                out['bg'] = 'img/%s.webp' % pbg
            v = vo.get((nd['id'], pi))
            if v:
                out['vo'], out['vwho'] = v
            pages.append(out)
        total += len(pages)
        nd_key = nd.get('music') or music_key
        if nd_key and nd_key not in music_map:
            sys.exit('узел %s: темы %r нет среди # music: (%s)'
                     % (nd['id'], nd_key, ', '.join(music_map) or 'нет'))
        out_nodes.append({'id': nd['id'], 't': 'scene', 'label': nd['label'],
                          'music': nd_key,
                          'bg': 'img/%s.webp' % bg, 'pages': pages})
        chapters.append({'t': nd['label'], 'items': [[nd['id'], '']]})

    data = {
        'title': TITLE,
        'story': 'stories',
        'episode': EPISODE,
        'byline': BYLINE,
        'credits': CREDITS,
        'voVer': vo_ver,
        'avm': teaser or '',
        'music': music_map,
        'chars': {},
        'chapters': chapters,
        'nodes': out_nodes,
        'qr': 'img/qr_repo.png' if os.path.exists(os.path.join(IMG, 'qr_repo.png')) else '',
        'qrUrl': repo_url(),
        'qrNote': 'Исходники рассказа — по коду',
    }
    body = json.dumps(data, ensure_ascii=False, indent=1)
    with open(os.path.join(VN, 'content.js'), 'w', encoding='utf-8') as fh:
        fh.write('// Сгенерировано tools/_build.py — не править вручную.\n')
        fh.write('window.VN = ')
        fh.write(body)
        fh.write(';\n')
    print('content.js -> %d узлов / %d страниц' % (len(out_nodes), total))
    if music_map:
        print('  музыка: default %s (%s)' % (music_key, ', '.join(music_map.values())))
        for nd in out_nodes:
            if nd['music'] != music_key:
                print('    узел %-11s тема %s' % (nd['id'], nd['music'] or '—'))
    for nd in out_nodes:
        print('  %-10s %-12s %2d стр.  %s' % (nd['id'], nd['label'], len(nd['pages']), nd['bg']))
    if skipped:
        print('отложено (кадр не снят): %s' % ', '.join(
            '%s (%d стр.)' % (s['id'], len(s['pages'])) for s in skipped))


if __name__ == '__main__':
    main()
