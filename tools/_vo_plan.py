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
    # Врач УЗИ (#146, «Мальчик… срок — середина июля») — ОТДЕЛЬНАЯ женская
    # роль (его выбор 2026-12-12, вариант i = Matilda): `vrach` = Daniel
    # остаётся мужским неврологом на #136/#139. Alice не берём — она же
    # говорит «Она дышит!» в реанимации.
    # Подача #146 (его слово 2026-12-12: «говорит совершенно незаинтересованно,
    # можно чуть больше радости»): stability 0.35 -> 0.12, голос живее и теплее.
    'vrach_uzi': {
        'voice': 'Matilda',
        'model': 'elevenlabs-v4-tts',
        'opts': {'engine': 'v4', 'language_code': 'ru',
                 'stability': 0.12, 'similarity_boost': 0.8},
    },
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
    'ostatsya:50': ['vrach_uzi'],                               # мальчик, срок — двенадцать недель (женщина-врач УЗИ)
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
    # пробуждение, «Аркадий» в трубку (#124, ostatsya 29) — вариант A Ивана
    # 2026-12-12: раньше голос был ровный, будто она спокойно называет имя.
    # Нужен сдавленный сип: она кричит, а выходит только выдох.
    'ostatsya:28:1': ('Молодой женский голос, девушка восемнадцати лет, первый курс. '
                      'Говорит негромко, коротко. Без кокетства, без детскости. '
                      'Голос сорван, горло перехвачено, в горле трубка. Она пытается '
                      'выкрикнуть имя, но выходит сдавленный сип на выдохе: воздуха '
                      'нет, звук обрывается. Тихо, без чёткой дикции, без просьбы '
                      'в интонации, слышно только усилие.'),
    # «Я смотрела на маму и выдавила сквозь боль: Аркадий…» (#128, ostatsya 33)
    # — вариант C Ивана 2026-12-12: это ЗОВ, а не прощание. Она пришла в себя
    # второй раз и ещё не знает, что его нет (узнаёт следующей страницей),
    # поэтому имя — растерянный вопрос, конец чуть вверх. Тейк B («прощание»)
    # он отклонил, тейки 128_A/B сняты.
    'ostatsya:32:1': ('Молодой женский голос, девушка восемнадцати лет, первый курс. '
                      'Говорит негромко, коротко. Без кокетства, без детскости. '
                      'Голос слабый, после наркоза, горло сухое. Она зовёт его, как '
                      'зовут, когда не понимают, где он: тихо, растерянно, с тревогой, '
                      'в конце имя чуть поднимается, будто она ждёт ответа. Без слёз, '
                      'без прощания, без актёрства.'),
    'dvor:25:1': ('Мужской голос, милиционер на службе, но сейчас он не на службе. '
                  'Говорит совсем тихо, будто про себя, никому. На отчестве голос '
                  'садится, слышна горечь и сожаление о знакомом человеке, которого '
                  'он знал давно. Без служебной чёткости, без крика, без пафоса; '
                  'после последнего слога — молчание, а не точка.'),
}


# --------------------------------------------------------------- история 3
# Каст тот же, что в историях 1–2 (выборы Ивана). Мать Аркадия — Gacrux со
# «старым» стилем (его выбор 2026-12-31 по пробе mater_audition.mp3),
# отец Аркадия он же «деда Саша» — одна роль `otec` (Sadaltager).
VOICES_VN3 = {
    'narr': VOICES_VN2['narr'],
    'sveta': VOICES_VN2['sveta'],
    'kostya': VOICES_VN2['kostya'],
    'olya': VOICES_VN2['olya'],
    'mama': VOICES_VN2['mama'],
    'otec': VOICES_VN2['otec'],
    'mater': VOICES_VN2['mater'],
    'vrach': VOICES_VN2['vrach'],
    'malchik': {
        'voice': 'Leda',
        'style': ('Звонкий детский голос, мальчик лет шести. Спрашивает громко, без '
                  'боязни, с любопытством, коротко. Не взрослая женщина, не шёпот.'),
    },
}

