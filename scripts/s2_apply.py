"""python3 addov.py vol spec.py：把第二步核對結果追加到 overrides（後出規則覆蓋前規則），並重跑 date_auto"""
import json,sys,runpy,subprocess
vol,spec=sys.argv[1],sys.argv[2]; R=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'
g=runpy.run_path(spec); p=R+f'data/dating/{vol}_overrides.json'; ov=json.load(open(p))
ov["rules"]=[r for r in ov["rules"] if not r.get("第二步")]
for r in g["R"]:
    ids,y,conf,basis=r[:4]; ex=r[4] if len(r)>4 else {}
    d={"ids":ids,"公元年":y,"可信度":conf,"依據":basis,"第二步":True}
    if "季" not in ex and "月" not in ex: d.update({"季":"","月":None,"閏":False})
    d.update(ex); ov["rules"].append(d)
json.dump(ov,open(p,'w'),ensure_ascii=False,indent=1)
subprocess.run(["python3","scripts/date_auto.py",vol],cwd=R,check=True,stdout=subprocess.DEVNULL)
s=json.load(open(R+f'data/dated/{vol}.json'))['sentences']
print(vol,len(g["R"]),"條規則；存疑（不含前史）",sum(1 for x in s if x.get('可信度')=='存疑' and x.get('歸類')!='前史'))
