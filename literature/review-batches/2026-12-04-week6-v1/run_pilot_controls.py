"""Run the existing Museum V1 pilot through Ollama, resuming validated records."""
import csv
import hashlib
import json
import sys
import re
import time
import urllib.request
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import screen_v1 as v1
from review_local import RULES

base=Path(__file__).resolve().parent
out=base/"pilot-qwen35-4b-controls"
out.mkdir(exist_ok=True)
source=base/"pilot-openalex"/"seed-controls.csv"
protocol=base/"scope-and-review-plan.md"
rows=v1.read(source)
original=v1.index([{k:v for k,v in r.items() if k not in v1.FIELDS} for r in rows])
settings=dict(model="qwen3.5:4b",protocol=v1.digest(protocol),source=v1.digest(source),
              think=False,temperature=0,num_ctx=8192,num_predict=450)
if (out/"settings.json").exists() and json.loads((out/"settings.json").read_text())!=settings:
    raise ValueError("Changed pilot context")
(out/"settings.json").write_text(json.dumps(settings,indent=2))
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(route,data=None):
    req=urllib.request.Request("http://127.0.0.1:11434"+route,
          json.dumps(data).encode() if data else None,{"Content-Type":"application/json"})
    with opener.open(req,timeout=600) as response:
        return json.load(response)
metadata=request("/api/show",{"model":settings["model"]})
(out/"model-info.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf8")
rules=RULES+"\n"+protocol.read_text(encoding="utf-8-sig")
rules+="\nAt V1 exclude only a clear task outside the scope. Verify unresolved scope at full text using Unsure. Never treat all general RAG as eligible. Give the note in English. Use a short exact quote, at most 25 words."
rules += "\nDecision order: first check the actual evaluated TASK. If clearly outside Museum/domain QA and evidence-grounded QA support/sufficiency/citations/conflict/abstention, EXCLUDE with EC-O. At V1 never exclude for absence of numbers, tables or experimental detail in an abstract. IC-E is a full-text check. For uncertain methodology relevance use Unsure. The quote must be selected exactly from the allowed source sentences in the schema. Explain the actual task in v1_note."
started=time.monotonic()
for n,r in enumerate(rows,1):
    path=out/(r["record_id"]+".json")
    if path.exists():
        result=json.loads(path.read_text(encoding="utf8"))
    else:
        quotes = [r["title"]] if (out/(r["record_id"]+".invalid-0.json")).exists() else [r["title"]]+[x.strip() for x in re.split(r"(?<=[.!?])\s+",r["abstract"]) if x.strip()]
        schema = {"type":"object","properties":{
            "record_id":{"type":"string","enum":[r["record_id"]]},
            "v1_decision":{"type":"string","enum":["INCLUDE","EXCLUDE","Unsure"]},
            "v1_reason":{"type":"string","enum":["IC-P","IC-I","EC-O","EC-S","EC-N","EC-D"]},
            "v1_note":{"type":"string"},
            "quote":{"type":"string","enum":quotes}},
            "required":["record_id","v1_decision","v1_reason","v1_note","quote"],"additionalProperties":False}
        messages=[{"role":"system","content":rules},
                  {"role":"user","content":json.dumps({k:r[k] for k in ("record_id","title","abstract")})}]
        for attempt in range(3):
            t=time.monotonic()
            response=request("/api/chat",dict(model=settings["model"],messages=messages,
                    stream=False,think=False,format=schema,keep_alive="30m",
                    options={k:settings[k] for k in ("temperature","num_ctx","num_predict")}))
            content=response["message"]["content"]
            try:
                decision=json.loads(content)
                quote=decision["quote"].strip()
                if decision["record_id"]!=r["record_id"] or not quote or not any(quote in r[k] for k in ("title","abstract")):
                    raise ValueError("Return correct record ID and an exact nonempty quote from supplied title or abstract")
                candidate=dict(original[r["record_id"]],**{k:decision[k] for k in v1.FIELDS})
                candidate["v1_note"]+=" | "+quote
                check=out/"validation.csv"
                if check.exists():
                    check.unlink()
                v1.save(check,[candidate])
                v1.validate(check,[r["record_id"]],original)
                result=dict(decision=decision,seconds=time.monotonic()-t,attempts=attempt+1,
                            tokens=response.get("eval_count"),prompt_tokens=response.get("prompt_eval_count"),
                            raw=response)
                temp=path.with_suffix(".tmp")
                temp.write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")
                temp.replace(path)
                break
            except (ValueError,KeyError,TypeError) as error:
                (out/(r["record_id"]+f".invalid-{attempt}.json")).write_text(json.dumps(response),encoding="utf8")
                if attempt==2:
                    raise
                schema["properties"]["quote"]["enum"]=[r["title"]]
                messages.extend([{"role":"assistant","content":content},{"role":"user","content":"Fix the JSON result using the exact title as quote: "+str(error)}])
    d=result["decision"]
    for k in v1.FIELDS:
        r[k]=d[k]
    r["v1_note"]+=" | "+d["quote"]+" | qwen3.5:4b"
    print(n,len(rows),r["record_id"],r["v1_decision"],round(result["seconds"],1),flush=True)
final=out/"pilot-model.csv"
if not final.exists():
    v1.save(final,rows)
v1.validate(final,original,original)
summary=dict(counts=dict(Counter(r["v1_decision"] for r in rows)),seconds_this_session=time.monotonic()-started,
             completed=len(rows),context=settings)
(out/"summary.json").write_text(json.dumps(summary,indent=2))
print(json.dumps(summary),flush=True)
