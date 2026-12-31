#!/usr/bin/env python3
"""Сборка vn/content.js для сборника «Света. Истории» из assets/script.txt.

    python3 tools/_build.py                                 # история 1 -> vn/
    python3 tools/_build.py assets/script2.txt --out vn2    # история 2 -> vn2/

Читает:
  assets/script.txt   — узлы (# node: id | Название | кадр) и страницы (пустая строка = новая)
  data/frames.json    — ключ кадра = имя файла в _frames/<имя>_0.png
Пишет:
  vn/img/<имя>.webp   — кадры (пересжимаются только если исходник новее)
  vn/content.js       — контент в схеме движка «Зарянки»

Движок (app.js/style.css/index.html) скопирован из novella/sveta (а тот — из
novella/zaryanka/vn2). Правки движка — только по слову Ивана.

Папка сборки (--out) своя на историю: у каждой истории свой content.js, свои
кадры, своя озвучка и свой ключ прогресса (`story` в content.js), поэтому
пересборка второй истории не может затронуть первую. В новую папку движок
(js/css/html/шрифты/лого/qr) копируется из vn/ — правки движка в одном месте.

Кадр, у которого нет исходника `_frames/<имя>_0.png`, но уже лежит готовый
webp в папке сборки (или в vn/ — переиспользование из другой истории),
считается ПЕРЕИСПОЛЬЗОВАННЫМ (0 ₽) и не отбрасывается.
"""
import json
import hashlib
import os
import re
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # novella/sveta_stories
sys.path.insert(0, os.path.dirname(ROOT))         # novella/ — общий модуль версии
import _vn_cache as _cache                        # noqa: E402
import _vn_seo as _seo                            # noqa: E402
# SEO-блок в <head>: папка сборки → имя страницы на сайте (novella/_vn_seo.py).
SEO_KEY = {'vn': 'vyhodnoy', 'vn2': 'ostalas', 'vn3': 'vn3'}
# новогоднее убранство титров (гирлянда + салют) — только у новогодней истории
CR_DECOR = {'vn3': True}
SCRIPT = os.path.join(ROOT, 'assets', 'script.txt')
FRAMES = os.path.join(ROOT, 'data', 'frames.json')
SRC = os.path.join(ROOT, '_frames')
MUSDIR = os.path.join(ROOT, 'assets', 'music')
ANIMDIR = os.path.join(ROOT, 'assets', 'anim')         # живые кадры-лупы (webm/mp4)
VN_HOME = os.path.join(ROOT, 'vn')                    # папка истории 1 (и движка)
OUT = 'vn'                                            # текущая папка сборки
PREVIEW = False                                       # --preview: кадры-заглушки для читки текста
PREVIEW_NAMES = []                                    # какие кадры заменены заглушками
VN = VN_HOME
IMG = os.path.join(VN, 'img')
AUD = os.path.join(VN, 'audio')
VO_PLAN = os.path.join(ROOT, 'data', 'vo_plan.json')
VO_MAN = os.path.join(ROOT, '_vo', 'manifest.json')
VO_MP3 = os.path.join(ROOT, '_vo', 'mp3')
VOAUD = os.path.join(AUD, 'vo')
# Глухо, как через дверь: правка 11 — голоса в коридоре «Свет в конце».
# Фильтр применяется к сегментам узла при сборке, кэш — _vo/mp3_fx/<узел>/.
MUFFLE = {'koridor': 'lowpass=f=3400,volume=-10dB'}
# Голоса врачей за стеной звучат СБОКУ (его вопрос 2026-12-12): в тексте
# «голоса шли сбоку». Моно→стерео, источник справа; закадр остаётся в центре.
# Плюс +4 дБ к приглушённому слою: без этого команды тонут под фильтром.
PAN_ROLE = {('koridor', 'vrach'): 'volume=4dB,pan=stereo|c0=0.35*c0|c1=1.0*c0',
            ('koridor', 'vrach2'): 'volume=4dB,pan=stereo|c0=0.30*c0|c1=1.0*c0',
            ('koridor', 'vrach3'): 'volume=4dB,pan=stereo|c0=0.45*c0|c1=0.9*c0'}
VO_FX = os.path.join(ROOT, '_vo', 'mp3_fx')
FFMPEG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))),
                      '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                      'ffmpeg-linux-x86_64-v7.0.2')
