#!/usr/bin/env python3
"""從 data/ 生成靜態網站：index.html、years/*.html、juan/*.html。

用法：python3 scripts/build_site.py
"""
import html
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIRST, LAST = 184, 280
GA_ID = "G-LVJJ4GY9FC"
STEMS, BRANCHES = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
DIGITS = "〇一二三四五六七八九"
MONTH_NAMES = {1: "正月", 11: "十一月", 12: "十二月"}
SEASON_START = {"春": 1, "夏": 4, "秋": 7, "冬": 10}
DYN_GROUPS = [("漢／魏／晉", ("漢", "魏", "晉")), ("蜀", ("蜀",)), ("吳", ("吳",))]

esc = html.escape


FANLI = [
    "<b>底本。</b>《三國志》用維基文庫《三國志（維基文庫點校本）》六十五卷，并裴松之注，繁體，新式標點；二〇二六年十二月取為快照，全程不換，以免條目編號錯亂。點校異文取正文，異文別存。《資治通鑑》用維基文庫本，無胡三省注，取卷五十八（漢靈帝光和四年）至卷八十一（晉武帝太康元年）。",
    "<b>宗旨。</b>以陳壽正文為主，逐條標注公元年，按年重排，每年一頁；頁下附《通鑑》同年之文，以資對讀。",
    "<b>斷年之序。</b>本條或上文有紀年者，據以換算；無者，先求本書互見，即他紀他傳所記同事之年；互見不得，次考《後漢書》《晉書》《資治通鑑》；猶不得，乃參裴注及今人考訂。每條皆注所據，以備覆核。",
    "<b>繫年可信度。</b>分三等：<b>明確</b>，本條或緊鄰上文有年號紀年；<b>推定</b>，由「明年」「頃之」等相對時間、互見或他書推算；<b>存疑</b>，僅能估其範圍，或諸書抵牾，姑繫最近似之年，依據中具列範圍與理由。數條合為一段者，取其中最低一等。",
    "<b>年號與公元。</b>以年號之年當公元之年，不按日月折算。如建安十三年十二月，雖已入公曆二〇九年，仍繫二〇八年。改元之年，新舊年號同繫一年，如二二〇年兼建安二十五年、延康元年、黃初元年。年號換算以漢、魏、蜀、吳、晉年號表為準，同名年號（如建興、甘露）從本卷所屬之國。",
    "<b>景初曆。</b>魏明帝景初元年（二三七）改用景初曆，以建丑之月為正月，至景初三年復用夏正。其間魏方記事所書月份，照錄原文，不改算為夏正月份。",
    "<b>跨年之事。</b>一條涉及數年者，如「在郡十年」，繫於起始之年，依據中注明。",
    "<b>前史、後記。</b>中平元年（一八四）以前之家世、出身，入「前史」；太康元年（二八〇）以後之事，入「後記」。能定確年者仍記其年，頁內按年排列，年份不明者殿後。",
    "<b>評語。</b>陳壽「評曰」及傳前序論不繫年，不入年份頁，見於原傳頁。",
    "<b>條目。</b>原文先以「。」「！」「？」斷為小句，再合為條目：一段對話、一篇詔表書信為一條；裴注所在之處不斷句。年份頁、前史、後記中，同篇相鄰、同年同月（或月份皆不明）、同一傳主之條目，合為一段顯示，仍逐條繫年。",
    "<b>排序。</b>同年之內，以月為序，閏月次於本月；只知季節者，列該季之首；月、季皆不明者，列於年末。同月之內，依原傳先後。",
    "<b>傳主。</b>每段之前標其傳主。合傳按各人分篇；附傳之子孫或他人，如〈曹真傳〉之曹爽、〈孫靜傳〉之孫瑜、〈公孫度傳〉之公孫淵，標其本人；「子某嗣」一類數語帶過者，仍標本傳之人。",
    "<b>裴注。</b>裴注夾於正文之中，今隨所接之句，以「注」字按鈕標出，點之彈出注文。裴注不作斷年第一依據，引書與正文抵牾者，從正文。",
    "<b>通鑑對照。</b>《通鑑》以魏為正統紀年，年份頁所附即其同年之文，注明卷次。頁首並列漢／魏／晉、蜀、吳三方年號。",
    "<b>異同兩存。</b>《三國志》與《通鑑》繫年不同者，如司馬光於《考異》中改定之年，兩存其說，不強為一。標示差異之事，尚在整理。",
    "<b>原傳。</b>每卷另有原傳頁，按原文次第排列，各條附所繫之年，點之可至年份頁；年份頁每條之出處，點之可回原傳。未斷年之卷，原傳頁暫只有原文與裴注。",
    "<b>題字。</b>題字集漢隸：三取〈乙瑛碑〉，國取〈華山廟碑〉，志取〈曹全碑〉，編取婁機《漢隸字源》，年取〈乙瑛碑〉。網頁圖標用〈曹全碑〉之「志」字。",
    "<b>錯誤。</b>斷年由 Claude 推定，經人工抽查，難免訛誤，覽者正之。",
]


