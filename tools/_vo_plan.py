#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""План озвучки «Светы. Историй»: кто читает каждую страницу.

    python3 tools/_vo_pages.py     # свежий data/vo_pages.json из script.txt
    python3 tools/_vo_plan.py      # -> data/vo_plan.json

Правила:
  - закадр (narr) читает всё, кроме прямой речи в «ёлочках»;
  - какая реплика кому принадлежит — карта QUOTERS: «узел:страница» → список ролей
    СТРОГО по порядку реплик на странице (порядок проверять по выводу `_vo_pages.py`);
  - роль `narr` в карте = это не речь, а название/цитата («Наутилус», «Маяк»);
  - авторская вставка внутри реплики («— сказал он наконец.») уходит закадру.

Выход: data/vo_plan.json
  {"voices": {роль: {voice, style}}, "pages": [{node, p, segs: [{role, text}]}]}
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGES = os.path.join(ROOT, 'data', 'vo_pages.json')
OUT = os.path.join(ROOT, 'data', 'vo_plan.json')

# ------------------------------------------------------------------ голоса
# Каст — тот же, что в «Обычном дне Светы»: закадр Iapetus (выбор Ивана
# 2026-11-29, «Iapetus как то убедительнее»), Света Despina, мама Gacrux,
# Костя Charon (решение по «Историям»). Аркадий (Alnilam) в истории 1 молчит.
VOICES = {
    'narr': {
        'voice': 'Iapetus',
        'style': ('Мужской закадровый голос, аудиокнига: спокойно, не спеша, негромко, '
                  'с лёгкой усмешкой, без пафоса, без дикторской торжественности, без '
                  'театральности. Чёткая дикция, живые паузы между фразами, будто '
                  'рассказывает своему.'),
    },
    'sveta': {
        'voice': 'Despina',
        'style': ('Молодой женский голос, девушка восемнадцати лет, первый курс. Говорит '
                  'негромко, коротко, иногда будто не договаривая. Без кокетства, без '
                  'капризов, без детскости.'),
    },
    'kostya': {
        'voice': 'Charon',
        'style': ('Мужской голос, парень девятнадцати лет из рабочей семьи. Говорит тихо, '
                  'короткими фразами, с паузами, будто подбирает слова; в нём есть '
                  'сдержанное достоинство и многое не сказано. Без нытья, без жалобы в '
                  'голосе, без мальчишеской бойкости.'),
    },
    'mama': {
        'voice': 'Gacrux',
        'style': ('Женский голос женщины лет сорока пяти. Говорит ровно, негромко, сухо '
                  'и устало, без нежности и без злости. Спокойная уверенность человека, '
                  'привыкшего, что его слушаются.'),
    },
}

# --------------------------------------------- кто говорит: роли по порядку
# Список на страницу = роли всех реплик этой страницы ПО ПОРЯДКУ.
QUOTERS = {
    'utro:2': ['narr', 'narr'],                                  # названия кассет
    'utro:3': ['narr'],                                          # «шестёрка»
    'utro:4': ['narr', 'mama', 'sveta', 'mama', 'narr'],          # «Маяк», мама, Света…
    'vyhodnoy:0': ['narr'],                                      # «Макдональдс» (шестёрка)
    'vyhodnoy:1': ['narr'],                                      # «Макдональдс» (кинотеатр)
    'vyhodnoy:2': ['sveta', 'kostya'],                            # «Давай я» — «У меня есть»
    'vtornik:3': ['narr'],                                        # марка «мерседес»
    'vtornik:7': ['narr'],                                        # «мерседес» второй раз
    'skameyka:1': ['sveta', 'kostya'],                            # «Ты чего?» — «Ничего. Просто»
    'skameyka:2': ['kostya', 'sveta'],                            # «Это «мерседес»?» — «Не знаю. Чёрный»
    'skameyka:3': ['kostya', 'sveta', 'kostya', 'sveta'],         # «Кто он?» … «И ничего»
    'skameyka:4': ['kostya', 'sveta'],                            # «Ты у него была?» — «Была»
    'skameyka:6': ['kostya', 'sveta', 'kostya', 'sveta', 'kostya', 'sveta'],
    'skameyka:7': ['sveta'],                                       # «Мне с тобой легко…»
    'skameyka:8': ['kostya', 'sveta', 'sveta'],                    # «А с ним?» … «Я не хочу…»
    'skameyka:9': ['sveta', 'kostya'],                             # кино и «Макдональдс» — «А я?»
    'skameyka:10': ['sveta'],                                      # «А вдруг я заболею?…»
    'skameyka:11': ['sveta', 'kostya', 'sveta'],                   # жилья нет — «Ну и что?»
    'skameyka:12': ['sveta'],                                      # истфак, «историей не заработаешь»
    'vecher:2': ['sveta', 'kostya'],                              # «Алло» — «Это я»
    'vecher:4': ['mama', 'sveta', 'mama'],                        # «Кто это?» — «Костя» — «А»
    'vecher:5': ['kostya', 'sveta'],                              # «Ну, пока» — «Пока»
}

