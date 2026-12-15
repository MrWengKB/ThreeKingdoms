"""從 Ancient-China-Books 的《後漢書》《晉書》EPUB 抽出正文（去李賢注等 style7 注文），存 sources/hhs_jin/{hhs,jin}.json：[{file,title,text}]"""
import re,html,json,sys,pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
src=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/home/claude/ancient-china-books')
for code,name in (('hhs','houhanshu'),('jin','jinshu')):
    out=[]
    for f in sorted((src/name/'OEBPS'/'Text').glob('*.htm*')):
        t=f.read_text(encoding='utf-8')
        m=re.search(r'<title>([^<]*)',t); title=m.group(1).strip() if m else f.stem
        t=re.sub(r'<span class="(?:style7|jiaozhusup|jiazhu)">.*?</span>','',t,flags=re.S)
        t=re.sub(r'<head>.*?</head>','',t,flags=re.S)
        t=html.unescape(re.sub(r'<[^>]+>','',t))
        t='\n'.join(l.strip() for l in t.split('\n') if l.strip())
        out.append({'file':f.name,'title':title,'text':t})
    (ROOT/'sources'/'hhs_jin'/f'{code}.json').write_text(json.dumps(out,ensure_ascii=False))
    print(code,len(out),sum(len(x['text']) for x in out))