# Тизер сборника: принят Иваном 2026-12-03 («Да, норм, цепляет, вставляй»).
# В репо едет готовый файл (out/ в .gitignore), кнопка «Тизер» живёт по D.avm.
# У каждой папки сборки свой тизер: нет файла — кнопки скрыты (движок прячет их по пустому avm).
TEASERS = {'vn': os.path.join(ROOT, 'out', 'stories_teaser_buden_v3.mp4'),
           # история 2: тизер линии «девушка в темноте» с музыкой тизера
           # (suno v6, stories_teaser_cue_a_0.mp3, окно с 107.0 с), 0 ₽ — собран
           # _px_alive_anon.py. Иван 2026-12-13: «сменим на тот, что с музыкой
           # для тизера» — до него стоял sveta_anon_alive_16x9.mp4 с темой
           # «После — пусто». Карточка 18+ в игру НЕ идёт: шлюз 18+ есть у самой
           # страницы (age.js), внутри файла карточка только для ВК (_c18).
           # v11 (2026-12-29): шестёрка — новый кадр без дворников + тейк Wan I2V
           # nw2 (seed 510111, кадры 24..40), камера стоит, третьего дворника нет.
           'vn2': os.path.join(ROOT, 'out', 'sveta_anon_alive_16x9_cue_a0_v11.mp4'),
           # история 3: тизер v5 (2026-12-27, «идеально»), без карточки 18+ —
           # шлюз есть у самой страницы (age.js), версия _c18 только для ВК.
           # Сборщик workspace/_ng3_teaser_v2.py, план parallax/plan_teaser_ng3_v5.json.
           # v7 (2026-12-29): больше движения — видео-планы Wan I2V в шести кадрах
           # (двор, салон шестёрки, зал, стол, окно, Света одна); план v7.
           # v8 (2026-12-29): в кадре «полночь за столом» стрелка часов шла назад —
           # новый кадр ng06e_stol_polnoch_nw (без часов на стене) и новый тейк
           # Wan I2V по нему; план parallax/plan_teaser_ng3_v8.json.
           # v10 (2026-12-30): последний кадр — переснятый мастер ng08e_kuhnya_utro
           # (европейское лицо мамы Светы) и его тейк Wan I2V (seed 510104);
           # план parallax/plan_teaser_ng3_v10.json.
           'vn3': os.path.join(ROOT, 'out', 'sveta_ng3_teaser10_16x9.mp4')}
TEASER = TEASERS['vn']
# Музыка титров: ключ в D.music + файл из assets/music. У истории 1 титры идут
# под тему сцены (своей темы нет — там один финал и трек тот же, что играет).
CR_MUSIC = {'vn2': 'stories_teaser_cue_a_0.mp3'}
# Эффекты КОДОМ поверх кадра (без генерации, 0 ₽): строка «@fx ключ» в тексте.
# migalki — синий/красный отсвет мигалок по снегу; svet — тёплый свет в конце коридора.
FX_KEYS = ('migalki', 'svet', 'puls', 'vspyshka', 'off')
MEDIA = os.path.join(VN, 'media')

# Название истории 1 — формулировка Ивана 2026-12-01. Две половины: первая в <h1>,
# вторая строкой ниже; на обложке и в титрах читается одним названием.
TITLE = 'Как Света провела выходной'
# <title> вкладки для каждой папки сборки (у историй он свой, см. ensure_engine).
TITLE_TAB = {'vn': 'Как Света провела выходной и что из этого вышло — истории про Свету',
             'vn2': 'Как Света осталась — истории про Свету',
             'vn3': 'Как Света встретила Новый год — истории про Свету'}