# --------------------------------------------------------------- история 2
# Каст тот же, что в «Обычном дне» и в истории 1 (решения Ивана), плюс новые
# роли по мере разметки узлов (милиционер, врач, отец Аркадия).
VOICES_VN2 = {
    'narr': {
        'voice': 'Iapetus',
        'style': ('Мужской закадровый голос, аудиокнига: спокойно, не спеша, негромко, '
                  'с лёгкой усмешкой, без пафоса, без дикторской торжественности, без '
                  'театральности. Чёткая дикция, живые паузы между фразами, будто '
                  'рассказывает своему.'),
    },
    'sveta': {
        'voice': 'Despina',
        'style': ('Молодой женский голос, девушка восемнадцати лет, первый курс. Говорит '
                  'негромко, коротко, иногда будто не договаривая. Без кокетства, без '
                  'капризов, без детскости.'),
    },
    'kostya': {
        'voice': 'Charon',
        'style': ('Мужской голос, парень девятнадцати лет из рабочей семьи. Говорит тихо, '
                  'короткими фразами, с паузами, будто подбирает слова; в нём есть '
                  'сдержанное достоинство и многое не сказано. Без нытья, без жалобы в '
                  'голосе, без мальчишеской бойкости.'),
    },
    'olya': {
        'voice': 'Leda',
        'style': ('Молодой женский голос, девушка восемнадцати-двадцати лет, живая и '
                  'быстрая. Говорит без пауз, будто продолжает разговор с прошлого '
                  'раза, чуть насмешливо, по-дружески, без обиды. Не ребёнок.'),
    },
    'mama': {
        'voice': 'Gacrux',
        'style': ('Женский голос женщины лет сорока пяти. Говорит ровно, негромко, '
                  'сухо и устало, без нежности и без злости. Спокойная уверенность '
                  'человека, привыкшего, что его слушаются.'),
    },
    'ark': {
        'voice': 'Alnilam',
        'style': ('Мужской голос мужчины лет сорока, коммерсант девяностых. Говорит '
                  'негромко, уверенно и веско, короткими фразами, без нажима и без '
                  'ласки. Так говорят люди, привыкшие, что их слышат.'),
    },
    # закадр первых узлов — третье лицо (Iapetus), а дальше рассказ идёт от
    # первого лица: «Остаться» — сама Света, «Уйти» — Костя.
    'sveta_narr': {
        'voice': 'Despina',
        'style': ('Женский голос, женщина лет сорока вспоминает себя восемнадцатилетнюю: '
                  'ровно, негромко, с длинными паузами, без надрыва, без жалобы и без '
                  'актёрской слезы. Она уже всё пережила и говорит спокойно.'),
    },
    'kostya_narr': {
        'voice': 'Charon',
        'style': ('Мужской голос, мужчина лет сорока рассказывает вслух свою жизнь: '
                  'спокойно, ровно, чуть глуше обычного, без эмоций и без морали. Так '
                  'говорят о том, что давно решили не переживать.'),
    },
    'milic': {
        'voice': 'Schedar',
        'style': ('Мужской голос, милиционер на службе. Говорит негромко, коротко, '
                  'служебно, без угрозы и без подобострастия.'),
    },
    # --- голоса реанимации (2026-12-12). Раньше все трое были на gemini
    # Orus и звучали «слишком спокойно». Его выбор тембров на elevenlabs-v4:
    # Daniel — старший врач, George и Liam — двое у стола, Alice — женский.
    # style_instructions у elevenlabs нет, вместо него stability: 0.30 — ниже,
    # значит живее и с усилием, а не ровное чтение.
    'vrach': {
        'voice': 'Daniel',
        'model': 'elevenlabs-v4-tts',
        'opts': {'engine': 'v4', 'language_code': 'ru',
                 'stability': 0.30, 'similarity_boost': 0.8},
    },
    'vrach2': {
        'voice': 'Liam',
        'model': 'elevenlabs-v4-tts',
        'opts': {'engine': 'v4', 'language_code': 'ru',
                 'stability': 0.30, 'similarity_boost': 0.8},
    },
    'vrach3': {
        'voice': 'George',
        'model': 'elevenlabs-v4-tts',
        'opts': {'engine': 'v4', 'language_code': 'ru',
                 'stability': 0.30, 'similarity_boost': 0.8},
    },
    # Тембр Alice взят нарочно: в тексте Света принимает этот голос за голос
    # ребёнка из комы, а ребёнка озвучивает тот же тембр Leda — но здесь нужен
    # живой женский голос врача, а не шёпот.
    'meds': {
        'voice': 'Alice',
        'model': 'elevenlabs-v4-tts',
        'opts': {'engine': 'v4', 'language_code': 'ru',
                 'stability': 0.35, 'similarity_boost': 0.8},
    },
    'otec': {
        'voice': 'Sadaltager',
        'style': ('Мужской голос, мужчина лет пятидесяти пяти, в костюме, при деньгах. '
                  'Говорит вежливо, коротко и веско, как человек, привыкший, что вопрос '
                  'решается деньгами.'),
    },
    'mater': {
        'voice': 'Gacrux',
        'style': ('Женский голос, пожилая женщина шестидесяти лет, седая, в перчатках. '
                  'Говорит тихо, отстранённо и вежливо, будто извиняется за то, что '
                  'вообще говорит.'),
    },
    'rebenok': {
        'voice': 'Leda',
        'style': ('Очень тихий детский голос, шёпотом, медленно, с долгими паузами, '
                  'будто зовёт издалека. Не взрослая женщина.'),
    },
}