def ganzhi(y):
    return STEMS[(y - 4) % 10] + BRANCHES[(y - 4) % 12]


def cn_num(n):
    if n == 1:
        return "元"
    if n < 10:
        return DIGITS[n]
    t, u = divmod(n, 10)
    return ("" if t == 1 else DIGITS[t]) + "十" + (DIGITS[u] if u else "")


def cn_ord(n):
    return "一" if n == 1 else cn_num(n)


def cn_plain(n):
    return "元" if n == 1 else cn_num(n)


def month_label(r):
    if r.get("月"):
        m = r["月"]
        name = MONTH_NAMES.get(m) or (DIGITS[m] + "月" if m < 10 else "十月")
        return ("閏" if r.get("閏") else "") + name
    if r.get("季"):
        return r["季"] + "（月份不明）"
    return "月份不明"


def sort_key(r):
    if r.get("月"):
        return r["月"] + (0.5 if r.get("閏") else 0)
    if r.get("季"):
        return SEASON_START[r["季"]] - 0.5
    return 99


def era_labels(eras, y):
    out = {}
    for label, dyns in DYN_GROUPS:
        names = [f"{e['dynasty'] if len(dyns) > 1 else ''}{e['name']}{cn_num(y - e['start'] + 1)}年"
                 for e in eras if e["dynasty"] in dyns and e["start"] <= y <= e["end"]]
        out[label] = "、".join(names) if names else "—"
    return out


def ga():
    return f"""<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>"""


CAPTION = "題字集漢隸：三（乙瑛碑）・國（華山廟碑）・志（曹全碑）・編（婁機《漢隸字源》）・年（乙瑛碑）"