EPISODE = 'и что из этого вышло'
BYLINE = 'Москва, 1996'
BYLINES = {'vn': 'Москва, 1996', 'vn2': 'Москва, 1996', 'vn3': 'Москва, 1997'}
# Строка под названием рассказа в титрах и на экране «Конец серии».
# Иван 2026-12-31: «фразу ждите следующих серий убери, серий больше не будет» — пусто везде.
NEXT_LINE = {'vn': '', 'vn2': '', 'vn3': ''}
# Титры — по историям: модели у них разные (у второй добавились elevenlabs-v4
# на голосах, suno v6 на двух темах и sound-effects на звуках сцены).
# Иван 2026-12-13: «устарели титры, там моделей добавилось, надо переделать».
CREDITS = {
    'vn': [
        {'h': 'Над рассказом работали',
         'rows': ['Иван Карпухин · piroman99', 'nanobot 🐈'],
         'notes': ['Сюжет, правки и отбор кадров — Иван; текст, кадры и сборка — nanobot']},
        {'h': 'Помощь',
         'rows': ['Екатерина Сенина · Пётр Паламарчук'],
         'notes': ['Смотрели и давали полезные советы']},
        {'h': 'Кадры, голоса и музыка',
         'rows': ['Иллюстрации|gpt-image-2', 'Голоса|gemini-3.8-flash-tts',
                  'Темы «Выходной» и «Будень»|lyria-3-5'],
         'notes': ['Кадры 16:9 по промптам из data/frames.json; четыре голоса, '
                   'озвучка постранично']},
        {'h': 'Сделано на',
         'rows': ['Движок|«Зарянка» · веб-новелла'],
         'notes': ['Москва, октябрь 1996. Все персонажи вымышлены.']},
        {'h': 'Лицензия',
         'rows': ['MIT'],
         'notes': ['© 2026 Иван Карпухин (Ivan S. Karpoukhin)']},
    ],
    'vn2': [
        {'h': 'Над рассказом работали',
         'rows': ['Иван Карпухин · piroman99', 'nanobot 🐈'],
         'notes': ['Сюжет, правки и отбор кадров — Иван; текст, кадры, голоса и сборка — nanobot']},
        {'h': 'Помощь',
         'rows': ['Екатерина Сенина · Пётр Паламарчук'],
         'notes': ['Смотрели и давали полезные советы']},
        {'h': 'Кадры',
         'rows': ['Иллюстрации|gpt-image-2'],
         'notes': ['Кадры 16:9 по промптам из data/frames.json; без дорисовок и коллажей']},
        {'h': 'Голоса',
         'rows': ['Закадр и герои|gemini-3.8-flash-tts', 'Врачи и медсёстры|elevenlabs-v4-tts'],
         'notes': ['Семнадцать голосов, озвучка постранично']},
        {'h': 'Музыка и звуки',
         'rows': ['«Выходной», «Будень», «После — пусто»|lyria-3-5',
                  '«После — жизнь» и музыка тизера|suno v6',
                  'Звуки сцены|elevenlabs-sound-effects-v3'],
         'notes': ['Пять тем на два финала; выстрелы, осечка, сирена и писк монитора — отдельными файлами']},
        {'h': 'Сделано на',
         'rows': ['Движок|«Зарянка» · веб-новелла'],
         'notes': ['Москва, ноябрь 1996. Все персонажи вымышлены.']},
        {'h': 'Лицензия',
         'rows': ['MIT'],
         'notes': ['© 2026 Иван Карпухин (Ivan S. Karpoukhin)']},
    ],
    # История 3 (новогодняя): свои модели — три зимние темы suno v6, один голос
    # elevenlabs-v4 (врач) и тизер с одним планом Wan 2.2 I2V. Иван 2026-12-31:
    # «Титры бы еще переделать на новогодние».
    'vn3': [
        {'h': 'Над рассказом работали',
         'rows': ['Иван Карпухин · piroman99', 'nanobot 🐈'],
         'notes': ['Сюжет, правки и отбор кадров — Иван; текст, кадры, голоса и сборка — nanobot']},
        {'h': 'Помощь',
         'rows': ['Екатерина Сенина · Пётр Паламарчук'],
         'notes': ['Смотрели и давали полезные советы']},
        {'h': 'Кадры',
         'rows': ['Иллюстрации|gpt-image-2'],
         'notes': ['37 кадров 16:9 по промптам из data/frames.json']},
        {'h': 'Голоса',
         'rows': ['Закадр и герои|gemini-3.8-flash-tts', 'Врач|elevenlabs-v4-tts'],
         'notes': ['236 сегментов, озвучка постранично']},
        {'h': 'Музыка',
         'rows': ['«31 декабря», «Дом», «После»|suno v6'],
         'notes': ['Три темы на одну ночь; «31 декабря» вышла отдельным синглом']},
        {'h': 'Тизер',
         'rows': ['Кадры и 2.5D-атмосфера|ffmpeg', 'Один план|Wan 2.2 I2V'],
         'notes': ['30 секунд, голоса в тизере нет, музыка — «31 декабря»']},
        {'h': 'Сделано на',
         'rows': ['Движок|«Зарянка» · веб-новелла'],
         'notes': ['Москва, декабрь 1997. Все персонажи вымышлены.']},
        {'h': 'Лицензия',
         'rows': ['MIT'],
         'notes': ['© 2026 Иван Карпухин (Ivan S. Karpoukhin)']},
    ],
}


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
    forks = {}          # узел -> [{'t': подпись, 'node': куда}] из строк "# fork: ..."
    meta = {}           # "# end: Конец второй серии" и подобное
    state = {'bg': None, 'music': None, 'fx': None, 'sfx': None, 'sfx_duck': None}

    def flush():
        nonlocal buf
        text = '\n'.join(buf).strip()
        if cur is not None and text:
            cur['pages'].append({'tx': text, 'bg': state['bg'], 'fx': state['fx'],
                                 'music': state['music'], 'sfx': state['sfx'],
                                 'sfx_duck': state['sfx_duck']})
            state['sfx'] = None     # @sfx — ОДИН звук на ОДНУ страницу (не тянется дальше)
            state['sfx_duck'] = None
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
                    state['fx'] = None      # эффект кодом — только на своих страницах
                    state['sfx'] = None     # звук сцены — только на своей странице
                    state['sfx_duck'] = None
                    state['music'] = None   # тема страницы — до следующего @music/узла
                elif body.startswith('music:'):
                    parts = [p.strip() for p in body[len('music:'):].split('|')]
                    if len(parts) != 2:
                        sys.exit('битая строка музыки: %r' % line)
                    music.append((parts[0], parts[1]))
                elif body.startswith('fork:'):
                    # # fork: узел | подпись A | узел A | подпись B | узел B
                    parts = [p.strip() for p in body[len('fork:'):].split('|')]
                    if len(parts) != 5:
                        sys.exit('битая строка развилки: %r' % line)
                    forks[parts[0]] = [{'t': parts[1], 'node': parts[2]},
                                       {'t': parts[3], 'node': parts[4]}]
                elif ':' in body:
                    k, _, v = body.partition(':')
                    if k.strip() in ('end', 'title', 'episode'):
                        meta[k.strip()] = v.strip()
                continue
            if line.strip().startswith('@music '):
                flush()
                key = line.strip()[len('@music '):].strip()
                if cur is None:
                    sys.exit('@music вне узла: %r' % line)
                state['music'] = key   # тема страницы, держится до следующего @music
                if cur['music'] is None:
                    cur['music'] = key  # тема узла = ПЕРВАЯ в узле (для лога и движка)
                continue
            if line.strip().startswith('@bg '):
                flush()
                state['bg'] = line.strip()[4:].strip()
                continue
            if line.strip().startswith('@fx '):
                # эффект КОДОМ поверх кадра (мигалки милиции, свет в конце):
                # @fx migalki | @fx svet. Держится до следующего @fx или до нового узла.
                flush()
                key = line.strip()[4:].strip()
                if key not in FX_KEYS:
                    sys.exit('неизвестный эффект @fx %r (есть: %s)'
                             % (key, ', '.join(FX_KEYS)))
                state['fx'] = key
                continue
            if line.strip().startswith('@sfx '):
                # звук сцены из assets/sfx/<ключ>.mp3 — ОДИН на страницу:
                # @sfx vystrely_dvor. Следующая страница без @sfx его не получит.
                # Второй аргумент — до какой доли глушить музыку (по умолчанию 0.30):
                # @sfx sirena_skoraya 0.72 — тихий фон, музыку почти не трогаем.
                flush()
                parts = line.strip()[len('@sfx '):].split()
                key = parts[0] if parts else ''
                if not key:
                    sys.exit('пустой @sfx: %r' % line)
                if not os.path.exists(os.path.join(ROOT, 'assets', 'sfx', key + '.mp3')):
                    sys.exit('@sfx %r: нет файла assets/sfx/%s.mp3' % (key, key))
                state['sfx'] = key
                state['sfx_duck'] = None
                if len(parts) > 1:
                    try:
                        duck = float(parts[1])
                    except ValueError:
                        sys.exit('@sfx %s: глушение %r не число' % (key, parts[1]))
                    if not 0.0 < duck <= 1.0:
                        sys.exit('@sfx %s: глушение %s вне (0, 1]' % (key, duck))
                    state['sfx_duck'] = duck
                continue
            if not line.strip():
                flush()
                continue
            buf.append(line)
    flush()
    ids = set(nd['id'] for nd in nodes)
    for src, opts in forks.items():
        if src not in ids:
            sys.exit('развилка из узла %r, а такого узла нет' % src)
        for o in opts:
            if o['node'] not in ids:
                sys.exit('развилка ведёт в узел %r, а его нет' % o['node'])
    for nd in nodes:
        if nd['id'] in forks:
            nd['fork'] = forks[nd['id']]
    return nodes, music, meta


