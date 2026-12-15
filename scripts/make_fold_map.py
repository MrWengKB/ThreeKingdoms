#!/usr/bin/env python3
"""生成檢索用的「簡繁異體摺疊表」data/fold_map.json（需 pip install opencc，只在更新字表時跑）。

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

# 手工異體／俗體（左 → 右，右為摺疊後的代表字，已是簡體或本身無簡繁之分）
MANUAL = {
    "劒": "剑", "劍": "剑", "甞": "尝", "嘗": "尝", "於": "于", "裡": "里", "裏": "里", "羣": "群",
    "衆": "众", "峯": "峰", "啓": "启", "啟": "启", "叄": "三", "叁": "三", "𠂇": "有",
    "戶": "户", "戸": "户", "户": "户", "汙": "污", "污": "污", "纔": "才", "才": "才", "歎": "叹", "嘆": "叹",
    "並": "并", "併": "并", "竝": "并", "亙": "亘", "亘": "亘", "豫": "豫", "兇": "凶", "凶": "凶",
    "淩": "凌", "凌": "凌", "陵": "陵", "綫": "线", "線": "线", "麤": "粗", "粗": "粗", "秖": "只", "祇": "只",
    "迺": "乃", "廼": "乃", "徧": "遍", "遍": "遍", "偏": "偏", "異": "异", "异": "异", "鬭": "斗", "鬥": "斗",
    "鬦": "斗", "閒": "间", "間": "间", "覩": "睹", "睹": "睹", "詣": "诣", "毀": "毁", "毁": "毁",
    "遊": "游", "游": "游", "獸": "兽", "兽": "兽", "鷄": "鸡", "雞": "鸡", "韓": "韩", "辟": "辟",
    "強": "强", "彊": "强", "强": "强", "强": "强", "歸": "归", "皈": "归", "銳": "锐", "鋭": "锐",
    "賊": "贼", "賎": "贱", "賤": "贱", "說": "说", "説": "说", "既": "既", "旣": "既", "冰": "冰", "氷": "冰",
    "吳": "吴", "呉": "吴", "沈": "沈", "瀋": "沈", "臺": "台", "颱": "台", "台": "台", "檯": "台",
    "鑑": "鉴", "鑒": "鉴", "糧": "粮", "粮": "粮", "麴": "曲", "麯": "曲", "曲": "曲", "兌": "兑", "兑": "兑",
}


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
    fold = {}
    for c in sorted(corpus_chars()):
        for cand in (t2s.convert(c), t2s.convert(jp.convert(c))):
            if cand != c and len(cand) == 1:
                fold[c] = cand
                break
    for k, v in MANUAL.items():
        if k != v:
            fold[k] = v
    # 簡體字若在表中是 key（如「后」不動）則不處理；保證表為一層（鍵不再是值的鍵）
    for k in list(fold):
        v = fold[k]
        while v in fold and fold[v] != v:
            v = fold[v]
        fold[k] = v
    (ROOT / "data" / "fold_map.json").write_text(json.dumps(fold, ensure_ascii=False, sort_keys=True, indent=0))
    print(len(fold), "字")


if __name__ == "__main__":
    main()
