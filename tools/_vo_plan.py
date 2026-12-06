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

TAGVERB = re.compile(r'^(сказал|сказала|сказали|спросил|спросила|ответил|ответила|'
                     r'проговорил|проговорила|повторил|повторила|добавил|добавила)\b',
                     re.IGNORECASE)
EDGE = ' .,;:'


def clean(s):
    """Текст для TTS: без ёлочек, без ведущего тире, без лишних пробелов."""
    s = s.replace('«', '').replace('»', '')
    s = s.replace('„', '').replace('“', '').replace('”', '')
    s = s.replace('…', '...')
    s = re.sub(r'\s*—\s*', ', ', s)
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
        out.append((role, p))
    return out


def main():
    pages = json.load(open(PAGES, encoding='utf-8'))
    plan, segs_total, chars = [], 0, 0
    for pg in pages:
        key = '%s:%d' % (pg['node'], pg['p'])
        roles = QUOTERS.get(key)
        nq = len(pg['quotes'])
        if roles is None:
            roles = []
        if nq and key not in QUOTERS:
            sys.exit('%s: на странице %d реплик, а в QUOTERS их нет' % (key, nq))
        if len(roles) != nq:
            sys.exit('%s: в QUOTERS %d ролей, на странице %d реплик'
                     % (key, len(roles), nq))

        tx = pg['tx']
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
            if a > i:
                runs.append(('narr', tx[i:a]))
            role = roles[k] if k < len(roles) else 'narr'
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
            s = clean(s)
            if not re.search(r'\w', s, re.UNICODE):
                continue
            # соседние куски одной роли склеиваем ТОЛЬКО если между ними ничего
            # не было (роль та же и это не авторская вставка)
            if out and out[-1]['role'] == role and role == 'narr':
                out[-1]['text'] = (out[-1]['text'] + ' ' + s).strip()
                continue
            out.append({'role': role, 'text': s})
        if not out:
            out = [{'role': 'narr', 'text': clean(tx)}]
        plan.append({'node': pg['node'], 'p': pg['p'], 'segs': out})
        segs_total += len(out)
        chars += sum(len(s['text']) for s in out)

    json.dump({'voices': VOICES, 'pages': plan}, open(OUT, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('страниц %d, сегментов %d, знаков %d -> %s'
          % (len(plan), segs_total, chars, os.path.relpath(OUT, ROOT)))
    by = {}
    for rec in plan:
        for s in rec['segs']:
            a = by.setdefault(s['role'], [0, 0])
            a[0] += 1
            a[1] += len(s['text'])
    for r, (n, c) in sorted(by.items()):
        print('  %-6s %2d сегм. %4d зн.  голос %s' % (r, n, c, VOICES[r]['voice']))
    print()
    for rec in plan:
        if len(rec['segs']) > 1:
            print('%s:%d' % (rec['node'], rec['p']))
            for s in rec['segs']:
                print('    %-6s %s' % (s['role'], s['text'][:100]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
