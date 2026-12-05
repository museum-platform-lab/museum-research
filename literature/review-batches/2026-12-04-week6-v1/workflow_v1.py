"""Resume the Museum Week 6 OpenAlex workflow. Run --help for configuration."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import export_openalex
import merge_exports
import review_local
import screen_v1 as v1

BASE = Path(__file__).resolve().parent
QUERIES = ("OA-domain", "OA-sufficiency", "OA-citation")


def write_json(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                     encoding="utf8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
    os.replace(f.name, path)


def report(work, state, **details):
    status = dict(state=state, **details)
    write_json(work/"status.json", status)
    print(json.dumps(status, ensure_ascii=False))
    return status


@contextmanager
def lock(work):
    # OS locks are released even if the process is interrupted.
    with (work/".run.lock").open("a+b") as f:
        if not f.tell():
            f.write(b"1")
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def blank(rows):
    return [dict(r, **dict.fromkeys(v1.FIELDS, "")) for r in rows]


def save_once(path, rows):
    if path.exists():
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp)/"rows.csv"
        v1.save(staged, rows)
        staged.replace(path)


def ready(path, keys, source):
    rows = v1.index(v1.read(path))
    if set(rows) != set(keys):
        raise ValueError("Unexpected IDs in "+str(path))
    for key,r in rows.items():
        if any(r.get(k) != value for k,value in source[key].items()):
            raise ValueError("Source metadata edited in "+str(path))
    if any(not all(r.get(f) for f in v1.FIELDS) for r in rows.values()):
        return None
    return v1.validate(path, keys, source)


def initialize(a, work):
    run = work/"review"
    if run.exists():
        return run
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        stage = Path(tmp)
        data = a.input
        if data is None:
            for name in QUERIES:
                folder = a.raw/name
                path = folder/"run-log.txt"
                log = json.loads(path.read_text(encoding="utf8")) if path.exists() else {}
                if log.get("status") != "complete" or len(list(folder.glob("*.json"))) != log.get("pages"):
                    export_openalex.run(SimpleNamespace(archive=a.archive, out=a.raw, query=name))
            for name in QUERIES:
                log = json.loads((a.raw/name/"run-log.txt").read_text(encoding="utf8"))
                if log["status"] != "complete":
                    raise ValueError("Incomplete OpenAlex export: "+name)
            data = stage/"merged.csv"
            merge_exports.main(SimpleNamespace(raw=a.raw, csv=[], out=data))
        v1.prepare(SimpleNamespace(input=data, size=a.size, out=stage/"review", protocol=a.protocol))
        (stage/"review").replace(run)
    return run


def model_review(a, sheet, output, source, ids):
    if not output.exists():
        review_local.main(SimpleNamespace(sheet=sheet, output=output, protocol=a.protocol,
                                          model=a.model, url=a.url))
    return v1.validate(output, ids, source)


def workflow(a):
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    with lock(work):
        config = dict(input=str(a.input.resolve()) if a.input else None,
                      input_hash=v1.digest(a.input) if a.input else None,
                      archive=None if a.input else v1.digest(a.archive),
                      raw=None if a.input else str(a.raw.resolve()), size=a.size,
                      protocol=v1.digest(a.protocol))
        config_path = work/"settings.json"
        if config_path.exists() and json.loads(config_path.read_text()) != config:
            raise ValueError("Scope, input or protocol changed. Use a new --work directory.")
        write_json(config_path, config)
        run = initialize(a, work)
        source_path = run/"01_all_records.csv"
        ctx = json.loads((run/"context.json").read_text())
        if v1.digest(source_path) != ctx["input"] or ctx["protocol"] != config["protocol"]:
            raise ValueError("Modified input or protocol; use a new run")
        source = v1.index(v1.read(source_path))
        ids = ctx["pilot"]
        if not a.model:
            return report(work, "model_required", records=len(source), pilot=len(ids))
        engine = dict(model=a.model, url=a.url, reviewer=v1.digest(Path(review_local.__file__)))
        engine_path = work/"model.json"
        if engine_path.exists() and json.loads(engine_path.read_text()) != engine:
            raise ValueError("Model or reviewer changed; use a new run and evaluate its pilot.")
        write_json(engine_path, engine)
        pilot_path = run/"pilot-model.csv"
        pilot = model_review(a, run/"pilot.csv", pilot_path, source, ids)
        human_path = run/"pilot-independent.csv"
        human = ready(human_path, ids, source)
        if human is None:
            return report(work, "pilot_independent_review", sheet=str(human_path),
                          predictions=dict(Counter(r["v1_decision"] for r in pilot.values())))
        if not any(source[k]["abstract"].strip() for k in ids):
            return report(work, "pilot_without_abstracts")
        conflicts = [k for k in ids if pilot[k]["v1_decision"] != human[k]["v1_decision"]]
        comparison = [dict(record_id=k, model=pilot[k]["v1_decision"], human=human[k]["v1_decision"])
                      for k in ids]
        assessment = dict(pilot=len(ids), agreements=len(ids)-len(conflicts),
                          disagreements=len(conflicts), comparison=comparison)
        write_json(run/"pilot-evaluation.json", assessment)
        gate = dict(model=v1.digest(pilot_path),human=v1.digest(human_path))
        if conflicts:
            # A revised first/second read gets a fresh adjudication sheet.
            key = gate["model"][:8]+gate["human"][:8]
            path = run/("pilot-adjudication-"+key+".csv")
            save_once(path, blank(source[k] for k in conflicts))
            resolved = ready(path, conflicts, source)
            if resolved is None:
                return report(work, "pilot_adjudication", disagreements=len(conflicts), sheet=str(path))
            pilot.update(resolved)
            gate["adjudication"] = v1.digest(path)
        if len(conflicts) == len(ids):
            return report(work, "pilot_failed", reason="No matching pilot decisions; recalibrate the model or protocol.")
        assessed = run/"evaluated-pilot.json"
        previously_evaluated = assessed.exists() and json.loads(assessed.read_text()) == gate
        write_json(assessed, gate)
        if not a.full or not previously_evaluated:
            return report(work, "pilot_evaluated", agreements=assessment["agreements"], pilot=len(ids),
                          next="Run with --full after accepting the pilot assessment.")
        approved = run/"full-pilot.json"
        if approved.exists() and json.loads(approved.read_text()) != gate:
            raise ValueError("Pilot decisions changed after full run opened; use a new workspace")
        write_json(approved, gate)
        other_ids = source.keys()-pilot.keys()
        decisions = dict(pilot)
        if other_ids:
            todo = run/"remaining.csv"
            save_once(todo, blank(r for k,r in source.items() if k in other_ids))
            decisions.update(model_review(a, todo, run/"remaining-model.csv", source, other_ids))
        ordered = [decisions[k] for k in source]
        out = run/"02_after_screening_v1.csv"
        save_once(out, ordered)
        if v1.validate(out, source, source) != decisions:
            raise ValueError("Published labels differ from evaluated decisions")
        exclusions = sorted((k for k,r in decisions.items() if r["v1_decision"]=="EXCLUDE"),
                            key=lambda k:hashlib.sha256(("w6-audit:"+k).encode()).digest())
        sample = exclusions[:(len(exclusions)+4)//5]
        disputed = []
        if sample:
            path = run/"crosscheck-20pct.csv"
            save_once(path, blank(source[k] for k in sample))
            audit = ready(path, sample, source)
            if audit is None:
                return report(work, "exclusion_crosscheck", records=len(source), sample=len(sample), sheet=str(path))
            disputed = [k for k in sample if audit[k]["v1_decision"] != decisions[k]["v1_decision"]]
            if disputed:
                path2 = run/("audit-adjudication-"+v1.digest(path)[:16]+".csv")
                save_once(path2, blank(source[k] for k in disputed))
                final = ready(path2, disputed, source)
                if final is None:
                    return report(work, "audit_adjudication", disputes=len(disputed), sheet=str(path2))
                decisions.update(final)
        # Regenerate the audited view if an independent audit is corrected.
        with tempfile.TemporaryDirectory(dir=run) as tmp:
            staged = Path(tmp)/"audited.csv"
            v1.save(staged,[decisions[k] for k in source])
            staged.replace(run/"02_after_screening_v1_audited.csv")
        return report(work, "v1_reviewed", records=len(source), independently_checked=len(sample),
                      audit_disagreements=len(disputed), counts=dict(Counter(r["v1_decision"] for r in decisions.values())))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work", type=Path, default=BASE/"v1-auto")
    p.add_argument("--raw", type=Path, default=BASE/"raw-pages")
    p.add_argument("--archive", type=Path, default=BASE.parent.parent/"week6-paper1-closeout-2026-11-22.zip")
    p.add_argument("--protocol", type=Path, default=BASE/"scope-and-review-plan.md")
    p.add_argument("--input", type=Path, help="Already merged Week 6 CSV, instead of exporting OpenAlex")
    p.add_argument("--size", type=int, default=24)
    p.add_argument("--model", default=os.getenv("MUSEUM_V1_MODEL"))
    p.add_argument("--url", default=os.getenv("MUSEUM_V1_URL","http://127.0.0.1:11434/v1/chat/completions"))
    p.add_argument("--full", action="store_true", help="Continue to remaining records once pilot is accepted")
    args = p.parse_args()
    try:
        workflow(args)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print("Workflow stopped:", exc, file=sys.stderr)
        sys.exit(1)