# Кто рассказывает: узел → роль закадра (по умолчанию narr).
NARR_ROLE_VN2 = {
    'ostatsya': 'sveta_narr',
    'uiti': 'kostya_narr',
}

# Кто говорит: «узел:страница» → роли реплик ПО ПОРЯДКУ.
QUOTERS_VN2 = {
    # --- chetverg | Седьмое ноября
    'chetverg:0': ['olya'],                                     # три билета с неба — я, ты, кто третий
    'chetverg:4': ['sveta', 'sveta'],                           # «Есть один парень. Костя» + «Пойдём, развеемся»
    'chetverg:5': ['kostya', 'narr'],                           # заеду в половине одиннадцатого
    'chetverg:7': ['olya', 'kostya'],                           # «Оля» — «Костя»
    'chetverg:10': ['narr'],                                    # название спектакля
    'chetverg:23': ['narr'],                                    # «шестёрка»
    'chetverg:26': ['olya'],                                    # мне он нравится
    'chetverg:27': ['sveta', 'olya'],                            # «Ну и?» — «Ты не злишься?»
    'chetverg:28': ['sveta'],                                    # «Не злюсь», — сказала Света
    'chetverg:29': ['sveta', 'olya', 'sveta', 'olya'],           # он хороший … буду
    # --- vtornik | Вторник
    'vtornik:5': ['milic'],                                     # Аркадий Александрович…
    'vtornik:6': ['ark'],                                       # Вернулся
    'vtornik:7': ['milic'],                                     # Понял… ну, с приездом
    'vtornik:9': ['sveta'],                                     # мне надо с вами поговорить
    'vtornik:10': ['sveta'],                                    # я уйду из клуба
    'vtornik:11': ['ark', 'sveta'],                             # Куда? — Никуда, я на истфаке
    'vtornik:12': ['ark', 'sveta', 'ark', 'sveta', 'ark'],       # буду забирать … как будто имею
    # --- noch | Квартира
    'noch:2': ['ark'],                                          # я закончил дело
    'noch:3': ['ark'],                                          # теперь я свободен
    'noch:5': ['ark', 'sveta', 'ark', 'sveta', 'ark'],           # тебе не страшно? … успею устать
    'noch:6': ['sveta'],                                        # тогда не считай
    'noch:7': ['ark'],                                          # хорошо, не буду
    'noch:8': ['sveta'],                                        # я ничего не умею
    'noch:9': ['ark', 'sveta', 'ark'],                           # научишься … тогда научу
    'noch:10': ['sveta'],                                       # да
    'noch:12': ['ark'],                                         # поедем к твоей маме
    'noch:13': ['sveta', 'ark', 'sveta', 'ark'],                 # сейчас? ночью? … разбудим
    # --- dvor | Двор
    'dvor:3': ['sveta', 'ark', 'sveta', 'ark'],                 # что я скажу маме? … делом и тобой
    'dvor:4': ['ark', 'sveta', 'ark'],                           # она будет спрашивать про возраст
    # холодный такт (правка Ивана 2026-12-09): человек у подъезда
    'dvor:6': ['sveta'],                                        # нас, кажется, ждут
    'dvor:7': ['ark', 'sveta', 'ark', 'sveta', 'ark'],           # не смотри туда … уже никто
    'dvor:9': ['ark'],                                          # не бойся, это не про тебя
    'dvor:25': ['milic'],                                       # Аркадий Александрович…
    'dvor:26': [],                                              # узнал сразу (цитата убрана 2026-12-11)
    'dvor:27': ['milic'],                                       # а это кто?
    'dvor:28': ['milic'],                                       # тут труп, и девушка ещё дышит
    # --- koridor | Свет в конце
    'koridor:2': ['vrach', 'vrach3', 'vrach2'],                  # давление падает … раз, два, три (двое)
    # --- ostatsya | Остаться
    'ostatsya:10': ['ark'],                                     # я же обещал
    'ostatsya:18': ['ark'],                                     # он всё слышит
    'ostatsya:22': ['rebenok'],                                 # мама. пора. там холодно
    'ostatsya:25': ['vrach'],                                   # тихо, тихо, всё, всё
    'ostatsya:26': ['meds'],                                    # она дышит! (женский голос)
    'ostatsya:28': ['sveta'],                                   # Аркадий (сип, трубка в горле)
    'ostatsya:30': ['mama'],                                    # Света, ты меня слышишь?
    'ostatsya:31': ['rebenok'],                                 # мама (шёпот)
    'ostatsya:32': ['sveta'],                                   # Аркадий…
    'ostatsya:36': ['mama'],                                    # ты помнишь. прости, что не сказала
    'ostatsya:38': ['rebenok'],                                 # мама
    'ostatsya:40': ['vrach'],                                   # попробуем вертикализировать
    'ostatsya:44': ['vrach'],                                   # завтра попробуем снова
    'ostatsya:45': ['mama'],                                    # ты стояла, хоть десять секунд
    'ostatsya:46': ['sveta'],                                   # я ничего не чувствую
    'ostatsya:47': ['mama'],                                    # чувствуй вот это. ты здесь
    'ostatsya:48': ['rebenok'],                                 # мама
    'ostatsya:50': ['vrach'],                                   # мальчик, срок — середина июля
    'ostatsya:53': ['otec'],                                    # мы родители Аркадия
    'ostatsya:54': ['otec'],                                    # мы всё сделаем
    'ostatsya:56': ['mater', 'sveta'],                           # как вы его назовёте? — Аркадием
    'ostatsya:65': ['mama'],                                    # «до угла и обратно»
    'ostatsya:78': ['narr'],                                    # «шестёрка»
    'ostatsya:79': ['narr'],                                    # «ребёнок в машине»
    'ostatsya:80': ['narr'],                                    # «Пежо»
    'ostatsya:84': ['sveta'],                                   # когда сказала «да»
    # --- uiti | Уйти
    'uiti:14': ['olya'],                                        # Света вторая
    'uiti:15': ['kostya'],                                      # в наше время
    'uiti:20': ['narr', 'narr', 'narr', 'mama'],                 # эпитафии — закадр, потом мама
}