def page(title, body, depth, extra_head="", hero=False):
    pre = "../" * depth
    TAG = '<span class="tag">陳壽《三國志》逐句繫年・附《資治通鑑》對照</span>'
    header = ("" if hero else
              f'<header class="site"><a class="brand img" href="{pre}index.html"><img src="{pre}images/title-small.png" alt="三國志編年" width="220" height="34"></a>{TAG}<a class="srch" href="{pre}search.html">檢索</a></header>')
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="icon" href="{pre}favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Shippori+Mincho&text=%E6%9B%B0&display=swap">
<link rel="stylesheet" href="{pre}style.css">
{ga()}
{extra_head}
</head>
<body>
{header}
<main>
{body}
</main>
<footer class="site"><a href="{pre}search.html">檢索</a>・<a href="{pre}fanli.html">凡例</a>・{CAPTION}。<br>底本：維基文庫《三國志》（維基文庫點校本）、《資治通鑑》。斷年由 Claude 推定，經人工抽查，或有錯誤。</footer>
<div id="pei-pop" class="pei-pop" role="dialog" aria-modal="false" hidden><button class="close" aria-label="關閉">×</button><div class="pei-src"></div><div class="pei-body"></div></div>
<script src="{pre}js/main.js"></script>
</body>
</html>
"""


def seg_html(r):
    """條目文字：各小句之後接該處的裴注按鈕。"""
    segs = r.get("segs") or [{"text": r["text"], "pei": r["pei"]}]
    return "".join(esc(sg["text"]) + "".join(pei_button(p) for p in sg["pei"]) for sg in segs)


def pei_button(pid):
    return f'<button class="pei" data-pei="{pid}" title="裴注">注</button>'


def pei_json(pei, ids):
    data = {p: pei[p]["text"] for p in ids if p in pei}
    return '<script type="application/json" id="pei-data">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def conf_badge(c):
    cls = {"明確": "c-sure", "推定": "c-infer", "存疑": "c-doubt"}.get(c, "c-none")
    return f'<span class="conf {cls}" title="繫年可信度：{esc(c or "—")}">{esc(c or "—")}</span>'


def legend():
    return (f'<p class="legend">繫年可信度：{conf_badge("明確")} 原文或緊鄰上文有紀年　{conf_badge("推定")} 由相對時間、互見或他書推算'
            f'　{conf_badge("存疑")} 只能估範圍或記載矛盾</p>')


CONF_RANK = {"明確": 0, "推定": 1, "存疑": 2}


def group_rows(rows, label=month_label):
    """把同一篇原文相鄰、同年同月（或同為月份不明）、同日的條目合成一段顯示。資料仍逐句繫年。"""
    groups = []
    for r in rows:
        g = groups[-1] if groups else None
        last = g[-1] if g else None
        if (last and last["_vol"] == r["_vol"] and last.get("pian") == r.get("pian")
                and r["_order"] == last["_order"] + 1 and last.get("公元年") == r.get("公元年")
                and label(last) == label(r) and (last.get("日") or "") == (r.get("日") or "")
                and last.get("傳主") == r.get("傳主")):
            g.append(r)
        else:
            groups.append([r])
    return groups


def sentence_li(rs, vol_meta, depth):
    if isinstance(rs, dict):
        rs = [rs]
    r = rs[0]
    pre = "../" * depth
    src = f'{vol_meta["book"]}{cn_ord(vol_meta["book_no"])}・{r["pian"]}'
    body = seg_html(r) + "".join(f'<span class="anchor" id="{x["id"]}"></span>' + seg_html(x) for x in rs[1:])
    bases = []
    for x in rs:
        b = x.get("依據") or ""
        if b and b not in bases:
            bases.append(b)
    basis = esc("；".join(bases))
    conf = max((x.get("可信度") for x in rs), key=lambda c: CONF_RANK.get(c, 3))
    day = f'<span class="day">{esc(r["日"])}</span>' if r.get("日") else ""
    who = f'<span class="who">{esc(r["傳主"])}</span>' if r.get("傳主") else ""
    sid = r["id"] if len(rs) == 1 else f'{r["id"]}–{rs[-1]["id"][-4:]}'
    return f"""<li class="sent" id="{r['id']}">
<p class="text">{who}{body}</p>
<p class="meta"><a class="src" href="{pre}juan/{vol_meta['vol']}.html#{r['id']}">{esc(src)}</a>{day}{conf_badge(conf)}<span class="sid">{sid}</span></p>
<p class="basis">依據：{basis}</p>
</li>"""


def load():
    eras = json.loads((ROOT / "data" / "eras.json").read_text())["eras"]
    tj = json.loads((ROOT / "data" / "tongjian" / "years.json").read_text())
    vols = []
    for f in sorted((ROOT / "data" / "dated").glob("*.json")):
        vols.append(json.loads(f.read_text()))
    dated = {v["vol"] for v in vols}
    raw_vols = [json.loads(f.read_text()) for f in sorted((ROOT / "data" / "sgz").glob("*.json"))
                if f.stem not in dated]
    titles = json.loads((ROOT / "data" / "juan_titles.json").read_text())
    for v in vols + raw_vols:
        v["title"] = titles[f"{v['juan']:02d}"]
    return eras, tj, vols, raw_vols


def year_code(r):
    """檢索索引中的年份：整數＝年份頁；'q' 前史；'h' 後記；0 不繫年（評）。"""
    y = r.get("公元年")
    cat = r.get("歸類")
    if cat == "評":
        return 0
    if cat == "前史" or (y is not None and y < FIRST):
        return "q"
    if y is not None and y > LAST:
        return "h"
    return y if y is not None else 0


def build_search(vols, raw_vols, meta, pei_all):
    """預先建好檢索索引：js/idx/<卷>.json（逐卷）、js/idx/manifest.json、js/fold.js（簡繁異體摺疊表）。
    索引存原文；簡繁、異體由瀏覽器把查詢字擴展成字集（window.EXP）再比對，不改動索引。"""
    out = ROOT / "js" / "idx"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.json"):
        f.unlink()
    manifest = []
    for v in vols + raw_vols:
        m = meta[v["vol"]]
        pians = []
        ents = []
        for r in v["sentences"]:
            if r["pian"] not in pians:
                pians.append(r["pian"])
            pei = "\n".join(pei_all[p]["text"] for p in r["pei"] if p in pei_all)
            ents.append([r["id"], year_code(r) if "公元年" in r or "歸類" in r else None,
                         r["text"], pei, r.get("傳主") or "", pians.index(r["pian"]), r.get("依據") or ""])
        data = {"vol": v["vol"], "label": f'{m["book"]}{cn_ord(m["book_no"])}', "title": m["title"], "pians": pians, "e": ents}
        (out / f'{v["vol"]}.json').write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        manifest.append(v["vol"])
    (out / "manifest.json").write_text(json.dumps(manifest))
    fold_path = ROOT / "data" / "fold_map.json"
    fold = json.loads(fold_path.read_text()) if fold_path.exists() else {}
    (ROOT / "js" / "fold.js").write_text("window.EXP=" + json.dumps(fold, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + ";\n")

    mode_tip = "輸入繁體字只找該字（及其異體，如「劍／劒」「嘗／甞」）；輸入簡體字則連對應的各繁體字一併找，如「后」可找到「后」「後」，「後」只找「後」；多個詞以空格分隔，須同時出現於同一條。"
    body = f"""<nav class="yearnav"><a href="index.html">年份索引</a><a href="fanli.html">凡例</a><span></span></nav>
