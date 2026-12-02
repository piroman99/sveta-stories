import os
from PIL import Image

for dp, dn, fn in os.walk('.'):
    if '.git' in dp or 'node_modules' in dp:
        continue
    for f in fn:
        if not f.lower().endswith(('.png', '.webp', '.jpg', '.jpeg')):
            continue
        p = os.path.join(dp, f)
        try:
            im = Image.open(p)
        except Exception:
            continue
        w, h = im.size
        if h > w * 1.2 and w >= 400 and os.path.getsize(p) > 200000:
            print('%4dx%-4d %8d %s' % (w, h, os.path.getsize(p), p))
