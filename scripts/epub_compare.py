#!/usr/bin/env python3
"""維基底本與漢川草廬本（EPUB）逐字比對。

用法：python3 scripts/epub_compare.py [NN ...]
- 只比漢字（含裴注）；以 difflib 對齊。
- 簡體字：維基字 w 為簡體（s2t(w)≠w），且 EPUB 對應字 e 的 t2s(e)==w → 改為 e，
  寫入 data/source_fixes_epub.json：{"NN": [[原始檔中的位置, w, e], ...]}（等長替換，位置不移）。
- 其餘一字對一字、簡化後仍不同的異文 → sources/epub_diff/NN.tsv，供人工過目，不自動改。
需要 opencc-python-reimplemented。EPUB 路徑：/home/claude/ancient-china-books/sanguozhi。
"""
import difflib, html, json, re, sys
from pathlib import Path
import opencc

ROOT = Path(__file__).resolve().parent.parent
EPUB = Path("/home/claude/ancient-china-books/sanguozhi/OEBPS/Text")
S2T, T2S = opencc.OpenCC("s2t"), opencc.OpenCC("t2s")
CJK = re.compile(r"[㐀-鿿\U00020000-\U0002ffff]")


def epub_text(n):
    t = (EPUB / f"{n:03d}.htm").read_text(encoding="utf-8")
    t = t.split("<body>", 1)[1]
    t = re.sub(r"<h1>.*?</h1>", "", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return "".join(CJK.findall(t))


def wiki_stream(raw):
    chars, pos = [], []
    for m in CJK.finditer(raw):
        chars.append(m.group()); pos.append(m.start())
    return "".join(chars), pos


def compare(n):
    raw = (ROOT / f"sources/dianjiao/{n:02d}.wiki").read_text(encoding="utf-8")
    a, pos = wiki_stream(raw)
    b = epub_text(n)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    fixes, diffs = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "replace" or i2 - i1 != j2 - j1:
            continue
        for k in range(i2 - i1):
            w, e = a[i1 + k], b[j1 + k]
            if w == e:
                continue
            ctx = a[max(0, i1 + k - 8): i1 + k + 9]
            if S2T.convert(w) != w and T2S.convert(e) == w:
                fixes.append([pos[i1 + k], w, e])
            elif T2S.convert(w) != T2S.convert(e):
                diffs.append((pos[i1 + k], w, e, ctx))
    return fixes, diffs, sm.ratio()


# 傳統文獻中本身就是正字、不能一律轉換的字（第二輪不動）
AMBIG = set("后干几台云里余范采冲种斗丑发系只征于咸辟并凶游岳郁朴涌栗秘吁群占尸迹恒卧却叙咨衮强兖杠托涂据床峰洒雇夸吃机仆肴荐挂脚厨烟皂脉凉况熏腊扑昵眦咤禀耻虬隽坏蘖麽跖")


# 第三輪：人工確認過只能是簡體的字，直接 s2t
PURE = set("卫悦讬锺隶馀宾惭聪剑麹剥钟滨亩钜汹骚厮椁谘骘痒窑鲊标悯焕榅呕砾笺卺帱嚣")
COMPOSE = re.compile(r"\{[^{}|]{2,3}\}")  # 底本以花括號拼字，如 {壳鸟}，不動


def residual(n, fixes, confirmed):
    """第二輪：對齊不到的簡體字，若同一簡→繁對應已在第一輪由 EPUB 證實，且不在 AMBIG，直接轉換。"""
    raw = list((ROOT / f"sources/dianjiao/{n:02d}.wiki").read_text(encoding="utf-8"))
    done = {p for p, _, _ in fixes}
    skip = {i for m in COMPOSE.finditer("".join(raw)) for i in range(m.start(), m.end())}
    out = []
    for p, c in enumerate(raw):
        if p in done or p in skip:
            continue
        if c in PURE:
            out.append([p, c, S2T.convert(c)])
        elif c not in AMBIG and c in confirmed:
            out.append([p, c, confirmed[c]])
    return out


def main():
    nums = [int(x) for x in sys.argv[1:]] or range(1, 66)
    fp = ROOT / "data/source_fixes_epub.json"
    allfix = json.loads(fp.read_text()) if fp.exists() else {}
    outd = ROOT / "sources/epub_diff"; outd.mkdir(exist_ok=True)
    res = {}
    for n in nums:
        fixes, diffs, r = compare(n)
        res[n] = fixes
        allfix[f"{n:02d}"] = fixes
        with open(outd / f"{n:02d}.tsv", "w", encoding="utf-8") as f:
            f.write("位置\t維基\tEPUB\t上下文\n")
            for d in diffs:
                f.write("\t".join(map(str, d)) + "\n")
        print(f"{n:02d} 相似度 {r:.4f} 簡體 {len(fixes)} 其他異文 {len(diffs)}", flush=True)
    import collections
    cc = collections.defaultdict(collections.Counter)
    for fx in allfix.values():
        for _, w, e in fx:
            cc[w][e] += 1
    confirmed = {w: c.most_common(1)[0][0] for w, c in cc.items()}
    tot = 0
    for n in nums:
        extra = residual(n, res[n], confirmed)
        tot += len(extra)
        allfix[f"{n:02d}"] = sorted(res[n] + extra)
    print("第二輪（對齊不到的簡體字）", tot)
    fp.write_text(json.dumps(dict(sorted(allfix.items())), ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
