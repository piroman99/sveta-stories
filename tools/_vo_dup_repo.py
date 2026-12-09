import hashlib, json, os, collections

PROJ = '.'
man = json.load(open(os.path.join(PROJ, '_vo/manifest_vn2.json'), encoding='utf-8'))
VO = os.path.join(PROJ, 'vn2/audio/vo')
groups = collections.defaultdict(list)
for k, m in man.items():
    p = os.path.join(VO, k + '.mp3')
    if os.path.exists(p):
        groups[hashlib.md5(open(p, 'rb').read()).hexdigest()].append(k)
bad = 0
for h, ks in groups.items():
    if len(ks) < 2:
        continue
    texts = {man[k]['text'] for k in ks}
    if len(texts) > 1:
        print('БРАК', ks)
        bad += len(ks)
print('всего сегментов %d, групп-дублей %d, брак %d'
      % (len(man), sum(1 for ks in groups.values() if len(ks) > 1), bad))