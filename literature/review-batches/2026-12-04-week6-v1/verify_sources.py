import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode
root=Path(sys.argv[1])
qa=root/"verification"
qa.mkdir(exist_ok=True)
rows=[]
for query in ("OA-domain","OA-sufficiency","OA-citation"):
    url=(root/(query+".url.txt")).read_text(encoding="utf-8-sig").strip()
    file=qa/(query+".json")
    status=subprocess.check_output(["curl.exe","-sSL","--max-time","30","-o",str(file),"-w","%{http_code}",url]).decode()
    old=json.loads((root/(query+".response")).read_bytes())["meta"]["count"]
    current=json.loads(file.read_bytes())["meta"]["count"] if status=="200" else None
    rows.append([query,"repeat-query",old,current,old==current,url])
pool={}
for f in root.glob("OA*.response"):
    pool.update({r["id"]:r for r in json.loads(f.read_bytes())["results"]})
for k in sorted(pool,key=lambda v:hashlib.sha256(("W6-qa"+v).encode()).digest())[:5]:
    r=pool[k]
    url="https://api.openalex.org/works/"+k.split("/")[-1]+"?select=id,display_name,publication_year,doi"
    file=qa/(k.split("/")[-1]+".json")
    status=subprocess.check_output(["curl.exe","-sSL","--max-time","30","-o",str(file),"-w","%{http_code}",url]).decode()
    b=json.loads(file.read_bytes()) if status=="200" else {}
    fields=["display_name","publication_year","doi"]
    lhs=[r.get(t) for t in fields]
    rhs=[b.get(t) for t in fields]
    rows.append([k,"source-metadata",json.dumps(lhs,ensure_ascii=False),json.dumps(rhs,ensure_ascii=False),lhs==rhs,url])
with (qa/"checks.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f)
    w.writerow(["query_or_id","check","first","second","match","source_url"])
    w.writerows(rows)
print([(r[0],r[4]) for r in rows])
