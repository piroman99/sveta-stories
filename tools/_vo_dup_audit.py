import hashlib, json, os, collections

man = json.load(open('_vo/manifest_vn2.json', encoding='utf-8'))
RAW = '_vo/raw_vn2'
by_md5 = collections.defaultdict(list)
missing = []
for k, m in man.items():
    p = os.path.join(RAW, m['file'])
    if not os.path.exists(p):
        missing.append(k)
        continue
    b = open(p, 'rb').read()
    by_md5[hashlib.md5(b).hexdigest()].append(k)

dups = {h: ks for h, ks in by_md5.items() if len(ks) > 1}
total = len(man)
print('сегментов в манифесте:', total, ' файлов wav нет:', len(missing))
print('групп с одинаковым ЗВУКОМ:', len(dups))
bad = 0
for h, ks in sorted(dups.items(), key=lambda x: x[1][0]):
    same_text = len({man[k]['text'] for k in ks}) == 1
    tag = ' одинаковый текст (норма)' if same_text else ' РАЗНЫЙ ТЕКСТ — БРАК'
    if not same_text:
        bad += len(ks)
    print('  %d файла %s%s' % (len(ks), ks, tag))
print('\nсегментов с браком:', bad)
if missing:
    print('нет wav:', missing[:10])