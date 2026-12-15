#!/usr/bin/env python3
"""生成檢索用的「簡繁異體擴展表」data/fold_map.json（需 pip install opencc，只在更新字表時跑）。

做法：把語料（data/dated、data/sgz、data/tongjian）出現的每個漢字，單字轉成簡體；
另加手工異體字。只收一對一的單字映射，檢索時對查詢與索引用同一張表，不改動網站顯示的原文。
build_site.py 讀取本表，輸出 js/fold.js。
"""
import json
from pathlib import Path
import opencc

ROOT = Path(__file__).resolve().parent.parent
t2s = opencc.OpenCC("t2s")
jp = opencc.OpenCC("jp2t")

# 純異體（左 → 右為通行正體）：互通，雙向
VARIANT = {
    "劒": "劍", "甞": "嘗", "爲": "為", "羣": "群", "衆": "眾", "峯": "峰", "啓": "啟", "汙": "污", "歎": "嘆",
    "竝": "並", "綫": "線", "鬭": "鬥", "鬦": "鬥", "覩": "睹", "説": "說", "鋭": "銳", "旣": "既", "氷": "冰",
    "呉": "吳", "鑒": "鑑", "兑": "兌", "戸": "戶", "鷄": "雞", "賎": "賤", "徧": "遍", "彊": "強", "叄": "參",
    "裡": "裏", "麤": "粗", "秖": "祇", "廼": "迺", "麯": "麴",
}
# 簡化合併（正體 → 簡體）：只單向。輸入簡體字才擴展到各正體；輸入正體字只命中其本身（及其異體）
MERGE = {"於": "于", "裏": "里", "迺": "乃", "臺": "台", "麴": "曲", "祇": "只", "粗": "粗", "覩": "睹",
         "戶": "户", "並": "并", "併": "并", "麤": "粗", "鑑": "鉴", "兌": "兑"}


def corpus_chars():
    cs = set()
    for sub in ("dated", "sgz"):
        for f in (ROOT / "data" / sub).glob("*.json"):
            v = json.loads(f.read_text())
            for r in v["sentences"]:
                cs.update(r["text"])
                cs.update(r.get("傳主") or "")
            for p in v["pei"].values():
                cs.update(p["text"])
    cs.update(json.dumps(json.loads((ROOT / "data" / "tongjian" / "years.json").read_text()), ensure_ascii=False))
    return {c for c in cs if "㐀" <= c <= "鿿" or "豈" <= c <= "﫿" or "\U00020000" <= c <= "\U0002fa1f"}


def main():
    chars = corpus_chars() | set(VARIANT) | set(VARIANT.values()) | set(MERGE)
    S = {}  # 正體 → 簡體
    for c in sorted(chars):
        for cand in (t2s.convert(c), t2s.convert(jp.convert(c))):
            if cand != c and len(cand) == 1:
                S[c] = cand
                break
    S.update({k: v for k, v in MERGE.items() if k != v})
    # 日式異體（jp2t 改變而 t2s 不改的）也算純異體
    var = dict(VARIANT)
    for c in chars:
        j = jp.convert(c)
        if j != c and len(j) == 1 and c not in var and c not in S:
            var[c] = j
    canon = lambda c: var.get(c, c)
    groups = {}
    for c in chars | set(S.values()):
        groups.setdefault(canon(c), set()).add(c)
    rev = {}
    for t, sm in S.items():
        rev.setdefault(sm, set()).add(canon(t))
    exp = {}
    for c in chars | set(S.values()):
        alts = set(groups.get(canon(c), {c}))
        trad = canon(c) in S or c in S
        if not trad:  # 簡體（或無簡繁之分）字：擴展到所有化為它的正體及其異體
            for t in rev.get(c, ()):
                alts |= groups.get(t, {t})
        if len(alts) > 1:
            exp[c] = c + "".join(sorted(alts - {c}, key=ord))
    (ROOT / "data" / "fold_map.json").write_text(json.dumps(exp, ensure_ascii=False, sort_keys=True, indent=0))
    print(len(exp), "字")


if __name__ == "__main__":
    main()
