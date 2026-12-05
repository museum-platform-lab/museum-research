"""Museum Paper 1, Week 6. Run with Python 3.9+. See --help.

prepare reads a deduplicated 01_all_records.csv with record_id,title,abstract.
evaluate compares the pilot worksheet with independent labels. publish merges
completed review rows back onto the original metadata after pilot clearance.
Use a new output directory for each revised input or protocol.
"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

FIELDS = ["v1_decision", "v1_reason", "v1_note"]
CODES = set("IC-P IC-I IC-L IC-T IC-Y IC-E EC-D EC-O EC-S EC-N".split())


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save(path, data):
    # Exclusive creation keeps prior decisions intact on a rerun.
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def index(rows):
    keyed = {r["record_id"]: r for r in rows}
    if not rows or "" in keyed or len(rows) != len(keyed):
        raise ValueError("Expected nonempty unique record_id values")
    return keyed


def prepare(a):
    if not a.input:
        raise ValueError("Supply the deduplicated database export with --input")
    rows = read(a.input)
    index(rows)
    if any("title" not in r or "abstract" not in r or any(k in r for k in FIELDS) for r in rows):
        raise ValueError("Input needs title and abstract columns, with no prior V1 columns")
    seen = set()
    for r in rows:
        doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", (r.get("doi") or "").strip().lower())
        meta = tuple(" ".join((r.get(k) or "").lower().split()) for k in ("title","authors","year"))
        keys = ([("doi",doi)] if doi else []) + ([meta] if all(meta) and not r.get("version_check") else [])
        if any(k in seen for k in keys):
            raise ValueError("Resolve duplicate before screening: " + r["record_id"])
        seen.update(keys)
    if a.size < 1:
        raise ValueError("Positive pilot size required")
    ordered = sorted(rows, key=lambda r: hashlib.sha256(("museum-week6:"+r["record_id"]).encode()).digest())
    pilot = ordered[:a.size]
    a.out.mkdir(parents=True, exist_ok=False)
    save(a.out/"01_all_records.csv", rows)
    save(a.out/"pilot.csv", [dict(r, **dict.fromkeys(FIELDS, "")) for r in pilot])
    save(a.out/"pilot-independent.csv", [dict(r, **dict.fromkeys(FIELDS, "")) for r in pilot])
    save(a.out/"pilot-rule-check.csv", [dict(record_id=r["record_id"], title=r["title"],
         proposal="" if r["abstract"].strip() else "Unsure",
         reason="Read title and abstract" if r["abstract"].strip() else "Missing abstract; IC-P/IC-I need verification")
         for r in pilot])
    (a.out/"context.json").write_text(json.dumps({"input":digest(a.out/"01_all_records.csv"),
        "pilot":[r["record_id"] for r in pilot],"protocol":digest(a.protocol)}))
    print("Prepared", len(rows), "pilot",len(pilot),"pilot with abstract",sum(bool(r["abstract"].strip()) for r in pilot))


def validate(path, ids, originals):
    rows = index(read(path))
    if set(rows) != set(ids):
        raise ValueError("Review IDs differ: "+str(path))
    for key, r in rows.items():
        if any(r.get(k) != v for k,v in originals[key].items()):
            raise ValueError("Edited source metadata: "+key)
        d = r["v1_decision"]
        codes = set(re.split(r"[,/\s]+",r["v1_reason"].strip()))
        if d not in ("INCLUDE","EXCLUDE","Unsure") or not codes <= CODES or not r["v1_note"].strip():
            raise ValueError("Incomplete decision or invalid criterion: "+key)
        if not r["abstract"].strip() and d != "Unsure":
            raise ValueError("Missing abstract requires Unsure: "+key)
        if d == "INCLUDE" and any(c.startswith("EC-") for c in codes):
            raise ValueError("Inclusion with exclusion criterion: "+key)
        if d == "EXCLUDE" and (not any(c.startswith("EC-") for c in codes) and not codes & {"IC-L","IC-T","IC-Y"}):
            raise ValueError("Missing exclusion criterion: "+key)
    return rows


def run(a):
    if a.stage == "prepare":
        return prepare(a)
    source = a.out/"01_all_records.csv"
    ctx = json.loads((a.out/"context.json").read_text())
    if digest(source) != ctx["input"] or digest(a.protocol) != ctx["protocol"]:
        raise ValueError("Input/protocol changed; start a new pilot")
    original = index(read(source))
    pilot = validate(a.out/"pilot.csv",ctx["pilot"],original)
    other = validate(a.out/"pilot-independent.csv",ctx["pilot"],original)
    conflicts = [k for k in pilot if pilot[k]["v1_decision"] != other[k]["v1_decision"]]
    print("Pilot exact agreement:",len(pilot)-len(conflicts),"/",len(pilot),"conflicts:",conflicts)
    if not any(original[k]["abstract"].strip() for k in pilot):
        raise ValueError("No substantive pilot: obtain abstracts and re-pilot")
    gate = {k:digest(a.out/k) for k in ("context.json","pilot.csv","pilot-independent.csv")}
    if conflicts:
        resolved = validate(a.out/"pilot-adjudication.csv",conflicts,original)
        pilot.update(resolved)
        gate["pilot-adjudication.csv"] = digest(a.out/"pilot-adjudication.csv")
    if a.stage == "evaluate":
        (a.out/"evaluation.json").write_text(json.dumps(gate))
        return
    if json.loads((a.out/"evaluation.json").read_text()) != gate:
        raise ValueError("Re-evaluate current pilot before full screening")
    if a.stage == "full":
        rest = [dict(r, **dict.fromkeys(FIELDS,"")) for k,r in original.items() if k not in pilot]
        if rest:
            save(a.out/"remaining.csv",rest)
        return
    ids = set(original)-set(pilot)
    remaining = validate(a.out/"remaining.csv",ids,original) if ids else {}
    result = [dict(r, **{f:(pilot if k in pilot else remaining)[k][f] for f in FIELDS}) for k,r in original.items()]

    excluded = sorted((r for r in result if r["v1_decision"] == "EXCLUDE"),
                      key=lambda r: hashlib.sha256(("w6-audit:"+r["record_id"]).encode()).digest())
    audit = excluded[:(len(excluded)+4)//5]
    if a.stage == "audit":
        published = validate(a.out/"02_after_screening_v1.csv",original,original)
        second = validate(a.out/"crosscheck-20pct.csv",[r["record_id"] for r in audit],original) if audit else {}
        differences = [k for k,r in second.items() if r["v1_decision"] != published[k]["v1_decision"]]
        print("Exclusions independently checked",len(second),"disagreements",len(differences),differences)
        return
    save(a.out/"02_after_screening_v1.csv",result)
    if audit:
        save(a.out/"crosscheck-20pct.csv",[dict(r, **dict.fromkeys(FIELDS,"")) for r in audit])
    print(dict(Counter(r["v1_decision"] for r in result)), "independent exclusion checks due",len(audit))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["prepare","evaluate","full","publish","audit"])
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--protocol",type=Path,required=True,help="Museum Paper 1 eligibility rules")
    p.add_argument("--input",type=Path)
    p.add_argument("--size",type=int,default=4)
    run(p.parse_args())
