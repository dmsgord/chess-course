"""Убирает уроки 22, 24, 25 из списка и сдвигает номера. id и файлы не меняются."""
import json, re, pathlib
L = pathlib.Path("public/lessons")
DROP = {22, 24, 25}
def m(n):
    if n in DROP: raise ValueError(n)
    return n if n <= 21 else (22 if n == 23 else n - 3)
idx = json.loads((L/"index.json").read_text())
idx = [e for e in idx if not (e["id"] in ("L22","L24","L25"))]
for e in idx: e["number"] = m(e["number"])
(L/"index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1) + "\n")
r = json.loads((L/"rules.json").read_text())
for g in r:
    for x in g["rules"]: x["lesson"] = m(x["lesson"])
(L/"rules.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
REF = re.compile(r"([Уу]рок[а-я]*\s+(?:с\s+)?)(\d+)((?:(?:\s+и\s+|\s+по\s+|–|,\s*)\d+)*)")
def fix(s):
    def rep(mt):
        tail = re.sub(r"\d+", lambda d: str(m(int(d.group()))), mt.group(3))
        return mt.group(1) + str(m(int(mt.group(2)))) + tail
    return REF.sub(rep, s)
changed = []
for f in sorted(L.glob("*.json")):
    if f.name in ("index.json", "rules.json"): continue
    txt = f.read_text(); d = json.loads(txt)
    if "number" in d and d["number"] not in DROP: d["number"] = m(d["number"])
    new = json.dumps(d, ensure_ascii=False, indent=1)
    new = fix(new)
    if new + "\n" != txt and new != txt:
        f.write_text(new + "\n"); changed.append(f.name)
print(changed)
