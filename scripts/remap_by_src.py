#!/usr/bin/env python3
"""合併條目規則改變後（小句切法不變），把 overrides 的舊條目序換成新條目序。
用法：python3 scripts/remap_by_src.py <舊 sgz 目錄> wei01 [shu02 …]
舊條目 k 的起始小句 → 新條目中包含該小句者；seeds 的鍵同樣換算。"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
old_dir = Path(sys.argv[1])
for vol in sys.argv[2:]:
    old = json.loads((old_dir / f"{vol}.json").read_text())["sentences"]
    new = json.loads((ROOT / "data/sgz" / f"{vol}.json").read_text())["sentences"]
    piece2new = {n: k for k, e in enumerate(new, 1) for n in e["src"]}
    o2n = {k: piece2new[e["src"][0]] for k, e in enumerate(old, 1)}
    o2n_end = {k: piece2new[e["src"][-1]] for k, e in enumerate(old, 1)}
    p = ROOT / "data/dating" / f"{vol}_overrides.json"
    ov = json.loads(p.read_text())
    for r in ov["rules"]:
        a, _, b = r["ids"].partition("-")
        b = b or a
        na, nb = o2n[int(a)], o2n_end[int(b)]
        if new[na - 1]["src"][0] != old[int(a) - 1]["src"][0]:
            na += 1  # 起點併入前一條目中間：該條目按其開頭斷年，規則從下一條起
        if na > nb:
            print(f"  {vol} 規則 {r['ids']} 整條併入前一條目，已刪除")
            r["_drop"] = True
            continue
        r["ids"] = f"{na:04d}" if na == nb else f"{na:04d}-{nb:04d}"
    ov["rules"] = [r for r in ov["rules"] if not r.get("_drop")]
    ov["seeds"] = {f"{o2n[int(k)]:04d}": v for k, v in ov.get("seeds", {}).items()}
    p.write_text(json.dumps(ov, ensure_ascii=False, indent=1))
    print(vol, len(old), "→", len(new))
