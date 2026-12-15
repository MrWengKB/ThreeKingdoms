#!/usr/bin/env python3
"""切句規則改變後，把 overrides 的舊句序換成新條目序。
用法：python3 scripts/remap_overrides.py wei01   （需先跑新的 parse_sgz.py；新條目的 src 記著舊小句序）
只在舊句序＝新小句序（切小句方式沒變，只是合併條目）時適用。"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
vol = sys.argv[1]
d = json.loads((ROOT / "data/sgz" / f"{vol}.json").read_text())
m = {}
first = set()
for k, e in enumerate(d["sentences"], 1):
    for n in e["src"]:
        m[n] = k
    first.add(e["src"][0])
p = ROOT / "data/dating" / f"{vol}_overrides.json"
ov = json.loads(p.read_text())
seen = {}
for r in ov["rules"]:
    a, _, b = r["ids"].partition("-")
    b = b or a
    na, nb = m[int(a)], m[int(b)]
    if int(a) not in first:
        print(f"注意：{vol} 規則 {r['ids']} 起點在合併條目中間 → 新條目 {na:04d}")
    for k in range(na, nb + 1):
        if k in seen and seen[k] != r["ids"]:
            print(f"注意：{vol} 新條目 {k:04d} 同時受規則 {seen[k]} 與 {r['ids']} 影響（後者優先）")
        seen[k] = r["ids"]
    r["ids"] = f"{na:04d}" if na == nb else f"{na:04d}-{nb:04d}"
p.write_text(json.dumps(ov, ensure_ascii=False, indent=1))
print(vol, "已改寫", len(ov["rules"]), "條規則")