def set_out(folder):
    """Переключить папку сборки: 'vn' (история 1) или 'vn2' (история 2).

    У каждой папки свои картинки, своя музыка и СВОЙ план озвучки: ключи
    сегментов — «узел_страница_индекс», а узлы в историях совпадают (`vtornik`),
    поэтому общий data/vo_plan.json озвучку двух историй перепутал бы.
    """
    global OUT, VN, IMG, AUD, VOAUD, MEDIA, TEASER, VO_PLAN, VO_MAN, VO_MP3
    OUT = folder
    VN = os.path.join(ROOT, folder)
    IMG = os.path.join(VN, 'img')
    AUD = os.path.join(VN, 'audio')
    VOAUD = os.path.join(AUD, 'vo')
    MEDIA = os.path.join(VN, 'media')
    TEASER = TEASERS.get(folder)
    if folder == 'vn':
        VO_PLAN = os.path.join(ROOT, 'data', 'vo_plan.json')
        VO_MAN = os.path.join(ROOT, '_vo', 'manifest.json')
        VO_MP3 = os.path.join(ROOT, '_vo', 'mp3')
    else:
        VO_PLAN = os.path.join(ROOT, 'data', 'vo_plan_%s.json' % folder)
        VO_MAN = os.path.join(ROOT, '_vo', 'manifest_%s.json' % folder)
        VO_MP3 = os.path.join(ROOT, '_vo', 'mp3_%s' % folder)