# Страницы с ёлочками-репликами: роли по порядку.
QUOTES_VN3 = {
    'prolog:1': ['vrach'],
    'prolog:5': ['sveta'],
    'kvartira:3': ['sveta'],
    'kvartira:5': ['olya'],
    'stol:4': ['mater'],
}

# Страницы-диалоги (реплики с тире): роли речевых кусков ПО ПОРЯДКУ.
QUOTERS_VN3 = {
    'kvartira:6': ['sveta'],
    'kvartira:7': ['olya'],
    'podezd:4': ['sveta'],
    'podezd:8': ['otec'],
    'podezd:9': ['sveta'],
    'podezd:12': ['sveta'],
    'shesterka:4': ['olya'],
    'shesterka:5': ['kostya'],
    'shesterka:7': ['kostya'],
    'shesterka:8': ['malchik'],
    'shesterka:9': ['kostya'],
    'shesterka:12': ['kostya'],
    'shesterka:13': ['olya'],
    'shesterka:15': ['kostya'],
    'shesterka:16': ['olya'],
    'shesterka:22': ['olya'],
    'shesterka:23': ['kostya'],
    'shesterka:25': ['olya'],
    'shesterka:26': ['kostya'],
    'dom:2': ['mater'],
    'dom:4': ['sveta'],
    'dom:5': ['otec'],
    'dom:6': ['mater'],
    'dom:11': ['kostya'],
    'dom:13': ['olya'],
    'dom:14': ['sveta'],
    'dom:16': ['olya'],
    'dom:17': ['mater'],
    'dom:19': ['kostya'],
    'dom:20': ['sveta'],
    'dom:22': ['kostya'],
    'dom:25': ['kostya'],
    'stol:6': ['sveta'],
    'stol:11': ['otec'],
    'stol:12': ['sveta'],
    'stol:14': ['otec'],
    'polnoch:6': ['mater'],
    'polnoch:9': ['mater'],
    'polnoch:12': ['otec'],
    'polnoch:14': ['kostya', 'olya'],
    'noch:2': ['mater'],
    'noch:7': ['olya'],
    'noch:9': ['kostya'],
    'noch:15': ['mama'],
    'utro:2': ['mater'],
    'utro:8': ['mater'],
    'utro:9': ['otec'],
    'utro:10': ['kostya'],
    'utro:12': ['mater'],
    'utro:15': ['otec'],
    'utro:17': ['otec'],
}

# Страницы, где разбивка автоматом врёт (вставка автора/рассказ посреди
# реплики): сегменты заданы руками.
VN3_MANUAL = {
    'podezd:5': [('otec', 'Здравствуй, Света. Деда Саша приехал вот.'),
                 ('narr', 'Он шагнул ближе, заглянул в лицо внуку.'),
                 ('otec', 'А это кто у нас? Аркаша!')],
    'podezd:10': [('otec', 'Готовы…'),
                  ('narr', 'Он переложил шапку из руки в руку.'),
                  ('otec', 'Я не за сыном приехал. За тобой.')],
    'dom:10': [('olya', 'Здравствуйте!'),
               ('narr', 'бодро сказала Оля.'),
               ('olya', 'Мы с халтуры. У нас подарки остались. Можно?')],
    'stol:8': [('otec', 'Света, ты не на собеседовании. Ты дома.'),
               ('narr', 'Он помолчал.'),
               ('otec', 'Но раз принесла — покажи.')],
    'polnoch:2': [('mater', 'Тише!'),
                  ('narr', 'сказала мать Аркадия.'),
                  ('mater', 'Сейчас будут бить.'),
                  ('narr', 'Отец Аркадия поднял Аркашу с дивана и перехватил '
                           'удобнее.')],
    'polnoch:4': [('olya', 'С Новым годом!'),
                  ('narr', 'крикнула Оля раньше всех и засмеялась. По телевизору '
                           'погасло и зажглось: три нуля. Пробка ушла в потолок.')],
    'polnoch:11': [('sveta', 'Не обожгись'),
                   ('narr', 'сказала Света, но он уже держал, и лампочка '
                            'светилась сквозь его ладонь красным.'),
                   ('otec', 'Ничего'),
                   ('narr', 'тихо сказал отец Аркадия.'),
                   ('otec', 'Пусть держит.')],
    'polnoch:18': [('mater', 'Света, садись, оливье стынет!'),
                   ('narr', 'позвала мать Аркадия.')],
    'shesterka:8': [('narr', 'Мальчик лет шести вышел из ряда, потянул его за '
                      'полу шубы:'),
                    ('malchik', 'Дедушка Мороз, а ты настоящий?')],
    'noch:3': [('mama', 'Да я и рада'),
               ('narr', 'сказала мама, и было видно, что не притворяется. Аркашу '
                        'она несла по коридору и что-то ему говорила на ухо, тихо, '
                        'своё.')],
}

