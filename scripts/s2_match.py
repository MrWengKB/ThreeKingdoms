import json,re,sys,collections
vol=sys.argv[1]; R=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'
tj=json.load(open(R+'data/tongjian/years.json'))
paras=[(int(y),p['juan'],p['text']) for y,e in tj.items() for p in e['paras']]
d=json.load(open(R+f'data/dated/{vol}.json'))['sentences']
cjk=lambda s:re.sub(r'[^一-鿿]','',s)
idx=collections.defaultdict(set)
for i,(y,j,t) in enumerate(paras):
  c=cjk(t)
  for k in range(len(c)-3): idx[c[k:k+4]].add(i)
for r in d:
  if r.get('可信度')!='存疑' or r.get('歸類')=='前史': continue
  c=cjk(r['text']); sc=collections.Counter()
  for g in {c[k:k+4] for k in range(len(c)-3)}:
    h=idx.get(g,())
    if 0<len(h)<6:
      for i in h: sc[i]+=1
  best=[(n,paras[i][0],paras[i][1]) for i,n in sc.most_common(2) if n>=3]
  print(r['id'][-4:],r.get('傳主',''),r['公元年'],r['text'][:int(sys.argv[2]) if len(sys.argv)>2 else 30],'|',best)
