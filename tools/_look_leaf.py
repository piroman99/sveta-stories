import json, os, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

F = json.load(open('data/frames.json', encoding='utf-8'))
for k in F:
    if 'leaf' in k or 'crowd' in k:
        print('==', k)
        print(json.dumps(F[k], ensure_ascii=False, indent=1)[:1500])

# pages of node skameyka in content.js
s = open('vn/content.js', encoding='utf-8').read()
D = json.loads(s[s.index('=') + 1:].strip().rstrip(';'))
for n in D['nodes']:
    if n['id'] in ('skameyka',):
        for i, p in enumerate(n['pages']):
            print(i, p.get('bg'), '|', p.get('tx', '')[:60])
