#!/usr/bin/env python3
"""給每個條目標「傳主」：這一句敘述的是誰的傳（附傳者標其本人）。

做法：
1. 預設＝篇名正規化（武帝紀→曹操、任城王曹彰→曹彰……）。
2. 篇內遇到以「某字某」「某者，」起首的句子，視為附傳開始，傳主改為此人，直到下一個附傳或篇末。
   單字名（如「承字仲嗣」）補姓：先在本篇前文找「?承」的全名，找不到則用篇主之姓。
3. data/zhuan_overrides.json 可人工修正：{"<vol>": {"<末四位或區間>": "人名" 或 ""}}，""＝不算附傳起點（沿用上一位）。
寫入 data/sgz/<vol>.json 與 data/dated/<vol>.json（若有）的「傳主」欄。

用法：python3 scripts/zhuan.py [vol ...] [-v]   （-v 列出每篇的切分點）
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPOUND = ("諸葛", "司馬", "夏侯", "公孫", "太史", "皇甫", "毌丘", "鍾離", "濮陽", "令狐", "東方", "淳于", "諸葛", "上官", "歐陽", "第五", "尉遲")
PIAN_NAME = {
    "武帝紀": "曹操", "文帝紀": "曹丕", "明帝紀": "曹叡", "齊王": "曹芳", "高貴鄉公": "曹髦", "陳留王": "曹奐",
    "先主 劉備": "劉備", "後主 劉禪": "劉禪", "先主子 永": "劉永", "先主子 理": "劉理", "後主太子 璿": "劉璿",
    "先主甘皇后": "甘皇后", "先主穆皇后": "穆皇后（吳氏）", "後主敬哀皇后": "敬哀皇后（張氏）", "後主張皇后": "張皇后",
    "武宣卞皇后": "卞皇后", "文昭甄皇后": "甄皇后", "文德郭皇后": "郭皇后（文德）", "明悼毛皇后": "毛皇后", "明元郭皇后": "郭皇后（明元）",
    "序": "", "作者評價": "", "作者評論": "", "史評": "", "武文世王公傳": "", "方技傳": "",
    "孫堅": "孫堅", "孫策": "孫策",
}
NOT_NAME = set("子弟兄孫父母妻女曰之其而以為於與及時初後先又乃遂各皆是則若即會既因故")
SURNAMES = set("趙錢孫李周吳鄭王馮陳褚衛蔣沈韓楊朱秦尤許何呂施張孔曹嚴華金魏陶姜戚謝鄒喻柏水竇章雲蘇潘葛奚范彭郎魯韋昌馬苗鳳花方俞任袁柳鮑史唐費廉岑薛雷賀倪湯滕殷羅畢郝鄔安常樂于時傅皮卞齊康伍余元卜顧孟平黃和穆蕭尹姚邵湛汪祁毛禹狄米貝明臧計伏成戴談宋茅龐熊紀舒屈項祝董梁杜阮藍閔席季麻強賈路婁危江童顏郭梅盛林刁鍾徐邱駱高夏蔡田樊胡凌霍虞萬支柯管盧莫經房裘繆干解應宗丁宣鄧郁單杭洪包諸左石崔吉鈕龔程嵇邢滑裴陸榮翁荀羊於惠甄麴家封芮羿儲靳汲邴糜松井段富巫烏焦巴弓牧隗山谷車侯宓蓬全郗班仰秋仲伊宮寧仇欒暴甘鈄厲戎祖武符劉景詹束龍葉幸司韶郜黎薊薄印宿白懷蒲邰從鄂索咸籍賴卓藺屠蒙池喬陰鬱胥能蒼雙聞莘黨翟譚貢勞逄姬申扶堵冉宰酈雍卻璩桑桂濮牛壽通邊扈燕冀郟浦尚農溫別莊晏柴瞿閻充慕連茹習宦艾魚容向古易慎戈廖庾終暨居衡步都耿滿弘匡國文寇廣祿闕東歐殳沃利蔚越夔隆師鞏厙聶晁勾敖融冷訾辛闞那簡饒空曾毋沙乜養鞠須豐巢關蒯相查後荊紅游竺權逯蓋益桓公麋閻笮郤譙")


def norm_pian(p):
    if p in PIAN_NAME:
        return PIAN_NAME[p]
    m = re.match(r"^.+?王(曹.+)$", p)            # 任城王曹彰
    if m:
        return m.group(1)
    m = re.match(r"^.+?[王公](?:子)?(.)$", p)     # 豐愍王昂、臨邑殤公子上
    if m and len(p) >= 3:
        return "曹" + m.group(1)
    return p


def surname(n):
    for c in COMPOUND:
        if n.startswith(c):
            return c
    return n[:1]


START = re.compile(r"^(?:[\u4e00-\u9fff]{0,2}?(?:長子|次子|少子|子|弟))?([\u4e00-\u9fff]{1,3}?)(?:者)?，?字[\u4e00-\u9fff]{1,2}[，。]")
START2 = re.compile(r"^([\u4e00-\u9fff]{2,3})者，(?:[^，。]{1,6}人|字)")
REJECT = re.compile(r"^(?:祖父|伯父|叔父|父|兄|[\u4e00-\u9fff]兄)")
BAD_START = set("初時是其後先而又乃遂及會既因故然今凡")


def full_name(given, prior_text, host):
    """單字名補姓：本篇前文有「篇主之姓＋名」或找不到他姓，用篇主之姓；否則用前文最近的「常見姓＋名」。"""
    if len(given) >= 2 and (given[:1] in SURNAMES or given[:2] in COMPOUND):
        return given
    hs = surname(host)
    if (hs + given) in prior_text:
        return hs + given
    best = None
    for c in COMPOUND:
        if (c + given) in prior_text:
            best = c + given
    for m in re.finditer("(.)" + re.escape(given), prior_text):
        if m.group(1) in SURNAMES and m.group(1) not in NOT_NAME:
            best = m.group(1) + given
    return best or hs + given

def assign(vol, ov, verbose=False):
    p = ROOT / "data" / "sgz" / f"{vol}.json"
    d = json.loads(p.read_text())
    vov = ov.get(vol, {})
    fixed = {}
    for k, v in vov.items():
        if k.startswith("_"):
            continue
        if "-" in k:
            a, b = k.split("-")
            for i in range(int(a), int(b) + 1):
                fixed[f"{i:04d}"] = v
        else:
            fixed[k] = v
    cur_pian, host, cur, prior = None, "", "", ""
    out = {}
    for s in d["sentences"]:
        sid = s["id"][-4:]
        if s["pian_no"] != cur_pian:
            cur_pian = s["pian_no"]
            host = norm_pian(s["pian"])
            cur, prior = host, ""
            if verbose:
                print(f"== {vol} {s['pian']} → {host}")
        t = s["text"]
        if sid in fixed:
            if fixed[sid]:
                if fixed[sid] != cur and verbose:
                    print(f"  {sid} [人工] {fixed[sid]} | {t[:30]}")
                cur = fixed[sid]
        elif prior and not s.get("ping"):
            m = None if REJECT.match(t) else (START.match(t) or START2.match(t))
            if m and m.group(1)[0] not in BAD_START:
                name = full_name(m.group(1), prior, host)
                if name != cur:
                    cur = name
                    if verbose:
                        print(f"  {vol} {sid} {name} | {t[:30]}")
        out[s["id"]] = "" if s.get("ping") else cur
        s["傳主"] = out[s["id"]]
        prior += t
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    dp = ROOT / "data" / "dated" / f"{vol}.json"
    if dp.exists():
        dd = json.loads(dp.read_text())
        for r in dd["sentences"]:
            r["傳主"] = out.get(r["id"], "")
        dp.write_text(json.dumps(dd, ensure_ascii=False, indent=1))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    verbose = "-v" in sys.argv
    ovp = ROOT / "data" / "zhuan_overrides.json"
    ov = json.loads(ovp.read_text()) if ovp.exists() else {}
    ov.pop("_說明", None)
    vols = args or sorted(f.stem for f in (ROOT / "data" / "sgz").glob("*.json"))
    for v in vols:
        assign(v, ov, verbose)


if __name__ == "__main__":
    main()
