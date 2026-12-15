"""python3 scripts/s2_apply.py vol spec.py：第二步核對結果追加到 overrides。
只改第一步結果為「存疑」（且非前史）的句子；規則標 "第二步": true，後出覆蓋前規則；重跑 date_auto。"""
import json,sys,runpy,subprocess,os
vol,spec=sys.argv[1],sys.argv[2]; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
def run(): subprocess.run(["python3","scripts/date_auto.py",vol],cwd=R,check=True,stdout=subprocess.DEVNULL)
p=R+f'data/dating/{vol}_overrides.json'; ov=json.load(open(p))
ov["rules"]=[r for r in ov["rules"] if not r.get("第二步")]
json.dump(ov,open(p,'w'),ensure_ascii=False,indent=1); run()
s=json.load(open(R+f'data/dated/{vol}.json'))['sentences']
q={x['id'][-4:] for x in s if x.get('可信度')=='存疑' and x.get('歸類')!='前史'}
g=runpy.run_path(spec); n=0
for r in g["R"]:
    ids,y,conf,basis=r[:4]; ex=r[4] if len(r)>4 else {}
    a,_,b=ids.partition("-"); b=b or a
    for i in sorted(k for k in q if a<=k<=b):
        d={"ids":i,"公元年":y,"可信度":conf,"依據":basis,"第二步":True}
        if "季" not in ex and "月" not in ex: d.update({"季":"","月":None,"閏":False})
        d.update(ex); ov["rules"].append(d); n+=1
json.dump(ov,open(p,'w'),ensure_ascii=False,indent=1); run()
s=json.load(open(R+f'data/dated/{vol}.json'))['sentences']
print(vol,n,"句升級；剩存疑（不含前史）",sum(1 for x in s if x.get('可信度')=='存疑' and x.get('歸類')!='前史'))
