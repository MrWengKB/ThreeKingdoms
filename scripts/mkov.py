"""helper: python3 mkov.py vol spec.py → data/dating/vol_overrides.json
spec defines NOTE, SEEDS, R = [(ids, year, conf, basis, extra dict)]"""
import json,sys,runpy
vol,spec=sys.argv[1],sys.argv[2]
g=runpy.run_path(spec)
rules=[]
for r in g["R"]:
    ids,y,conf,basis=r[:4]; ex=r[4] if len(r)>4 else {}
    d={"ids":ids,"公元年":y,"可信度":conf,"依據":basis}
    if "季" not in ex and "月" not in ex: d.update({"季":"","月":None,"閏":False})
    d.update(ex); rules.append(d)
out={"_說明":g["NOTE"],"seeds":g.get("SEEDS",{}),"rules":rules}
open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))),f'data/dating/{vol}_overrides.json'),'w').write(json.dumps(out,ensure_ascii=False,indent=1))
