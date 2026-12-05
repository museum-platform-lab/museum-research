"""Resume OpenAlex paginated exports from the Museum Week 6 query log; retain raw pages."""
import argparse
import csv
import hashlib
import io
import json
import os
import subprocess
import time
import zipfile
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

def fetch(url, file):
    if file.exists():
        return json.loads(file.read_bytes())
    tmp = file.with_suffix(".tmp")
    for delay in (0, 3, 12):
        time.sleep(delay)
        response = subprocess.run(["curl.exe","-sSL","--max-time","45","-o",str(tmp),"-w","%{http_code}",url],capture_output=True,text=True)
        if response.returncode == 0 and response.stdout == "200":
            try:
                data = json.loads(tmp.read_bytes())
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                if delay == 12:
                    raise ValueError("Incomplete JSON page after retries: "+url) from exc
                continue
            if "results" not in data or "meta" not in data:
                raise ValueError("Unexpected OpenAlex response")
            os.replace(tmp,file)
            return data
        if response.returncode != 0:
            continue
        if response.stdout not in ("429","500","502","503","504","000"):
            break
    raise RuntimeError("HTTP "+response.stdout+" "+response.stderr[:200]+" "+tmp.read_text(errors="replace")[:200])

def run(a):
    with zipfile.ZipFile(a.archive) as z:
        queries = list(csv.DictReader(io.StringIO(z.read("week6-paper1/query-runs.csv").decode("utf-8-sig"))))
    a.out.mkdir(parents=True,exist_ok=True)
    for q in queries:
        if q["database"] != "OpenAlex" or (a.query and q["run_id"] != a.query):
            continue
        folder = a.out/q["run_id"]
        folder.mkdir(exist_ok=True)
        params = dict(parse_qsl(urlsplit(q["request_url"]).query))
        params.update(per_page=100,select="id,doi,display_name,abstract_inverted_index,authorships,publication_year,primary_location",cursor="*")
        periods = [(2016, 2020),(2021,2026)] if q["run_id"] == "OA-domain" else [(2016,2026)]
        ids = set()
        report = {"query": q["exact_query"],"filters":params["filter"],"status":"partial","pages":0,"shards":[]}
        params.pop("cursor")
        try:
            for start,end in periods:
                end_date = "2026-11-21" if end == 2026 else f"{end}-12-31"
                params["filter"] = f"from_publication_date:{start}-01-01,to_publication_date:{end_date}"
                shard = {"filter":params["filter"],"count":0,"read":0}
                report["shards"].append(shard)
                shard_ids = set()
                n = 1
                while True:
                    params["page"] = n
                    url = "https://api.openalex.org/works?"+urlencode(params)
                    file = folder/(hashlib.sha256(url.encode()).hexdigest()+".json")
                    page = fetch(url,file)
                    if n == 1:
                        shard["count"] = page["meta"]["count"]
                    new = {r["id"] for r in page["results"]}
                    if not new and shard["read"] < shard["count"]:
                        raise ValueError("Premature empty page")
                    shard_ids.update(new)
                    ids.update(new)
                    shard["read"] = len(shard_ids)
                    report["pages"] += 1
                    if n*100 >= shard["count"]:
                        break
                    n += 1
                if shard["read"] != shard["count"]:
                    raise ValueError("Source changed or pagination repeated records")
            report["status"] = "complete"
        except (ValueError,OSError,RuntimeError) as exc:
            report["error"] = str(exc)
        report["unique_source_ids"] = len(ids)
        (folder/"run-log.txt").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
        print(q["run_id"],report,flush=True)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--query",choices=["OA-domain","OA-citation","OA-sufficiency"])
    run(p.parse_args())
