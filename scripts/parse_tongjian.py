#!/usr/bin/env python3
"""把維基文庫《資治通鑑》卷五十八至八十一按公元年切開。

輸出 data/tongjian/years.json：{年: {"label": 年號紀年, "ganzhi": 干支, "juan": [卷次], "paras": [{"juan": n, "text": ...}]}}
維基文庫編者小注 {{*|…}}、內部連結、繁簡轉換標記一律剝除；本子不含胡三省注。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources" / "tongjian"
DIG = {c: str(i) for i, c in enumerate("〇一二三四五六七八九")}
DIG["零"] = "0"


def cn_juan(n):
    d = "零一二三四五六七八九"
    t, u = divmod(n, 10)
    return ("" if t == 1 else d[t]) + "十" + (d[u] if u else "") if n >= 10 else d[n]


def strip(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"<ref[^>]*?/>|<ref.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    for _ in range(3):
        t = re.sub(r"\{\{\*\|[^{}]*\}\}", "", t)
        t = re.sub(r"\{\{[^{}|]*\|([^{}|]*)\}\}", r"\1", t)
        t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"-\{([^}]*)\}-", r"\1", t)
    t = t.replace("'''", "")
    t = t.replace("*[月忍]*", "䏰")  # 底本拼字：朐䏰
    return t.strip()


def head_year(h):
    m = re.search(r"[公西]元\s*([0-9〇零一二三四五六七八九]{3})", h)
    if not m:
        return None
    return int("".join(DIG.get(c, c) for c in m.group(1)))


def head_label(h):
    raw = re.sub(r"=", "", h).strip()
    raw = re.sub(r"\{\{YL\|([^}|]*)[^}]*\}\}", r"\1", raw)
    raw = raw.replace("{{*|", "（")
    gz = re.search(r"([甲乙丙丁戊己庚辛壬癸](?:-\{)?[子丑寅卯辰巳午未申酉戌亥])", raw)
    lab = re.split(r"[（({]", raw)[0]
    lab = re.sub(r"^(孝[靈獻]皇帝[甲乙丙丁戊己庚辛壬癸]?|世祖文皇帝|世祖武皇帝[上中下之]*|烈祖明皇帝[上中下之]*|[邵元]陵厲公[上中下之]*|高貴鄉公[上中下之]*|元皇帝[上中下之]*)", "", lab).strip()
    return lab, (gz.group(1).replace("-{", "") if gz else "")


def main():
    years = {}
    for n in range(58, 82):
        t = (SRC / f"juan{n:03d}.wiki").read_text()
        t = t.split("==校改記==")[0]
        # 剝除頁尾導航模板（可跨多行）、分類與作品標籤
        t = re.sub(r"\{\{\s*footer.*?\n\}\}", "", t, flags=re.S | re.I)
        t = re.sub(r"\[\[\s*category\s*:[^\]]*\]\]", "", t, flags=re.I)
        t = re.sub(r"^\{\{[^{}\n]*作品\}\}\s*$", "", t, flags=re.M)
        # 維基文庫編者加的段號，如 '''12'''
        t = re.sub(r"^'{3}\d+'{3}[\s　]*", "", t, flags=re.M)
        cur = None
        for block in re.split(r"\n\s*\n", t):
            block = block.strip()
            for line in block.split("\n"):
                line = line.strip()
                if not line:
                    continue
                y = head_year(line) if len(line) < 70 else None
                if line.startswith("=") or y:
                    if y:
                        cur = y
                        lab, gz = head_label(line)
                        e = years.setdefault(y, {"label": lab, "ganzhi": gz, "juan": [], "paras": []})
                        if n not in e["juan"]:
                            e["juan"].append(n)
                    continue
                if cur is None or line.startswith(("{{", "[[資治通鑑", "__", "【", "[[Category")):
                    continue
                txt = strip(line)
                if txt and not txt.startswith("資治通鑑"):
                    years[cur]["paras"].append({"juan": n, "text": txt})
    for y, e in years.items():
        e["juan_label"] = "、".join(f"卷{cn_juan(j)}" for j in e["juan"])
    out = ROOT / "data" / "tongjian"
    out.mkdir(parents=True, exist_ok=True)
    (out / "years.json").write_text(json.dumps({str(k): years[k] for k in sorted(years)}, ensure_ascii=False, indent=1))
    missing = [y for y in range(181, 281) if y not in years]
    print(len(years), "年；缺：", missing)
    for y in (184, 208, 220, 263, 280):
        e = years[y]
        print(y, e["label"], e["ganzhi"], e["juan_label"], len(e["paras"]), "段")


if __name__ == "__main__":
    main()
