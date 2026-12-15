#!/usr/bin/env python3
"""把維基文庫點校本《三國志》某卷的 wikitext 切成句子，並分離裴注。

用法：python3 scripts/parse_sgz.py 01   → 產生 data/sgz/wei01.json

切句規則（見 HANDOVER.md）：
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
                out.append("|")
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
            out.append(s[i + 2:j]); i = j + 2; continue
        if s.startswith("'''", i):
            i += 3; continue
        if s.startswith("''", i):
            i += 2; continue
        out.append(s[i]); i += 1
    return "".join(out)


def clean_page(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"</?(onlyinclude|noinclude|includeonly)>", "", t)
    t = re.sub(r"^:+", "", t, flags=re.M)
    t = t.replace("__TOC__", "")
    # 去掉 header / footer / 分類等整行模板
    if t.lstrip().startswith("{{header"):
        start = t.index("{{header")
        t = t[find_close(t, start):]
    t = re.sub(r"\{\{(footer|西晉作品|PD-old[^}]*)\}\}", "", t)
    t = re.sub(r"\[\[Category:[^\]]*\]\]", "", t)
    return t.strip()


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
    """state = {"depth": n}，在同一段的各片之間保留引號層數。"""
    out, cur, depth = [], [], state["depth"]
    for ch in text:
        cur.append(ch)
        if ch in OPEN_Q:
            depth += 1
        elif ch in CLOSE_Q:
            depth = max(0, depth - 1)
            if depth == 0 and len(cur) >= 2 and cur[-2] in ENDS:
                out.append("".join(cur)); cur = []
        elif ch in ENDS and depth == 0:
            out.append("".join(cur)); cur = []
    if "".join(cur).strip():
        out.append("".join(cur))
    state["depth"] = depth
    return out


def parse(juan):
    code, bname, bno = book_of(juan)
    raw = (SRC / f"{juan:02d}.wiki").read_text()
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
                if sentences:
                    pian_no += 1
                pian_title = h
        para = "\n".join(lines).strip()
        if not para:
            continue
        para = para.replace("\n", "")
        is_ping = in_ping or para.startswith("評曰")
        qstate = {"depth": 0}
        for kind, s in tokenize_para(para):
            if kind == "pei":
                variants = []
                txt = render_inline(s, variants).strip()
                p_no += 1
                pid = f"pei-{vol}-{p_no:03d}"
                pei[pid] = {"text": txt, "after": sentences[-1]["id"] if sentences else None}
                if variants:
                    pei[pid]["variants"] = variants
                if sentences:
                    sentences[-1]["pei"].append(pid)
                continue
            variants = []
            txt = render_inline(s, variants)
            for piece in split_sentences(txt, qstate):
                piece = piece.strip()
                if not piece:
                    continue
                s_no += 1
                rec = {
                    "id": f"{vol}-{pian_no:02d}-{s_no:04d}",
                    "para": para_i,
                    "pian": pian_title,
                    "text": piece,
                    "pei": [],
                }
                if is_ping:
                    rec["ping"] = True
                vs = [v for v in variants if v["text"] and v["text"] in piece]
                if vs:
                    rec["variants"] = vs
                sentences.append(rec)
    return {
        "juan": juan,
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
