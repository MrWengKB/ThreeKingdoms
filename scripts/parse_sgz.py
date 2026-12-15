#!/usr/bin/env python3
"""把維基文庫點校本《三國志》某卷的 wikitext 切成句子，並分離裴注。

用法：python3 scripts/parse_sgz.py 01   → 產生 data/sgz/wei01.json

切句規則（見 work-records.md）：
- 「。」「！」「？」為句末；在「」『』引號之內不切，收引號後才切。
- 裴注 {{*|…}} 所在位置一律切開，裴注掛在它緊接的那一段正文之後。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sources" / "dianjiao"
OUT = ROOT / "data" / "sgz"

BOOKS = [("wei", "魏書", 1, 30), ("shu", "蜀書", 31, 45), ("wu", "吳書", 46, 65)]
CN_NUM = "零一二三四五六七八九"


def cn(n):
    if n < 10:
        return CN_NUM[n]
    t, u = divmod(n, 10)
    return ("" if t == 1 else CN_NUM[t]) + "十" + (CN_NUM[u] if u else "")


def book_of(juan):
    for code, name, a, b in BOOKS:
        if a <= juan <= b:
            return code, name, juan - a + 1
    raise ValueError(juan)


# ---------- wikitext 處理 ----------

def split_args(body):
    """把模板內容按頂層的 | 分開。"""
    args, depth, cur, i = [], 0, [], 0
    while i < len(body):
        if body.startswith("{{", i) or body.startswith("[[", i):
            depth += 1; cur.append(body[i:i + 2]); i += 2; continue
        if (body.startswith("}}", i) or body.startswith("]]", i)) and depth:
            depth -= 1; cur.append(body[i:i + 2]); i += 2; continue
        if body[i] == "|" and depth == 0:
            args.append("".join(cur)); cur = []; i += 1; continue
        cur.append(body[i]); i += 1
    args.append("".join(cur))
    return args


def find_close(s, i, op="{{", cl="}}"):
    """s[i:] 以 op 開頭，回傳配對 cl 之後的位置。"""
    depth, j = 0, i
    while j < len(s):
        if s.startswith("{{", j) or s.startswith("[[", j):
            depth += 1; j += 2; continue
        if s.startswith("}}", j) or s.startswith("]]", j):
            depth -= 1; j += 2
            if depth == 0:
                return j
            continue
        j += 1
    raise ValueError("unbalanced at %d" % i)


DROP_TEMPLATES = {"wikipedia", "Wikipedia", "header", "header2", "footer", "Textquality", "PD-old", "西晉作品"}
UNKNOWN = set()
WARN = []


def render_inline(s, variants):
    """把非裴注的行內標記轉成純文字。variants 收集 {{另|正文|異文}}。"""
    out, i = [], 0
    while i < len(s):
        if s.startswith("{{", i):
            j = find_close(s, i)
            args = split_args(s[i + 2:j - 2])
            name = args[0].strip()
            if name == "!":
                # {{!}} 為豎線；{{!|罕用字|拆字}} 為罕用字
                out.append(render_inline(args[1], variants) if len(args) > 1 else "|")
            elif name in ("YL", "ProperNoun", "WavyBookMark", "Wavy", "PN", "BN"):
                out.append(render_inline(args[1] if len(args) > 1 else "", variants))
            elif name == "另":
                main = render_inline(args[1], variants)
                if len(args) > 2:
                    variants.append({"text": main, "variant": render_inline(args[2], variants)})
                out.append(main)
            elif name in DROP_TEMPLATES:
                pass
            else:
                # 不認識的模板：保留最後一個參數的文字，並記錄下來供檢查
                UNKNOWN.add(name)
                if len(args) > 1:
                    out.append(render_inline(args[-1], variants))
            i = j
            continue
        if s.startswith("[[", i):
            j = find_close(s, i)
            args = split_args(s[i + 2:j - 2])
            out.append(render_inline(args[-1], variants))
            i = j
            continue
        if s.startswith("-{", i):
            j = s.index("}-", i)
            inner = s[i + 2:j]
            # 字形轉換標記：-{A|字}-、-{zh:…;zh-hant:…}-，取繁體
            m = re.search(r"zh-hant\s*:\s*([^;]*)", inner)
            if m:
                inner = m.group(1)
            else:
                inner = re.sub(r"^[A-Za-z;\-]+\|", "", inner)
            out.append(inner); i = j + 2; continue
        if s.startswith("'''", i):
            i += 3; continue
        if s.startswith("''", i):
            i += 2; continue
        out.append(s[i]); i += 1
    return "".join(out)


def _straight_quotes(line):
    if line.count('"') == 0 or line.count('"') % 2:
        return line
    out, opn = [], True
    for ch in line:
        if ch == '"':
            out.append("「" if opn else "」"); opn = not opn
        else:
            out.append(ch)
    return "".join(out)


def clean_page(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"</?(onlyinclude|noinclude|includeonly)>", "", t)
    t = re.sub(r"^:+", "", t, flags=re.M)
    t = re.sub(r"__[A-Z]+__", "", t)
    # 卷十九、二十、三十以 {{*s}}…{{*e}} 標記較長的裴注起訖
    t = t.replace("{{*s}}", "{{*|").replace("{{*e}}", "}}")
    t = unwrap_quotes(t)
    # 去掉 header / footer / 分類等整行模板
    if t.lstrip().startswith("{{header"):
        start = t.index("{{header")
        t = t[find_close(t, start):]
    t = re.sub(r"\{\{(footer|西晉作品|PD-old[^}]*)\}\}", "", t)
    t = re.sub(r"\[\[(?:category|分類|分类):[^\]]*\]\]", "", t, flags=re.I)
    t = re.sub(r"\[\[Category:[^\]]*\]\]", "", t)
    # 部分卷用“”‘’或成對的直引號，統一成「」『』，以便對話合併
    t = t.replace("“", "「").replace("”", "」").replace("‘", "『").replace("’", "』")
    t = "\n".join(_straight_quotes(line) for line in t.split("\n"))
    t = re.sub(r"^(=+[^=\n].*?=+)[ \t]*$", r"\n\1\n", t, flags=re.M)  # 標題獨立成段
    return t.strip()


def unwrap_quotes(t):
    """{{quote|…}} 是引錄的文書（詔、表、書信），換成 \x01…\x02 作爲整塊的標記。"""
    out, i = [], 0
    while i < len(t):
        if t.startswith("{{quote|", i) or t.startswith("{{Quote|", i):
            try:
                j = find_close(t, i)
            except ValueError:
                out.append(t[i]); i += 1; continue
            inner = t[i + 8:j - 2]
            out.append("\x01" + unwrap_quotes(inner).strip().replace("　", "") + "\x02")
            i = j
            continue
        out.append(t[i]); i += 1
    return "".join(out)


def split_paras(body):
    """按空行分段，但不切開跨越空行的模板（如跨段的裴注）。"""
    paras, cur, depth, i = [], [], 0, 0
    while i < len(body):
        if body.startswith("{{", i) or body.startswith("[[", i):
            depth += 1; cur.append(body[i:i + 2]); i += 2; continue
        if (body.startswith("}}", i) or body.startswith("]]", i)) and depth:
            depth -= 1; cur.append(body[i:i + 2]); i += 2; continue
        m = re.match(r"\n[ \t]*\n", body[i:])
        if m and depth == 0:
            paras.append("".join(cur)); cur = []; i += m.end(); continue
        cur.append(body[i]); i += 1
    paras.append("".join(cur))
    return paras


# ---------- 切句 ----------

ENDS = "。！？"
OPEN_Q, CLOSE_Q = "「『", "」』"


def tokenize_para(p):
    """把一段 wikitext 拆成 [('text', s) | ('pei', s)]。"""
    toks, i, buf = [], 0, []
    while i < len(p):
        if p[i] in "\x01\x02":
            if buf:
                toks.append(("text", "".join(buf))); buf = []
            toks.append(("blk_start" if p[i] == "\x01" else "blk_end", ""))
            i += 1
            continue
        if p.startswith("{{*|", i):
            try:
                j = find_close(p, i)
            except ValueError:
                WARN.append(f"未閉合的裴注，位置 {i}：{p[i:i+30]}")
                j = len(p) + 2
                p = p + "}}"
            if buf:
                toks.append(("text", "".join(buf))); buf = []
            toks.append(("pei", p[i + 4:j - 2]))
            i = j
            continue
        if p.startswith("{{", i) or p.startswith("[[", i):
            try:
                j = find_close(p, i)
            except ValueError:
                WARN.append(f"未閉合的標記，位置 {i}：{p[i:i+30]}")
                buf.append(p[i]); i += 1; continue
            buf.append(p[i:j]); i = j; continue
        buf.append(p[i]); i += 1
    if buf:
        toks.append(("text", "".join(buf)))
    return toks


def split_sentences(text, state):
    """回傳 [(小句, 句末的引號層數)]；state = {"depth": n}，在同一段的各片之間保留引號層數。"""
    out, cur, depth = [], [], state["depth"]
    for ch in text:
        cur.append(ch)
        if ch in OPEN_Q:
            depth += 1
        elif ch in CLOSE_Q:
            depth = max(0, depth - 1)
            if depth == 0 and len(cur) >= 2 and cur[-2] in ENDS:
                out.append(("".join(cur), depth)); cur = []
        elif ch in ENDS and depth == 0:
            out.append(("".join(cur), depth)); cur = []
    if "".join(cur).strip():
        out.append(("".join(cur), depth))
    state["depth"] = depth
    return out


DATE_START = re.compile(
    r"^(?:[春夏秋冬][，。正一二三四五六七八九十閏]|閏|正月|[一二三四五六七八九十]+月|[元一二三四五六七八九十廿]+年"
    r"|[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥][，朔晦]|是歲|是月|明年|初，|..[元一二三四五六七八九十]+年)")
SPEECH = re.compile(r"[曰云言謂問對荅答]：?「|：「|「")


def has_speech(t):
    return "「" in t


def ends_sentence(t):
    t = t.rstrip()
    if t.endswith("："):
        return True  # 由規則 2 處理
    while t and t[-1] in CLOSE_Q:
        t = t[:-1]
    return bool(t) and t[-1] in ENDS


ZAN_BIO = re.compile(r"^(?:[\u4e00-\u9fff]{1,4}，?本?名[\u4e00-\u9fff]{1,2}[，。]|[\u4e00-\u9fff]{1,3}字[\u4e00-\u9fff]{2}[，、]|時又有)")


def merge_pieces(pieces):
    """把切開的小句合併成條目：
    0. 同一段內，前一片不以句號、歎號、問號（或其後的引號）結尾 → 句子未完，與下一片合併；裴注按鈕留在句中原位；
    1. 引號未收（話還沒說完，常因裴注插在中間而切開）→ 與下一片合併；
    2. 以「曰：」「：」結尾（引出話語或文書）→ 與下一片合併；若在段末，下一段起整段併入，直到遇到以紀年、月份開頭的段落；
    3. {{quote}} 文書塊內的各片合成一條；
    4. 同一段內的連續對話（前後兩片都有引號，或兩段話之間夾一句十五字以內的旁白）合成一條；以紀年、月份、干支日或「初，」開頭的片不併入。
    5. 贊體（卷45《季漢輔臣贊》，有「──贊某某」標題的卷）：每首贊文連同其「──贊」標題為一條；其後陳壽自注的小傳，每人合為一條（遇「某名某」「某字某」「時又有」另起）。
    """
    entries = []
    i = 0
    n = len(pieces)
    zan = any(x["text"].startswith("──贊") for x in pieces)
    zan_on = False
    while i < n:
        cur = [pieces[i]]
        colon_block = False
        while i + 1 < n:
            a, b = cur[-1], pieces[i + 1]
            if b["pian_no"] != a["pian_no"] or b["ping"] != a["ping"]:
                break
            join = False
            date_b = bool(DATE_START.match(b["text"]))
            if zan:
                if a["text"].startswith("──"):
                    zan_on = True
                # 贊體（如卷45《季漢輔臣贊》）：每首贊文連同其後「──贊某某」標題為一條，標題後的小傳另起
                if a["text"].startswith("──"):
                    break
                if any("　　" in x["text"] for x in cur):
                    cur.append(b)
                    i += 1
                    continue
                # 贊後小傳：同一人的小傳合為一條，遇下一首贊文或下一人（「某名某」「某字某」「時又有」）另起
                if zan_on and not colon_block and "　　" not in b["text"] and not b["text"].startswith("──") \
                        and not ZAN_BIO.match(b["text"]) and not a["text"].startswith("──"):
                    cur.append(b)
                    i += 1
                    continue
                if ("　　" in b["text"] or ZAN_BIO.match(b["text"])) and not a["text"].endswith("："):
                    break
            if b["para"] == a["para"] and not ends_sentence(a["text"]):
                join = True  # 句子未完（多因裴注插在句中而切開）
            elif a["depth"] > 0:
                join = True
            elif a["blk"] and b["blk"] == a["blk"]:
                join = True
            elif a["text"].endswith("：") and not date_b:
                join = True
                if b["para"] != a["para"]:
                    colon_block = True
            elif b["blk"] and a["text"].endswith(("曰：", "：", "曰")):
                join = True
            elif colon_block and a["blk"] and not b["blk"]:
                join = False  # 「曰：」後的 {{quote}} 文書塊已完，不再往下吞
            elif colon_block and b["para"] != a["para"] and not date_b:
                join = True
            elif colon_block and b["para"] == a["para"]:
                join = True
            elif b["para"] == a["para"] and not date_b and any(has_speech(x["text"]) for x in cur):
                if has_speech(b["text"]):
                    join = True
                elif len(b["text"]) <= 15 and i + 2 < n and pieces[i + 2]["para"] == b["para"] \
                        and has_speech(pieces[i + 2]["text"]) and not DATE_START.match(pieces[i + 2]["text"]):
                    join = True
            if not join:
                break
            cur.append(b)
            i += 1
        i += 1
        e = {
            "para": cur[0]["para"], "pian_no": cur[0]["pian_no"], "pian": cur[0]["pian"],
            "text": "".join(x["text"] for x in cur),
            "segs": [{"text": x["text"], "pei": x["pei"]} for x in cur],
            "pei": [p for x in cur for p in x["pei"]],
            "src": [x["n"] for x in cur],
        }
        if cur[0]["ping"]:
            e["ping"] = True
        vs = [v for x in cur for v in x.get("variants", [])]
        if vs:
            e["variants"] = vs
        entries.append(e)
    return entries


# 底本修補：據漢川草廬本 EPUB 核對裴注後的更正。
# 卷30：「漢」「難」「弁軍彌國」「馬延國」為校勘異文，非裴注；倭人條缺兩條裴注。
EPUB_FIXES = json.loads((Path(__file__).resolve().parent.parent / "data/source_fixes_epub.json").read_text())

SOURCE_FIXES = {
    5: [
        ("{{YL|景元四年}}十二日崩", "{{YL|景元四年}}十二月崩"),  # 郭皇后傳：底本誤「日」，漢川草廬本作「月」
    ],
    8: [
        ("採其亳毛之善", "採其毫毛之善"),  # 公孫淵傳：底本「亳」為形近之誤，據通行寫法改「毫毛」（漢川草廬本作「豪毛」）
    ],
    12: [
        ("矣平賊", "牟平賊"),  # 何夔傳：維基底本誤「矣平」，漢川草廬本作「牟平」（東萊郡縣）
    ],
    30: [
        ("擅{{*|漢}}漠南", "擅漠南"),
        ("由是邊陲差安，{{*|漢}}", "由是邊陲差安，"),
        ("賜蹋頓、{{*|難}}", "賜蹋頓、"),
        ("軍彌國{{*|弁軍彌國}}", "軍彌國"),
        ("弁辰安邪國{{*|馬延國}}", "弁辰安邪國"),
        ("人性嗜酒。", "人性嗜酒。{{*|《魏略》曰：其俗不知正歲四節，但計春耕秋收爲年紀。}}"),
        ("{{ul|絳地交龍錦}}五匹，", "{{ul|絳地交龍錦}}五匹，{{*|臣松之以爲地應爲綈，漢文帝著皁衣謂之弋綈是也。此字不體，非魏朝之失，則傳寫者誤也。}}"),
    ],
}


def parse(juan):
    code, bname, bno = book_of(juan)
    raw = (SRC / f"{juan:02d}.wiki").read_text()
    # 簡體字改回繁體：位置表由 scripts/epub_compare.py 據漢川草廬本生成（等長替換）
    chars = list(raw)
    for p, w, e in EPUB_FIXES.get(f"{juan:02d}", []):
        assert chars[p] == w, (juan, p, w)
        chars[p] = e
    raw = "".join(chars)
    for old, new in SOURCE_FIXES.get(juan, []):
        assert old in raw, (juan, old)
        raw = raw.replace(old, new, 1)
    head = re.search(r"section\s*=\s*([^\n|]*)", raw)
    title = head.group(1).strip() if head else ""
    title = re.sub(r"^.*?[•·]", "", render_inline(title, []).replace("'''", "")).strip()
    body = clean_page(raw)
    vol = f"{code}{bno:02d}"

    pian_no, pian_title = 1, title
    pians = []  # 篇
    sentences, pei = [], {}
    variants_all = []
    s_no, p_no = 0, 0
    in_ping = False
    pieces, blk_no, in_blk = [], 0, None
    for para_i, para in enumerate(split_paras(body)):
        para = para.strip()
        if not para:
            continue
        lines = para.split("\n")
        while lines and re.match(r"^=+[^=].*=+$", lines[0].strip()):
            hl = lines.pop(0).strip()
            level = len(hl) - len(hl.lstrip("="))
            h = render_inline(hl.strip("= "), []).strip("【】 ")
            if h.startswith("評"):
                in_ping = True
            elif level == 2:
                if pieces:
                    pian_no += 1
                pian_title = h
        para = "\n".join(lines).strip()
        if not para:
            continue
        para = para.replace("\n", "")
        is_ping = in_ping or para.startswith("評曰")
        qstate = {"depth": 0}
        for kind, s in tokenize_para(para):
            if kind == "blk_start":
                blk_no += 1; in_blk = blk_no; continue
            if kind == "blk_end":
                in_blk = None; continue
            if kind == "pei":
                variants = []
                txt = render_inline(s, variants)
                txt = txt.replace("{壳鸟}", "鷇").replace("{罒良}", "⿱罒良")  # 底本以花括號拼字
                txt = re.sub(r"<br\s*/?>", "\n", txt)
                txt = re.sub(r"</?(?:u|blockquote)\s*/?>", "", txt).strip()
                p_no += 1
                pid = f"pei-{vol}-{p_no:03d}"
                pei[pid] = {"text": txt}
                if variants:
                    pei[pid]["variants"] = variants
                if pieces:
                    pieces[-1]["pei"].append(pid)
                continue
            variants = []
            txt = render_inline(s, variants)
            for piece, pdepth in split_sentences(txt, qstate):
                piece = re.sub(r"</?(?:br|u|blockquote)\s*/?>", "", piece).strip()
                if not piece or piece == "卷":  # 卷19 末尾殘留的「卷」字
                    continue
                rec = {"n": len(pieces) + 1, "para": para_i, "pian_no": pian_no, "pian": pian_title,
                       "text": piece, "pei": [], "depth": pdepth, "blk": in_blk,
                       "ping": is_ping}
                vs = [v for v in variants if v["text"] and v["text"] in piece]
                if vs:
                    rec["variants"] = vs
                pieces.append(rec)
    entries = merge_pieces(pieces)
    for k, e in enumerate(entries, 1):
        e["id"] = f"{vol}-{e['pian_no']:02d}-{k:04d}"
        for pid in e["pei"]:
            pei[pid]["after"] = e["id"]
        sentences.append(e)
    return {
        "juan": juan,
        "n_pieces": len(pieces),
        "vol": vol,
        "book": bname,
        "book_no": bno,
        "juan_label": f"卷{cn(juan)}・{bname}{cn(bno)}",
        "title": title,
        "sentences": sentences,
        "pei": pei,
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for a in sys.argv[1:]:
        d = parse(int(a))
        (OUT / f"{d['vol']}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
        print(d["vol"], d["title"], len(d["sentences"]), "句", len(d["pei"]), "注",
              "篇：" + "、".join(dict.fromkeys(x["pian"] for x in d["sentences"])))
    for w in WARN:
        print("警告：", w)
    if UNKNOWN:
        print("未知模板（取最後一個參數）：", "、".join(sorted(UNKNOWN)))