TAG3 = re.compile(r'^(?:\S+\s+){0,2}(сказал|сказала|сказали|спросил|спросила|'
                  r'ответил|ответила|проговорил|проговорила|повторил|повторила|'
                  r'добавил|добавила|крикнул|крикнула|позвал|позвала)\b',
                  re.IGNORECASE)
DASH3 = re.compile(r'(?:^|(?<=\n))[ \t]*—[ \t]+|\s*,\s*—\s*|\s+—\s+', re.M)


DASH_ANY = re.compile(r'(?:^|(?<=\n))[ \t]*—[ \t]+|\s*,\s*—\s*|\s+—\s+', re.M)


def _tag_split(ch):
    """Кусок, начинающийся с «сказала Оля…», рознять на вставку и речь."""
    m = re.search(r'[.!?…](?=\s)', ch)
    if not m:
        return ch, ''
    return ch[:m.end()], ch[m.end():]


def vn3_dash_runs(tx, roles):
    """Абзац с тире → куски (роль, текст).

    Репликой считается только тире в начале абзаца/строки, после запятой
    (вставка автора) или после точки; обычное тире внутри фразы («Звонок в
    дверь — короткий и настойчивый») остаётся в том же куске.
    """
    matches = list(DASH_ANY.finditer(tx))
    chunks, seps = [], []
    prev = 0
    for m in matches:
        chunks.append(tx[prev:m.start()])
        seps.append(m.group(0))
        prev = m.end()
    chunks.append(tx[prev:])

    out = []
    ri, last_sp = 0, 'narr'
    for k, ch in enumerate(chunks):
        if k:
            sep = seps[k - 1]
            st = matches[k - 1].start()
            before = tx[st - 1] if st > 0 else ''
            kind = ('turn' if ('\n' in sep or st == 0 or before in '.!?…:')
                    else ('said' if ',' in sep else 'inline'))
            if kind == 'inline':
                # тире внутри фразы: тот же кусок, та же роль
                if out:
                    r, t = out[-1]
                    out[-1] = (r, (t + ' — ' + ch.strip()).strip())
                continue
        ch = ch.strip()
        if not ch:
            continue
        if k == 0 and not matches:
            out.append(('narr', ch))
            continue
        if k == 0:
            out.append(('narr', ch))
            continue
        if TAG3.match(ch):
            tag, rest = _tag_split(ch)
            out.append(('narr', tag.strip()))
            if rest.strip():
                out.append((last_sp, rest.strip()))
            continue
        role = roles[ri] if ri < len(roles) else last_sp
        ri += 1
        last_sp = role
        out.append((role, ch))
    return out