TAGVERB = re.compile(r'^(сказал|сказала|сказали|спросил|спросила|ответил|ответила|'
                     r'проговорил|проговорила|повторил|повторила|добавил|добавила)\b',
                     re.IGNORECASE)
EDGE = ' .,;:'
VN2_MODE = False

# Точечная правка подачи: «узел:страница:сегмент» -> style_instructions.
# Только для vn2; голос берётся из роли, меняется одна интонация.
STYLE_VN2 = {
    # двор, «Она скажет, что ты мне в отцы годишься» — ответ Аркадия с усмешкой
    # (его слово 2026-12-10: «тринадцать лет, не в отцы — с усмешкой»)
    'dvor:4:3': ('Мужской голос мужчины лет сорока, коммерсант девяностых. Говорит '
                 'негромко, коротко, веско — и с усмешкой: он не оправдывается, он '
                 'поправляет цифру. Усмешка слышна, но без смеха в голосе, без '
                 'издевки и без нажима. Так говорят люди, привыкшие, что их слышат.'),
    # двор, «Аркадий Александрович…» над телом (вариант A Ивана 2026-12-11):
    # было «безразлично» (служебный тон), нужно сожаление — голос садится на отчестве.
    # Реанимация (коридор #92 и пробуждение #121–122) с 2026-12-12 — на
    # elevenlabs-v4: там нет style_instructions, подача задаётся stability в
    # VOICES_VN2, поэтому записей в STYLE_VN2 для этих страниц нет.
    'dvor:25:1': ('Мужской голос, милиционер на службе, но сейчас он не на службе. '
                  'Говорит совсем тихо, будто про себя, никому. На отчестве голос '
                  'садится, слышна горечь и сожаление о знакомом человеке, которого '
                  'он знал давно. Без служебной чёткости, без крика, без пафоса; '
                  'после последнего слога — молчание, а не точка.'),
}