def build_ver(data, body):
    return _cache.build_ver(VN, data, body)


def stamp_index(ver):
    return _cache.stamp_index(VN, ver)


def ensure_engine():
    """В папку не-истории-1 скопировать движок из vn/ (правки живут в одном месте)."""
    if os.path.abspath(VN) == os.path.abspath(VN_HOME):
        return
    files = ['app.js', 'style.css', 'index.html', 'sw.js', 'age.js', 'age.css',
             os.path.join('img', 'logo.png'), os.path.join('img', 'qr_repo.png')]
    fonts = os.path.join(VN_HOME, 'fonts')
    if os.path.isdir(fonts):
        files += [os.path.join('fonts', n) for n in sorted(os.listdir(fonts))]
    copied = 0
    for rel in files:
        src = os.path.join(VN_HOME, rel)
        if not os.path.exists(src):
            continue
        dst = os.path.join(VN, rel)
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(src, 'rb') as fi, open(dst, 'wb') as fo:
            fo.write(fi.read())
        copied += 1
    print('  движок %-19s %s' % ('', ('обновлён, файлов: %d' % copied) if copied
                                 else 'уже свежий'))
    # <title> у каждой истории свой: копия index.html из vn/ принесла бы
    # название первой истории. Возвращаем своё.
    idx = os.path.join(VN, 'index.html')
    want = TITLE_TAB.get(os.path.basename(VN))
    if want and os.path.exists(idx):
        html = open(idx, encoding='utf-8').read()
        fixed = re.sub(r'<title>.*?</title>', '<title>%s</title>' % want, html,
                       count=1, flags=re.S)
        if fixed != html:
            open(idx, 'w', encoding='utf-8').write(fixed)
            print('  движок %-19s <title> возвращён: %s' % ('', want))