def vn3_quote_runs(tx, roles):
    """Абзац с ёлочками-репликами (как в истории 2)."""
    spans, depth, start = [], 0, -1
    for pos, ch in enumerate(tx):
        if ch == '«':
            if depth == 0:
                start = pos
            depth += 1
        elif ch == '»' and depth:
            depth -= 1
            if depth == 0:
                spans.append((start, pos + 1))
    out, i = [], 0
    for k, (a, b) in enumerate(spans):
        role = roles[k] if k < len(roles) else 'narr'
        if a > i:
            out.append(('narr', tx[i:a]))
        out.extend(split_quote(tx[a + 1:b - 1], role))
        i = b
    if i < len(tx):
        out.append(('narr', tx[i:]))
    return out


def build_vn3(only=None):
    global VN2_MODE
    VN2_MODE = True
    pages = json.load(open(os.path.join(ROOT, 'data', 'vo_pages_vn3.json'),
                           encoding='utf-8'))
    plan, segs_total, chars, unmapped = [], 0, 0, []
    for pg in pages:
        key = '%s:%d' % (pg['node'], pg['p'])
        if only and pg['node'] != only:
            continue
        tx = pg['tx']
        nq = len(pg['quotes'])
        if key in VN3_MANUAL:
            runs = list(VN3_MANUAL[key])
        elif key in QUOTES_VN3:
            if len(QUOTES_VN3[key]) != nq:
                sys.exit('%s: в QUOTES_VN3 %d ролей, реплик %d'
                         % (key, len(QUOTES_VN3[key]), nq))
            runs = vn3_quote_runs(tx, QUOTES_VN3[key])
        elif nq:
            # ёлочки-слова внутри закадра («шестёрке», «спасибо») — не речь
            runs = [('narr', tx)]
        elif key in QUOTERS_VN3:
            runs = vn3_dash_runs(tx, QUOTERS_VN3[key])
        elif tx.lstrip().startswith('—'):
            unmapped.append(key)
            continue
        else:
            runs = [('narr', tx)]
        out = []
        for role, s in runs:
            s = clean(s)
            if not re.search(r'\w', s, re.UNICODE):
                continue
            if out and out[-1]['role'] == role:
                tail = out[-1]['text']
                joiner = ' ' if tail[-1:] in '.!?…' else ', '
                out[-1]['text'] = (tail + joiner + s).strip()
                continue
            out.append({'role': role, 'text': s})
        if not out:
            out = [{'role': 'narr', 'text': clean(tx)}]
        plan.append({'node': pg['node'], 'p': pg['p'], 'segs': out})
        segs_total += len(out)
        chars += sum(len(s['text']) for s in out)
    out_path = os.path.join(ROOT, 'data', 'vo_plan_vn3.json')
    json.dump({'voices': VOICES_VN3, 'pages': plan},
              open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('страниц %d, сегментов %d, знаков %d -> %s'
          % (len(plan), segs_total, chars, os.path.relpath(out_path, ROOT)))
    if unmapped:
        print('БЕЗ КАСТА (пропущены): %d' % len(unmapped))
        print('   ' + ', '.join(unmapped))
    by = {}
    for rec in plan:
        for s in rec['segs']:
            a = by.setdefault(s['role'], [0, 0])
            a[0] += 1
            a[1] += len(s['text'])
    for r, (n, c) in sorted(by.items()):
        print('  %-7s %2d сегм. %4d зн.  голос %s'
              % (r, n, c, VOICES_VN3[r]['voice']))
    for rec in plan:
        if len(rec['segs']) > 1:
            print('%s:%d' % (rec['node'], rec['p']))
            for s in rec['segs']:
                print('    %-7s %s' % (s['role'], s['text'][:90]))
    return 0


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
        if a in ('vn', 'vn2', 'vn3'):
            story = a
        elif a == '--only' and i + 1 < len(args):
            only = args[i + 1]
    if story == 'vn3':
        return build_vn3(only)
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
