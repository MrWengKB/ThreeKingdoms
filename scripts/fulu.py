"""附錄：活躍於 184–280 年、《三國志》無傳者在《後漢書》《晉書》中的本傳原文（不繫年、不考證）。
python3 scripts/fulu.py [N]：從 sources/hhs_jin 切出名單前 N 人的本傳，寫 data/fulu.json。"""
import json,re,sys,pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
B={'hhs':json.load(open(ROOT/'sources/hhs_jin/hhs.json')),'jin':json.load(open(ROOT/'sources/hhs_jin/jin.json'))}
BOOK={'hhs':'後漢書','jin':'晉書'}
# (人名, 書, 檔名, 本傳起句開頭；None 表示整卷)
SPEC=[
 ("漢獻帝","hhs","009.htm",None),
 ("伏皇后","hhs","010b.htm","獻帝伏皇后"),
 ("何進","hhs","069.htm","何進字"),
 ("皇甫嵩","hhs","071.htm","皇甫嵩字"),
 ("朱儁","hhs","071.htm","朱儁字"),
 ("盧植","hhs","064.htm","盧植字"),
 ("王允","hhs","066.htm","王允字"),
 ("劉虞","hhs","073.htm","劉虞字"),
 ("楊彪","hhs","054.htm","彪字文先"),
 ("孔融","hhs","070.htm","孔融字"),
 ("禰衡","hhs","080b.htm","禰衡字"),
 ("蔡邕","hhs","060b.htm","蔡邕字"),
 ("鄭玄","hhs","035.htm","鄭玄字"),
 ("蔡琰","hhs","084.htm","陳留董祀妻"),
 ("左慈","hhs","082b.htm","左慈字"),
 ("晉宣帝司馬懿","jin","1131.html","宣皇帝諱"),
 ("晉景帝司馬師","jin","1132.html","景皇帝諱"),
 ("晉文帝司馬昭","jin","1132.html","文皇帝諱"),
 ("晉武帝司馬炎","jin","1133.html","武皇帝諱"),
 ("王祥","jin","1163.html","王祥字"),
 ("何曾","jin","1163.html","何曾字"),
 ("羊祜","jin","1164.html","羊祜字"),
 ("杜預","jin","1164.html","杜預字"),
 ("裴秀","jin","1165.html","裴秀字"),
 ("衞瓘","jin","1166.html","衞瓘字"),
 ("荀勖","jin","1169.html","荀勖字"),
 ("賈充","jin","1170.html","賈充字"),
 ("王濬","jin","1172.html","王濬字"),
 ("山濤","jin","1173.html","山濤字"),
 ("阮籍","jin","1179.html","阮籍字"),
 ("嵇康","jin","1179.html","嵇康字"),
]
BIO=re.compile(r'^(?:[\u4e00-\u9fff]皇帝諱|[一-鿿]{1,4}字[一-鿿]{1,3}[，。、]|[一-鿿]{2,6}(?:皇后|貴人)(?:諱|[一-鿿]氏)|[一-鿿]{2,4}妻者|論曰|贊曰|史臣曰|制曰)')
def cut(code,fn,start):
    d=next(x for x in B[code] if x['file']==fn)
    lines=d['text'].split('\n'); title=lines[0] if lines[0].startswith('卷') else d['title'].split('-')[-1]
    if start is None:
        body=[l for l in lines[2:] if not l.startswith(('論曰','贊曰'))]
        return title,body
    i=next(k for k,l in enumerate(lines) if l.startswith(start))
    j=next((k for k in range(i+1,len(lines)) if BIO.match(lines[k])),len(lines))
    body=lines[i:j]
    while body and len(body[-1])<=12 and '。' not in body[-1]:  # 去掉下一篇的標題行
        body.pop()
    return title,body
if __name__=="__main__":
    n=int(sys.argv[1]) if len(sys.argv)>1 else len(SPEC)
    out=[]
    for name,code,fn,start in SPEC[:n]:
        title,body=cut(code,fn,start)
        out.append({"name":name,"book":BOOK[code],"juan":title,"paras":body})
        print(name,BOOK[code],title,len(body),"段",sum(map(len,body)),"字","|",body[-1][-30:])
    (ROOT/'data'/'fulu.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