def clean(s):
    """Текст для TTS: без ёлочек, без ведущего тире, без лишних пробелов."""
    s = s.replace('«', '').replace('»', '')
    s = s.replace('„', '').replace('“', '').replace('”', '')
    s = s.replace('…', '...')
    s = re.sub(r'\s*—\s*', ', ', s)
    if VN2_MODE:
        s = re.sub(r',\s*,+', ',', s)
        s = re.sub(r'\s+', ' ', s).strip()
        s = s.lstrip(' .,;:—')
        return s.strip(', ')
    s = re.sub(r'\s+', ' ', s).strip()
    s = s.strip(EDGE)
    if s and s[0].islower():
        s = s[0].upper() + s[1:]
    return s


def split_quote(q, who):
    """Реплика → куски (роль, текст); авторская вставка после тире уходит закадру."""
    parts = re.split(r'\s*,\s*—\s*|\s+—\s+', q.strip())
    out = []
    for k, p in enumerate(parts):
        p = p.strip()
        if not p:
            continue
        role = 'narr' if (k > 0 and TAGVERB.match(p)) else who
        if VN2_MODE and role == who and out and out[-1][0] == who:
            # тире внутри прямой речи — не смена говорящего, а пауза в ней
            out[-1] = (who, out[-1][1] + ', ' + p)
            continue
        out.append((role, p))
    return out