def ensure_sfx(key):
    """assets/sfx/<key>.mp3 -> <папка>/audio/sfx/<key>.mp3. Путь для content.js.

    Звуки короткие (20-60 КБ), поэтому копируются целиком и лежат рядом с
    озвучкой; версия файла — общий D.ver, в него входит размер и mtime.
    """
    src = os.path.join(ROOT, 'assets', 'sfx', key + '.mp3')
    if not os.path.exists(src):
        sys.exit('звук %r: нет файла assets/sfx/%s.mp3' % (key, key))
    dst_dir = os.path.join(AUD, 'sfx')
    os.makedirs(dst_dir, exist_ok=True)
    dst = os.path.join(dst_dir, key + '.mp3')
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
        with open(src, 'rb') as fi, open(dst, 'wb') as fo:
            fo.write(fi.read())
    return 'audio/sfx/%s.mp3' % key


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
    if not TEASER or not os.path.exists(TEASER):
        print('  тизер — нет файла out/%s, кнопки скрыты'
              % (os.path.basename(TEASER) if TEASER else '—'))
        return None
    os.makedirs(MEDIA, exist_ok=True)
    dst = os.path.join(MEDIA, 'teaser_v3.mp4')
    if not os.path.exists(dst) or os.path.getmtime(TEASER) > os.path.getmtime(dst):
        with open(TEASER, 'rb') as fi, open(dst, 'wb') as fo:
            fo.write(fi.read())
        print('  тизер %-26s -> %.2f МБ' % (os.path.basename(TEASER),
                                          os.path.getsize(dst) / 1048576.0))
    return 'media/teaser_v3.mp4'


def placeholder_frame(name):
    """Тёмная карточка вместо неснятого кадра (только --preview, 0 ₽)."""
    from PIL import ImageDraw, ImageFont
    im = Image.new('RGB', (1536, 864), (26, 26, 30))
    d = ImageDraw.Draw(im)
    d.rectangle([24, 24, 1511, 839], outline=(70, 70, 78), width=2)
    try:
        big = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 64)
        small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 34)
    except Exception:
        big = small = None
    d.text((80, 380), name, fill=(210, 210, 220), font=big)
    d.text((80, 470), 'кадр ещё не снят', fill=(150, 150, 160), font=small)
    d.text((80, 516), '— предпросмотр текста, не кадр —', fill=(110, 110, 120), font=small)
    return im


