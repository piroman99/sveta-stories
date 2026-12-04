import json, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
F = json.load(open('data/frames.json', encoding='utf-8'))
print('--- STYLE ---')
print(F['style'])
print('--- k05c_bench_leaving ---')
print(F['k05c_bench_leaving']['ru'])
print('--- keys k05 ---')
print([k for k in F if k.startswith('k05')])