def main():
    story = 'vn'
    only = None
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a in ('vn', 'vn2'):
            story = a
        elif a == '--only' and i + 1 < len(args):
            only = args[i + 1]
    if story == 'vn':
        pages_path, out_path = PAGES, OUT
        voices, quoters = VOICES, QUOTERS
    else:
        pages_path = os.path.join(ROOT, 'data', 'vo_pages_%s.json' % story)
        out_path = os.path.join(ROOT, 'data', 'vo_plan_%s.json' % story)
        voices, quoters = VOICES_VN2, QUOTERS_VN2
    pages = json.load(open(pages_path, encoding='utf-8'))
    global VN2_MODE
    VN2_MODE = (story != 'vn')
    plan, segs_total, chars = [], 0, 0
    unmapped = []
    for pg in pages:
        key = '%s:%d' % (pg['node'], pg['p'])
        if only and pg['node'] != only:
            continue
        roles = quoters.get(key)
        nq = len(pg['quotes'])
        if roles is None:
            roles = []
        if nq and key not in quoters:
            unmapped.append('%s (%d реплик)' % (key, nq))
            continue
        if len(roles) != nq:
            sys.exit('%s: в QUOTERS %d ролей, на странице %d реплик'
                     % (key, len(roles), nq))

        tx = pg['tx']
        nrole = (NARR_ROLE_VN2.get(pg['node'], 'narr') if VN2_MODE else 'narr')
        runs, i = [], 0
        from_quotes = [q.get('start') for q in pg['quotes']]
        # заново находим границы: vo_pages.json хранит только текст реплик,
        # поэтому идём по тексту и вынимаем «ёлочки» по порядку
        spans = []
        depth, start = 0, -1
        for pos, ch in enumerate(tx):
            if ch == '«':
                if depth == 0:
                    start = pos
                depth += 1
            elif ch == '»' and depth:
                depth -= 1
                if depth == 0:
                    spans.append((start, pos + 1))
        for k, (a, b) in enumerate(spans):
            role = roles[k] if k < len(roles) else 'narr'
            if role == 'narr' and VN2_MODE:
                # ёлочки-названия и цитаты остаются ВНУТРИ закадра:
                # выдрать их отдельным куском значит сломать фразу
                continue
            if a > i:
                runs.append(('narr', tx[i:a]))
            inner = tx[a + 1:b - 1]
            if role == 'narr':
                runs.append(('narr', inner))
            else:
                runs.extend(split_quote(inner, role))
            i = b
        if i < len(tx):
            runs.append(('narr', tx[i:]))

        out = []
        for role, s in runs:
            role = nrole if role == 'narr' else role
            s = clean(s)
            if not re.search(r'\w', s, re.UNICODE):
                continue
            # соседние куски одной роли склеиваем ТОЛЬКО если между ними ничего
            # не было (роль та же и это не авторская вставка)
            if out and out[-1]['role'] == role and role == nrole:
                out[-1]['text'] = (out[-1]['text'] + ' ' + s).strip()
                continue
            out.append({'role': role, 'text': s})
        if not out:
            out = [{'role': nrole, 'text': clean(tx)}]
        if VN2_MODE:
            for k, seg in enumerate(out):
                st = STYLE_VN2.get('%s:%d:%d' % (pg['node'], pg['p'], k))
                if st:
                    seg['style'] = st
        plan.append({'node': pg['node'], 'p': pg['p'], 'segs': out})
        segs_total += len(out)
        chars += sum(len(s['text']) for s in out)

    json.dump({'voices': voices, 'pages': plan}, open(out_path, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('страниц %d, сегментов %d, знаков %d -> %s'
          % (len(plan), segs_total, chars, os.path.relpath(out_path, ROOT)))
    if unmapped:
        print('БЕЗ КАСТА (пропущены): %d страниц' % len(unmapped))
        print('   ' + ', '.join(unmapped))
    by = {}
    for rec in plan:
        for s in rec['segs']:
            a = by.setdefault(s['role'], [0, 0])
            a[0] += 1
            a[1] += len(s['text'])
    for r, (n, c) in sorted(by.items()):
        print('  %-6s %2d сегм. %4d зн.  голос %s' % (r, n, c, voices[r]['voice']))
    print()
    for rec in plan:
        if len(rec['segs']) > 1:
            print('%s:%d' % (rec['node'], rec['p']))
            for s in rec['segs']:
                print('    %-6s %s' % (s['role'], s['text'][:100]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
