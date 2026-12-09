import json, os, shutil, sys

PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
MAN = os.path.join(PROJ, '_vo', 'manifest_vn2.json')
MP3 = os.path.join(PROJ, '_vo', 'mp3_vn2')
VO = os.path.join(PROJ, 'vn2', 'audio', 'vo')

apply = len(sys.argv) > 1 and sys.argv[1] == 'apply'
man = json.load(open(MAN, encoding='utf-8'))
missing, same, copied = [], 0, 0
for key, rec in man.items():
    stem = os.path.splitext(rec['file'])[0]
    src = os.path.join(MP3, stem + '.mp3')
    dst = os.path.join(VO, key + '.mp3')
    if not os.path.exists(src):
        missing.append(key)
        continue
    if os.path.exists(dst) and open(src, 'rb').read() == open(dst, 'rb').read():
        same += 1
        continue
    if apply:
        shutil.copy2(src, dst)
    copied += 1
print('в манифесте:', len(man), 'совпало байт в байт:', same,
      'перезаписать:', copied, 'нет файла:', len(missing))
for k in missing[:10]:
    print('   НЕТ', k)