<h1>檢索</h1>
<form id="sform" class="sform" role="search" onsubmit="return false">
<div class="smodes" role="radiogroup" aria-label="檢索範圍">
<label><input type="radio" name="scope" value="text" checked> 原文<small>三國志正文與裴注，點結果到原傳頁</small></label>
<label><input type="radio" name="scope" value="year"> 年表<small>各年頁的條目，含傳主與斷年依據</small></label>
</div>
<input id="sq" class="sq" type="search" inputmode="search" enterkeyhint="search" placeholder="輸入關鍵字，如：赤壁、諸葛亮 司馬懿" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="檢索關鍵字">
</form>
<p class="shint">{mode_tip}</p>
<p id="sstat" class="sstat" aria-live="polite"></p>
<ol id="sres" class="sres"></ol>
<p><button id="smore" class="smore" hidden>顯示更多</button></p>
<noscript><p>檢索需要啟用 JavaScript。</p></noscript>"""
    (ROOT / "search.html").write_text(page("檢索・三國志編年", body, 0,
        extra_head='<script src="js/fold.js" defer></script><script src="js/search.js" defer></script>'))
    return sum(f.stat().st_size for f in out.glob("*.json"))


def build():
    eras, tj, vols, raw_vols = load()
    by_year = defaultdict(list)
    qianshi, houji = [], []
    pei_all, meta = {}, {}
    for v in vols:
        m = {k: v[k] for k in ("vol", "book", "book_no", "juan_label", "title")}
        meta[v["vol"]] = m
        pei_all.update(v["pei"])
        for order, r in enumerate(v["sentences"]):
            r = dict(r, _vol=v["vol"], _order=order)
            y = r.get("公元年")
            cat = r.get("歸類")
            if cat == "評":
                continue
            if cat == "前史" or (y is not None and y < FIRST):
                qianshi.append(r)
            elif y is not None and y > LAST:
                houji.append(r)
            elif y is not None:
                by_year[y].append(r)
            else:
                raise SystemExit(f"{r['id']} 沒有公元年，也未歸入前史：存疑句須填最可能的年份")

    (ROOT / "years").mkdir(exist_ok=True)
    (ROOT / "juan").mkdir(exist_ok=True)

    # ---- 年份頁 ----
    for y in range(FIRST, LAST + 1):
        rows = sorted(by_year.get(y, []), key=lambda r: (sort_key(r), r["_vol"], r["_order"]))
        labels = era_labels(eras, y)
        prev_link = f'<a href="{y-1}.html">← {y-1}</a>' if y > FIRST else '<a href="qianshi.html">← 前史</a>'
        next_link = f'<a href="{y+1}.html">{y+1} →</a>' if y < LAST else '<a href="houji.html">後記 →</a>'
        nav = f'<nav class="yearnav">{prev_link}<a href="../index.html">年份索引</a>{next_link}</nav>'
        era_html = "".join(f'<div><dt>{k}</dt><dd>{esc(v)}</dd></div>' for k, v in labels.items())
        parts = [nav, f'<h1>{y} 年 <span class="gz">{ganzhi(y)}</span></h1>', f'<dl class="eras">{era_html}</dl>']
        parts.append('<section class="sgz"><h2>三國志</h2>')
        parts.append(legend())
        parts.append('<label class="toggle"><input type="checkbox" id="show-basis" checked> 顯示斷年依據</label>')
        if rows:
            cur = None
            parts.append("<ol class=\"sents\">")
            for g in group_rows(rows):
                ml = month_label(g[0])
                if ml != cur:
                    parts.append(f'</ol><h3 class="month">{ml}</h3><ol class="sents">')
                    cur = ml
                parts.append(sentence_li(g, meta[g[0]["_vol"]], 1))
            parts.append("</ol>")
        else:
            parts.append('<p class="empty">已完成斷年的各卷中，本年尚無條目。</p>')
        parts.append("</section>")
        t = tj.get(str(y))
        if t:
            paras = "".join(f"<p>{esc(p['text'])}</p>" for p in t["paras"])
            parts.append(f'<section class="tj"><h2>資治通鑑 <span class="juan">{t["juan_label"]}・{esc(t["label"])}</span></h2>{paras}</section>')
        parts.append(nav)
        pids = [p for r in rows for p in r["pei"]]
        body = "\n".join(parts) + pei_json(pei_all, pids)
        (ROOT / "years" / f"{y}.html").write_text(page(f"{y}年（{ganzhi(y)}）・三國志編年", body, 1))

    # ---- 前史 ----
    qs = sorted(qianshi, key=lambda r: (r["公元年"] is None, r["公元年"] or 0, r["_vol"], r["_order"]))
    parts = ['<nav class="yearnav"><a href="../index.html">年份索引</a><a href="184.html">184 →</a></nav>',
             "<h1>前史 <span class=\"gz\">184 年以前</span></h1>",
             legend(),
             '<label class="toggle"><input type="checkbox" id="show-basis" checked> 顯示斷年依據</label>']
    cur = "init"
    parts.append('<ol class="sents">')
    for g in group_rows(qs):
        r = g[0]
        lab = f'{r["公元年"]} 年（{ganzhi(r["公元年"])}）' if r["公元年"] else "年份不明"
        if lab != cur:
            parts.append(f'</ol><h3 class="month">{lab}</h3><ol class="sents">')
            cur = lab
        parts.append(sentence_li(g, meta[r["_vol"]], 1))
    parts.append("</ol>")
    body = "\n".join(parts) + pei_json(pei_all, [p for r in qs for p in r["pei"]])
    (ROOT / "years" / "qianshi.html").write_text(page("前史・三國志編年", body, 1))

    # ---- 後記（280 年以後）----
    hj = sorted(houji, key=lambda r: (r["公元年"], r["_vol"], r["_order"]))
    parts = [f'<nav class="yearnav"><a href="{LAST}.html">← {LAST}</a><a href="../index.html">年份索引</a><span></span></nav>',
             f"<h1>後記 <span class=\"gz\">{LAST} 年以後</span></h1>",
             legend(),
             '<label class="toggle"><input type="checkbox" id="show-basis" checked> 顯示斷年依據</label>']
    cur = "init"
    parts.append('<ol class="sents">')
    for g in group_rows(hj):
        r = g[0]
        lab = f'{r["公元年"]} 年（{ganzhi(r["公元年"])}）'
        if lab != cur:
            parts.append(f'</ol><h3 class="month">{lab}</h3><ol class="sents">')
            cur = lab
        parts.append(sentence_li(g, meta[r["_vol"]], 1))
    parts.append("</ol>")
    if not hj:
        parts.append('<p class="empty">已完成斷年的各卷中，尚無 280 年以後的條目。</p>')
    body = "\n".join(parts) + pei_json(pei_all, [p for r in hj for p in r["pei"]])
    (ROOT / "years" / "houji.html").write_text(page("後記・三國志編年", body, 1))

    # ---- 原傳頁 ----
    for v in raw_vols:
        meta[v["vol"]] = {k: v[k] for k in ("vol", "book", "book_no", "juan_label", "title")}
        pei_all.update(v["pei"])
    for v in vols + raw_vols:
        m = meta[v["vol"]]
        is_dated = v in vols
        parts = ['<nav class="yearnav"><a href="../index.html">年份索引</a></nav>',
                 f'<h1>{esc(m["title"])} <span class="gz">{esc(m["juan_label"])}</span></h1>',
                 ('<p class="hint">每條後的小字為推定的公元年，點擊可跳到該年頁面；顏色表示繫年可信度（綠：明確，橙：推定，紅：存疑）。</p>' if is_dated else
                  '<p class="hint pending">本卷尚未斷年，暫只顯示原文與裴注。</p>') + '<div class="juantext">']
        cur_para, cur_pian = None, None
        multi = len({s["pian"] for s in v["sentences"]}) > 1
        parts.append("<p>")
        for r in v["sentences"]:
            if r["pian"] != cur_pian and multi:
                parts.append(f'</p><h2>{esc(r["pian"])}</h2><p>')
            elif cur_para is not None and r["para"] != cur_para:
                parts.append("</p><p>")
            cur_pian, cur_para = r["pian"], r["para"]
            pid = r["id"]
            y = r.get("公元年")
            if not is_dated:
                tag = ""
            elif r.get("歸類") == "評":
                tag = ""
            elif r.get("歸類") == "前史" or (y and y < FIRST):
                tag = f'<a class="ytag" href="../years/qianshi.html#{pid}">{y or "前史"}</a>'
            elif y and y > LAST:
                tag = f'<a class="ytag" href="../years/houji.html#{pid}">{y}</a>'
            elif y:
                tag = f'<a class="ytag c-{ {"明確":"sure","推定":"infer","存疑":"doubt"}.get(r["可信度"],"none") }" href="../years/{y}.html#{pid}">{y}</a>'
            else:
                tag = '<span class="ytag">?</span>'
            parts.append(f'<span class="js" id="{pid}">{seg_html(r)}{tag}</span>')
        parts.append("</p></div>")
        body = "".join(parts) + pei_json(pei_all, list(v["pei"].keys()))
        (ROOT / "juan" / f"{v['vol']}.html").write_text(page(f"{m['title']}・三國志編年", body, 1))

    # ---- 檢索 ----
    idx_bytes = build_search(vols, raw_vols, meta, pei_all)
    print("檢索索引", idx_bytes, "bytes")

    # ---- 首頁 ----
    rows = []
    for y in range(FIRST, LAST + 1):
        lab = era_labels(eras, y)
        n = len(by_year.get(y, []))
        cls = ' class="has"' if n else ""
        rows.append(f'<tr{cls} data-href="years/{y}.html" tabindex="0" role="link" aria-label="{y} 年（{ganzhi(y)}）"><td>{y}</td><td>{ganzhi(y)}</td>'
                    f'<td>{esc(lab["漢／魏／晉"])}</td><td>{esc(lab["蜀"])}</td><td>{esc(lab["吳"])}</td><td class="n">{n or ""}</td></tr>')
    titles = json.loads((ROOT / "data" / "juan_titles.json").read_text())
    done_juan = {v["juan"]: v["vol"] for v in vols}
    raw_juan = {v["juan"]: v["vol"] for v in raw_vols}
    groups = []
    for code, name, a, b in (("wei", "魏書", 1, 30), ("shu", "蜀書", 31, 45), ("wu", "吳書", 46, 65)):
        items = []
        for j in range(a, b + 1):
            label = f'<span class="jn">卷{j}</span>{esc(titles[f"{j:02d}"])}'
            if j in done_juan:
                items.append(f'<li class="done"><a href="juan/{done_juan[j]}.html">{label}</a></li>')
            elif j in raw_juan:
                items.append(f'<li class="todo"><a href="juan/{raw_juan[j]}.html">{label}</a></li>')
            else:
                items.append(f'<li class="todo">{label}</li>')
        n_done = sum(1 for j in range(a, b + 1) if j in done_juan)
        groups.append(f'<section><h3>{name}<span class="cnt">{n_done}/{b - a + 1}</span></h3><ol>{"".join(items)}</ol></section>')
    fulu_path = ROOT / "data" / "fulu.json"
    fulu = json.loads(fulu_path.read_text()) if fulu_path.exists() else []
    fulu_link = '<a class="qs" href="fulu.html">附錄：無傳人物</a>' if fulu else ""
    home_search = ('<form class="hsearch" action="search.html" method="get" role="search">'
                   '<input type="search" name="q" placeholder="輸入關鍵字，簡繁皆可" aria-label="檢索關鍵字" enterkeyhint="search" autocomplete="off">'
                   '<select name="m" aria-label="檢索範圍"><option value="text">原文</option><option value="year">年表</option></select>'
                   '<button type="submit">檢索</button></form>')
    body = f"""<figure class="hero"><img src="images/title.png" alt="三國志編年" width="1520" height="235"><figcaption>{CAPTION}</figcaption></figure>
