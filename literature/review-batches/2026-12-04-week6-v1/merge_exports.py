"""Merge raw OpenAlex search pages and optional normalized database exports.
All source/query IDs are retained. Accepts additional CSV files with columns
source,source_id,query_id,title,authors,year,doi,abstract. A title/author/year
match with conflicting DOIs stays separate and is marked for inspection.
"""
import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from screen_v1 import read, save

def normal(s):
    return " ".join(unicodedata.normalize("NFKC",s or "").casefold().split())

def records(root):
    for folder in sorted(root.glob("OA-*")):
        for path in sorted(folder.glob("*.json")):
            for w in json.loads(path.read_bytes())["results"]:
                index = w.get("abstract_inverted_index") or {}
                tokens = sorted((i,word) for word,positions in index.items() for i in positions)
                yield dict(source="OpenAlex",source_id=w["id"],query_id=folder.name,
                           title=w.get("display_name") or "",year=str(w.get("publication_year") or ""),
                           authors="; ".join(a["author"]["display_name"] or "" for a in w["authorships"]),
                           doi=w.get("doi") or "",abstract=" ".join(word for _,word in tokens))

def main(a):
    distinct = {}
    for r in records(a.raw):
        distinct[(r["source"],r["source_id"],r["query_id"])] = r
    for path in a.csv:
        for r in read(path):
            if any(k not in r for k in ("source","source_id","query_id","title","authors","year","doi","abstract")):
                raise ValueError("Missing fields: "+str(path))
            if not all(r[k].strip() for k in ("source","source_id","query_id")):
                raise ValueError("Missing provenance: "+str(path))
            distinct[(r["source"],r["source_id"],r["query_id"])] = r
    rows = list(distinct.values())
    if not rows:
        raise ValueError("No source records")
    # Join source IDs and DOIs before considering bibliographic fallback keys.
    parent = list(range(len(rows)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    keys = {}
    bibliographic = defaultdict(list)
    dois = []
    for i,r in enumerate(rows):
        doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)","",normal(r["doi"]))
        dois.append(doi)
        identities = [(r["source"],r["source_id"])]
        if doi:
            identities.append(("doi",doi))
        for key in identities:
            parent[root(i)] = root(keys.setdefault(key,i))
        meta = tuple(normal(r[k]) for k in ("title","authors","year"))
        if all(meta):
            bibliographic[meta].append(i)
    known = defaultdict(set)
    for i,doi in enumerate(dois):
        if doi:
            known[root(i)].add(doi)
    conflict_ids = set()
    for bucket in bibliographic.values():
        groups = {root(i) for i in bucket}
        pool = set().union(*(known[g] for g in groups))
        if len(pool) > 1:
            conflict_ids.update((rows[i]["source"], rows[i]["source_id"]) for i in bucket)
        if len(pool) <= 1:
            g = min(groups)
            for other in groups:
                parent[other] = g
            known[g] = pool
    merged = defaultdict(list)
    for i,r in enumerate(rows):
        merged[root(i)].append(r)
    result = []
    for members in merged.values():
        best = max(members,key=lambda r:(bool(r["title"]),len(r["abstract"]),len(r["authors"])))
        ids = sorted({r["source"]+"|"+r["source_id"] for r in members})
        rid = hashlib.sha256(ids[0].encode()).hexdigest()[:24]
        entry = {k:best[k] for k in ("title","abstract","authors","year","doi")}
        entry["version_check"] = "CONFLICTING_DOI" if any((r["source"],r["source_id"]) in conflict_ids for r in members) else ""
        entry["doi"] = entry["doi"] or next((r["doi"] for r in members if r["doi"]),"")
        result.append(dict(record_id=rid,**entry,source_ids=json.dumps(ids),
                      provenance=json.dumps(sorted((r["source"],r["source_id"],r["query_id"]) for r in members))))
    save(a.out, sorted(result,key=lambda r:r["record_id"]))
    print("Source-query rows",len(rows),"unique",len(result),"with abstract",sum(bool(r["abstract"].strip()) for r in result))
if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--csv",type=Path,nargs="*",default=[])
    main(p.parse_args())
