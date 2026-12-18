import re, sys, pathlib

p = pathlib.Path("assets/script3.txt")
txt = p.read_text(encoding="utf-8")
nodes = []
cur = None
for raw in txt.splitlines():
    line = raw.strip()
    if line.startswith("# node:"):
        name = line.split(":", 1)[1].split("|")[0].strip()
        cur = {"name": name, "pages": 0, "chars": 0, "frames": []}
        nodes.append(cur)
        continue
    if cur is None:
        continue
    if line.startswith("@bg"):
        cur["frames"].append(line.split(None, 1)[1].strip())
        continue
    if not line or line.startswith("#"):
        continue
    cur["pages"] += 1
    cur["chars"] += len(line)

tp = sum(n["pages"] for n in nodes)
tc = sum(n["chars"] for n in nodes)
for n in nodes:
    print(f"  {n['name']:<10} {n['pages']:>3} стр.  {n['chars']:>5} зн.  {n['frames']}")
print(f"ИТОГО: {len(nodes)} узлов / {tp} страниц / {tc} знаков")
