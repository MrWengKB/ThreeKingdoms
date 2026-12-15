#!/usr/bin/env python3
"""斷年第一遍：按本紀的紀年順序自動推算，再套用人工校訂（overrides）。

用法：python3 scripts/date_auto.py wei01
輸入：data/sgz/<vol>.json、data/eras.json、data/dating/<vol>_overrides.json（可無）
輸出：data/dated/<vol>.json

自動規則只適合本紀這類編年體；列傳以人工斷年為主，程序只負責換算與檢查。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NUMS = {c: i for i, c in enumerate("零一二三四五六七八九")}
GANZHI_STEMS = "甲乙丙丁戊己庚辛壬癸"
GANZHI_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
GANZHI = [GANZHI_STEMS[i % 10] + GANZHI_BRANCHES[i % 12] for i in range(60)]
MONTHS = {"正": 1, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
          "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12}
SEASON_FIRST = {"春": 1, "夏": 4, "秋": 7, "冬": 10}


VARIANT = str.maketrans("靑黄龙兴乌凤宝册玺纪闰", "青黃龍興烏鳳寶冊璽紀閏")


def cn2int(s):
    if s == "元":
        return 1
    if "十" in s:
        a, _, b = s.partition("十")
        return (NUMS[a] if a else 1) * 10 + (NUMS[b] if b else 0)
    if s.startswith("廿"):
        return 20 + (NUMS[s[1:]] if s[1:] else 0)
    return NUMS[s]


def load_eras():
    return json.loads((ROOT / "data" / "eras.json").read_text())["eras"]


def era_year(eras, name, n, prefer=("漢", "魏")):
    cands = [e for e in eras if e["name"] == name]
    cands.sort(key=lambda e: prefer.index(e["dynasty"]) if e["dynasty"] in prefer else 99)
    if not cands:
        return None
    e = cands[0]
    y = e["start"] + n - 1
    return y


NUM = r"(元|[一二三四五六七八九十廿]+)"
MONTH_RE = re.compile(r"(?:^|[，。；年])((?:春|夏|秋|冬)?)(閏)?(正|十一|十二|[一二三四五六七八九十])月")
SEASON_RE = re.compile(r"^(春|夏|秋|冬)[，。]")
DAY_RE = re.compile(r"(?:^|月|，)(" + "|".join(GANZHI) + r")(?:朔|晦)?[，。]")


def auto(vol):
    eras = load_eras()
    own = {"wei": "魏", "shu": "蜀", "wu": "吳"}[re.match(r"[a-z]+", vol).group(0)]
    base_prefer = (own, "漢", "魏", "蜀", "吳", "晉")

    def ey(name, n, t=None, pos=None):
        pref = base_prefer
        if t is not None and pos and t[pos - 1] in "漢魏蜀吳晉":
            pref = (t[pos - 1],) + base_prefer
        return era_year(eras, name, n, prefer=pref)
    era_names = sorted({e["name"] for e in eras}, key=len, reverse=True)
    ERA_RE = re.compile("(" + "|".join(era_names) + ")" + NUM + "年")
    BARE_RE = re.compile(r"^(?:是歲|其)?" + NUM + r"年(?:春|夏|秋|冬|正月|閏|[一二三四五六七八九十]+月|，)")

    d = json.loads((ROOT / "data" / "sgz" / f"{vol}.json").read_text())
    cur_era, cur_year, cur_month, cur_leap, cur_season = None, None, None, False, None
    basis_year = None
    cur_pref = None
    out = []
    ov_path = ROOT / "data" / "dating" / f"{vol}_overrides.json"
    ov = json.loads(ov_path.read_text()) if ov_path.exists() else {"rules": []}
    seeds = ov.get("seeds", {})
    cur_pian = None
    for s in d["sentences"]:
        t = s["text"].translate(VARIANT)  # 異體字、簡體字：卷20 作「靑龍」，部分卷混入簡體（龙、黄、兴等）
        if s["pian_no"] != cur_pian:
            # 新的一篇（列傳中的另一人）：紀年主線歸零，不承接上一篇
            if cur_pian is not None:
                cur_era, cur_year, cur_month, cur_leap, cur_season, basis_year, cur_pref = None, None, None, False, None, None, None
            cur_pian = s["pian_no"]
        sd = seeds.get(s["id"][-4:])
        if sd:
            # 人工指定主線年號（列傳開頭常無年號，後文只寫「N年」）
            cur_era, cur_pref = sd[0], sd[2] if len(sd) > 2 else None
            cur_year = era_year(eras, cur_era, sd[1], prefer=((cur_pref,) if cur_pref else ()) + base_prefer)
            cur_month, cur_leap, cur_season = None, False, None
            basis_year = f"本句（主線年號{cur_era}，{sd[1]}年）"
        if s.get("ping"):
            rec = {k: s[k] for k in ("id", "para", "pian", "text", "segs", "pei")}
            rec["傳主"] = s.get("傳主", "")
            rec.update({"原文紀年": "", "公元年": None, "季": "", "月": None, "閏": False, "日": "",
                        "依據": "陳壽評語，不繫年", "可信度": "", "歸類": "評"})
            out.append(rec)
            continue
        rec = {k: s[k] for k in ("id", "para", "pian", "text", "segs", "pei")}
        rec["傳主"] = s.get("傳主", "")
        rec.update({"原文紀年": "", "公元年": None, "季": "", "月": None, "閏": False, "日": "",
                    "依據": "", "可信度": ""})
        ms = list(ERA_RE.finditer(t))
        m = ms[-1] if (ms and "改" in t) else (ms[0] if ms else None)
        bm = BARE_RE.search(t)
        flash = t.startswith("初，") and m is not None
        if flash:
            # 追敘：本句用所記年份，不改變主線紀年
            rec["原文紀年"] = m.group(0)
            rec["公元年"] = ey(m.group(1), cn2int(m.group(2)), t, m.start())
            rec["可信度"] = "明確"
            rec["依據"] = f"追敘，本句「{m.group(0)}」"
            out.append(rec)
            continue
        if m and (t.index(m.group(0)) < 12 or "改" in t):
            cur_era = m.group(1)
            cur_year = ey(cur_era, cn2int(m.group(2)), t, m.start())
            cur_pref = t[m.start() - 1] if m.start() and t[m.start() - 1] in "漢魏蜀吳晉" else None
            cur_month, cur_leap, cur_season = None, False, None
            rec["原文紀年"] = m.group(0)
            basis_year = f"本句「{m.group(0)}」"
            rec["可信度"] = "明確"
        elif bm and cur_era:
            n = cn2int(bm.group(1))
            cur_year = era_year(eras, cur_era, n, prefer=((cur_pref,) if cur_pref else ()) + base_prefer)
            cur_month, cur_leap, cur_season = None, False, None
            label = bm.group(1) + "年"
            rec["原文紀年"] = label
            basis_year = f"本句「{label}」（承上文年號{cur_era}）"
            rec["可信度"] = "明確"
        elif t.startswith("明年") and cur_year:
            cur_year += 1
            cur_month, cur_leap, cur_season = None, False, None
            basis_year = "「明年」承上文推算"
            rec["可信度"] = "推定"
        else:
            rec["可信度"] = "明確" if cur_year else ""
        mm = MONTH_RE.search("，" + t[:14])
        if re.match(r"^閏月", t):
            cur_leap = True
        elif mm:
            cur_month = MONTHS[mm.group(3)]
            cur_leap = bool(mm.group(2))
            cur_season = "春夏秋冬"[(cur_month - 1) // 3]
        else:
            sm = re.search(r"(?:^|年)(春|夏|秋|冬)[，。]", t[:10])
            if sm:
                cur_month, cur_season = None, sm.group(1)
        dm = DAY_RE.search(t[:12])
        if dm:
            rec["日"] = dm.group(1)
        rec["公元年"] = cur_year
        rec["月"] = cur_month
        rec["季"] = cur_season or ""
        rec["閏"] = cur_leap
        if basis_year:
            rec["依據"] = basis_year if rec["原文紀年"] or t.startswith("明年") else "承上文" + basis_year.replace("本句", "").replace("（承上文年號", "（年號")
        out.append(rec)

    apply_overrides(out, ov)
    return d, out


def expand_ids(spec, ids):
    """'0001-0012' 或 '0005' → 句子 id 列表（按該卷 id 尾碼）。"""
    a, _, b = spec.partition("-")
    b = b or a
    return [i for i in ids if a <= i[-4:] <= b]


def apply_overrides(out, ov):
    ids = [r["id"] for r in out]
    by = {r["id"]: r for r in out}
    for rule in ov["rules"]:
        for sid in expand_ids(rule["ids"], ids):
            r = by[sid]
            for k, v in rule.items():
                if k in ("ids", "note"):
                    continue
                r[k] = v


if __name__ == "__main__":
    vol = sys.argv[1]
    d, out = auto(vol)
    meta = {k: d[k] for k in ("juan", "vol", "book", "book_no", "juan_label", "title")}
    od = ROOT / "data" / "dated"
    od.mkdir(parents=True, exist_ok=True)
    (od / f"{vol}.json").write_text(json.dumps({**meta, "sentences": out, "pei": d["pei"]},
                                               ensure_ascii=False, indent=1))
    if "-v" in sys.argv:
        for r in out:
            print(r["id"][-4:], r["公元年"], r["季"], (("閏" if r["閏"] else "") + str(r["月"])) if r["月"] else "-",
                  r["日"] or "", r["可信度"], "|", r["text"][:40], "|", r["依據"])