def ensure_anim(name):
    """assets/anim/<имя>.webm -> <папка сборки>/img/anim/<имя>.webm.

    Необязательный «живой кадр»: зацикленное видео поверх статичного кадра
    (снег за стеклом, вспышки салюта) — процедурный оверлей, см. workspace
    `_vn3_alive.py`. Есть файл — страница получит `anim`, нет — сборка молчит.
    Возвращает относительный путь 'img/anim/<имя>.webm' или None.
    """
    if not name:
        return None
    src = os.path.join(ANIMDIR, name + '.webm')
    if not os.path.exists(src):
        return None
    dst_dir = os.path.join(IMG, 'anim')
    dst = os.path.join(dst_dir, name + '.webm')
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
        os.makedirs(dst_dir, exist_ok=True)
        with open(src, 'rb') as fi, open(dst, 'wb') as fo:
            fo.write(fi.read())
        print('  луп   %-24s %d КБ' % (name, os.path.getsize(dst) // 1024))
    # запасной .mp4 рядом — для Safari без VP9 (движок переключается на него)
    src4 = os.path.join(ANIMDIR, name + '.mp4')
    if os.path.exists(src4):
        dst4 = os.path.join(dst_dir, name + '.mp4')
        if not os.path.exists(dst4) or os.path.getmtime(src4) > os.path.getmtime(dst4):
            os.makedirs(dst_dir, exist_ok=True)
            with open(src4, 'rb') as fi, open(dst4, 'wb') as fo:
                fo.write(fi.read())
    return 'img/anim/%s.webm' % name


def ensure_frame(name, frames):
    """_frames/<name>_0.png -> vn/img/<name>.webp.

    Возвращает имя webp без расширения или None, если кадра ещё нет ни в каком
    виде (узел тогда не попадает в сборку). Готовый webp без исходника —
    переиспользованный кадр из «Обычного дня Светы», он остаётся как есть.
    """
    if name not in frames and not PREVIEW:
        sys.exit('кадра %s нет в data/frames.json' % name)
    src = os.path.join(SRC, '%s_0.png' % name)
    dst = os.path.join(IMG, name + '.webp')
    home = os.path.join(VN_HOME, 'img', name + '.webp')
    if not os.path.exists(src):
        if os.path.exists(dst):
            print('  кадр %-24s переиспользован (готовый webp, 0 ₽)' % name)
            return name
        if (os.path.abspath(dst) != os.path.abspath(home) and os.path.exists(home)):
            os.makedirs(IMG, exist_ok=True)
            with open(home, 'rb') as fi, open(dst, 'wb') as fo:
                fo.write(fi.read())
            print('  кадр %-24s переиспользован из vn/ (0 ₽)' % name)
            return name
        if PREVIEW:
            os.makedirs(IMG, exist_ok=True)
            placeholder_frame(name).save(dst, 'WEBP', quality=88, method=4)
            PREVIEW_NAMES.append(name)
            print('  кадр %-24s ЗАГЛУШКА (предпросмотр текста)' % name)
            return name
        return None
    if not os.path.exists(dst) or os.path.getmtime(src) > os.path.getmtime(dst):
        im = Image.open(src).convert('RGB')
        im.save(dst, 'WEBP', quality=90, method=5)
        print('  кадр %-24s %dx%d -> %.0f КБ' % (name, im.width, im.height,
                                                 os.path.getsize(dst) / 1024))
    return name


def _md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _muffled(src, node, chain):
    """Тот же файл, прогнанный через фильтр узла; кэш по размеру и mtime исходника.

    Без кэша сборка перекодировала бы один и тот же сегмент каждый раз
    и не могла бы сравнить результат с исходником по md5.
    """
    d = os.path.join(VO_FX, node)
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, os.path.basename(src))
    stamp = dst + '.src'
    sig = '%d:%d:%s' % (os.path.getsize(src), int(os.path.getmtime(src)), chain)
    if os.path.exists(dst) and os.path.exists(stamp):
        if open(stamp, encoding='utf-8').read().strip() == sig:
            return dst
    r = subprocess.run([FFMPEG, '-y', '-i', src, '-af', chain,
                        '-ar', '44100', '-ac', '2' if 'pan=' in chain else '1',
                        '-b:a', '96k', dst],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('ffmpeg (muffle): ' + r.stderr[-300:])
    with open(stamp, 'w', encoding='utf-8') as fh:
        fh.write(sig)
    return dst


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
            chain = []
            if rec['node'] in MUFFLE:
                chain.append(MUFFLE[rec['node']])
            pan = PAN_ROLE.get((rec['node'], seg['role']))
            if pan:
                chain.append(pan)
            if chain and os.path.exists(src):
                src = _muffled(src, rec['node'], ','.join(chain))
            if os.path.exists(src):
                # Сравнивать по содержимому, а не по mtime: mtimе-проверка
                # пропускала подмену файла старой раскладкой (2026-12-05,
                # «Кино» играло озвучку «Кассы»), потому что dst был новее src.
                same = (os.path.exists(dst)
                        and os.path.getsize(dst) == os.path.getsize(src)
                        and _md5(dst) == _md5(src))
                if not same:
                    with open(src, 'rb') as fi, open(dst, 'wb') as fo:
                        fo.write(fi.read())
                    if os.path.exists(dst):
                        print('  mp3 %-18s перезаписан по содержимому' % key)
            elif not os.path.exists(dst):
                ok = False
                missing += 1
                break
            vo.append('audio/vo/%s.mp3' % key)
            who.append(seg['role'])
            # в подпись идёт и фактический md5 файла: sha из манифеста не менялся,
            # когда в сборке лежал чужой mp3, и voVer не сбрасывал кэш браузера.
            sig.append('%s:%s:%s' % (key, m.get('sha', ''), _md5(dst)[:8]))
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
    # Первый позиционный аргумент — другой текст (история 2: assets/script2.txt),
    # --out vn2 — другая папка сборки (свой content.js, кадры, озвучка, прогресс).
    script = SCRIPT
    args = list(sys.argv[1:])
    out = None
    global PREVIEW
    if '--preview' in args:
        args.remove('--preview')
        PREVIEW = True
    if '--out' in args:
        i = args.index('--out')
        if i + 1 >= len(args):
            sys.exit('--out без имени папки')
        out = args[i + 1].strip('/')
        del args[i:i + 2]
    if args:
        script = args[0] if os.path.isabs(args[0]) else os.path.join(ROOT, args[0])
    if out and out != OUT:
        set_out(out)
    ensure_engine()
    os.makedirs(IMG, exist_ok=True)
    nodes, music, meta = parse_script(script)
    if not nodes:
        sys.exit('в script.txt нет ни одного узла')
    frames = json.load(open(FRAMES, encoding='utf-8'))

    music_map = {}
    for key, fname in music:
        rel = ensure_music(key, fname)
        if rel:
            music_map[key] = rel
    music_key = list(music_map)[0] if music_map else None
    # Музыка титров — после выбора темы по умолчанию, чтобы не стать ею
    cr_music = ''
    if CR_MUSIC.get(OUT):
        rel = ensure_music('cr', CR_MUSIC[OUT])
        if rel:
            music_map['cr'] = rel
            cr_music = 'cr'
    vo, vo_ver = ensure_vo()
    teaser = ensure_teaser()

    out_nodes = []
    total = 0
    skipped = []
    chapters = []
    # финалы развилки в оглавление НЕ идут: выбор делает читатель, а не список глав
    targets = set(o['node'] for nd in nodes for o in nd.get('fork', []))
    for nd in nodes:
        bg = ensure_frame(nd['bg'], frames)
        if bg is None:
            skipped.append(nd)
            continue
        pages = []
        prev_music = nd.get('music') or music_key   # тема, действующая на предыдущей стр.
        for pi, page in enumerate(nd['pages']):
            out = {'tx': page['tx']}
            if page.get('fx'):
                out['fx'] = page['fx']
            pm = page.get('music')
            if pm:
                if pm not in music_map:
                    sys.exit('страница %s/%d: темы %r нет среди # music: (%s)'
                             % (nd['id'], pi + 1, pm, ', '.join(music_map) or 'нет'))
            else:
                pm = prev_music
            if pm != prev_music:
                out['music'] = pm   # только точка СМЕНЫ темы внутри узла
                prev_music = pm
            if page.get('sfx'):
                out['sfx'] = ensure_sfx(page['sfx'])
                if page.get('sfx_duck') is not None:
                    out['sfxDuck'] = round(float(page['sfx_duck']), 3)
            if page['bg']:
                pbg = ensure_frame(page['bg'], frames)
                if pbg is None:
                    sys.exit('кадр страницы %s не снят' % page['bg'])
                out['bg'] = 'img/%s.webp' % pbg
            # живой кадр: луп есть — играет поверх статичного кадра
            anim = ensure_anim(page['bg'] or nd['bg'])
            if anim:
                out['anim'] = anim
            v = vo.get((nd['id'], pi))
            if v:
                out['vo'], out['vwho'] = v
            pages.append(out)
        total += len(pages)
        nd_key = nd.get('music') or music_key
        if nd_key and nd_key not in music_map:
            sys.exit('узел %s: темы %r нет среди # music: (%s)'
                     % (nd['id'], nd_key, ', '.join(music_map) or 'нет'))
        rec = {'id': nd['id'], 't': 'scene', 'label': nd['label'],
               'music': nd_key,
               'bg': 'img/%s.webp' % bg, 'pages': pages}
        if nd.get('fork'):
            rec['fork'] = nd['fork']
            print('  развилка    %-20s %s' % (nd['id'], ' / '.join(
                '%s -> %s' % (o['t'], o['node']) for o in nd['fork'])))
        out_nodes.append(rec)
        if nd['id'] not in targets:
            chapters.append({'t': nd['label'], 'items': [[nd['id'], '']]})

    data = {
        'title': meta.get('title') or TITLE,
        'story': 'stories' if OUT == 'vn' else 'stories_' + OUT,
        'episode': meta.get('episode', EPISODE),
        'endKicker': meta.get('end', ''),
        'byline': BYLINES.get(OUT, BYLINE),
        'credits': CREDITS.get(OUT, CREDITS['vn']),
        'nextLine': NEXT_LINE.get(OUT, ''),
        'crDecor': CR_DECOR.get(OUT, False),
        'crMusic': cr_music,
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
    ver = build_ver(data, body)
    data['ver'] = ver
    body = json.dumps(data, ensure_ascii=False, indent=1)
    with open(os.path.join(VN, 'content.js'), 'w', encoding='utf-8') as fh:
        fh.write('// Сгенерировано tools/_build.py — не править вручную.\n')
        fh.write('window.VN = ')
        fh.write(body)
        fh.write(';\n')
    stamp_index(ver)
    seo = SEO_KEY.get(os.path.basename(VN))
    if seo:
        _seo.apply(VN, seo)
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
    if PREVIEW_NAMES:
        print('ЗАГЛУШКИ вместо кадров (это НЕ сборка, только читка текста): %s'
              % ', '.join(sorted(set(PREVIEW_NAMES))))


if __name__ == '__main__':
    main()
