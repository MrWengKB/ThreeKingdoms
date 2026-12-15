"""python3 scripts/s2_match2.py <vol>：存疑句與《後漢書》《晉書》正文四字片段比對；顯示命中處所在卷、命中前最近的年號紀年（換算公元）及上下文"""
import json,re,sys,collections,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
vol=sys.argv[1]
eras=json.load(open(R+'data/eras.json'))['eras']
EN='|'.join(sorted({e['name'] for e in eras},key=len,reverse=True))
NUM=dict(zip('元一二三四五六七八九',[1,1,2,3,4,5,6,7,8,9]))
def cn(s):
    if s in('元','一'):return 1
    v=0
    if '十' in s:
        a,b=s.split('十'); v=(NUM.get(a,1) if a else 1)*10+(NUM.get(b,0) if b else 0)
    else: v=NUM.get(s,0)
    return v
YR=re.compile(r'('+EN+r')([元一二三四五六七八九十]{1,3})年')
def year_of(name,n,lo=150,hi=300):
    c=[e['start']+n-1 for e in eras if e['name']==name and lo<=e['start']+n-1<=hi and e['start']+n-1<=e['end']]
    return c[0] if c else None
docs=[]
for code in ('hhs','jin'):
    for d in json.load(open(R+f'sources/hhs_jin/{code}.json')):
        docs.append(('後漢書' if code=='hhs' else '晉書',d['title'].split('-')[-1],d['text']))
cjk=lambda s:re.sub(r'[^一-鿿]','',s)
# 以四字片段建索引：(doc, 原文位置)
idx=collections.defaultdict(list)
plain=[]
for di,(b,t,x) in enumerate(docs):
    pos=[i for i,ch in enumerate(x) if '一'<=ch<='鿿']; c=''.join(x[i] for i in pos); plain.append(pos)
    for k in range(len(c)-3): idx[c[k:k+4]].append((di,pos[k]))
s=json.load(open(R+f'data/dated/{vol}.json'))['sentences']
for r in s:
    if r.get('可信度')!='存疑' or r.get('歸類')=='前史': continue
    c=cjk(r['text']); sc=collections.Counter(); where={}
    for g in {c[k:k+4] for k in range(len(c)-3)}:
        h=idx.get(g,())
        if 0<len(h)<6:
            for di,p in h: sc[di]+=1; where.setdefault(di,p)
    if not sc: continue
    di,n=sc.most_common(1)[0]
    if n<4: continue
    b,t,x=docs[di]; p=where[di]
    ys=[(m.group(0),year_of(m.group(1),cn(m.group(2)))) for m in YR.finditer(x[max(0,p-1500):p])]
    ys=[y for y in ys if y[1]]
    print(r['id'][-4:],r.get('傳主',''),r['公元年'],r['text'][:24],'|',n,b,t,'|前:',ys[-2:] if ys else '-','|',x[p:p+30].replace('\n',''))