<h1>年份索引</h1>
<p class="intro">把陳壽《三國志》正文逐句標注公元年份，按年重排；每年附《資治通鑑》同年原文，裴松之注以「注」字按鈕彈出。年號按年號年換算公元年。</p>
<div class="juan-menu"><button id="juan-btn" class="juan-btn" aria-expanded="false" aria-controls="juan-pop">《三國志》原文 ▾</button>
<div id="juan-pop" class="juan-pop" hidden><p class="hint">點卷名看原傳。內文句末數字為公元年份。「注」字按鈕彈出裴註。</p><div class="juan-groups">{"".join(groups)}</div></div>
<a class="qs" href="years/qianshi.html">前史（184 年以前）</a><a class="qs" href="years/houji.html">後記（280 年以後）</a><a class="qs" href="fanli.html">凡例</a>{fulu_link}</div>
{home_search}
{legend()}
<table class="years"><thead><tr><th>公元</th><th>干支</th><th>漢／魏／晉</th><th>蜀</th><th>吳</th><th>條目</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>"""
    (ROOT / "index.html").write_text(page("三國志編年", body, 0, hero=True))

    # ---- 凡例 ----
    items = "".join(f"<li>{x}</li>" for x in FANLI)
    body = ('<nav class="yearnav"><a href="index.html">年份索引</a></nav><h1>凡例</h1>'
            f'<ol class="fanli">{items}</ol>')
    (ROOT / "fanli.html").write_text(page("凡例・三國志編年", body, 0))
    # ---- 附錄：《三國志》無傳者在《後漢書》《晉書》的本傳 ----
    if fulu:
        (ROOT / "fulu").mkdir(exist_ok=True)
        groups = {}
        for k, f in enumerate(fulu, 1):
            groups.setdefault(f["book"], []).append(f'<li><a href="fulu/{k:02d}.html">{esc(f["name"])}</a><span class="src">{esc(f["juan"])}</span></li>')
            nav = ['<a href="../index.html">年份索引</a>', '<a href="../fulu.html">附錄目錄</a>']
            if k > 1:
                nav.append(f'<a href="{k - 1:02d}.html">← {esc(fulu[k - 2]["name"])}</a>')
            if k < len(fulu):
                nav.append(f'<a href="{k + 1:02d}.html">{esc(fulu[k]["name"])} →</a>')
            paras = "".join(f"<p>{esc(x)}</p>" for x in f["paras"])
            body = (f'<nav class="yearnav">{"".join(nav)}</nav><h1>{esc(f["name"])}</h1>'
                    f'<p class="intro">《{esc(f["book"])}》{esc(f["juan"])}。原文照錄，不繫年、不考證，注文從略。</p>'
                    f'<article class="fulu">{paras}</article>')
            (ROOT / "fulu" / f"{k:02d}.html").write_text(page(f'{f["name"]}・附錄・三國志編年', body, 1))
        secs = "".join(f'<section><h2>《{b}》</h2><ul class="fulu-list">{"".join(v)}</ul></section>' for b, v in groups.items())
        body = ('<nav class="yearnav"><a href="index.html">年份索引</a></nav><h1>附錄：無傳人物</h1>'
                '<p class="intro">活躍於 184–280 年、而《三國志》沒有為之立傳的人物，收錄其在《後漢書》《晉書》中的本傳原文，不繫年、不考證。底本：漢川草廬本《後漢書》《晉書》（正文，注文從略）。</p>' + secs)
        (ROOT / "fulu.html").write_text(page("附錄・三國志編年", body, 0))
    print("built", len(vols), "卷；", sum(len(v) for v in by_year.values()), "句入年份頁；前史", len(qianshi))


if __name__ == "__main__":
    build()
