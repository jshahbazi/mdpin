"""Score completed handoffs against the frozen keys. Can run while a wave is in progress."""

import argparse
from collections import defaultdict
import csv
import hashlib
from difflib import SequenceMatcher, unified_diff
import json
from pathlib import Path
import re
from statistics import median

from cases import fixture, drift
from control import unique_fixture
from values import mismatches

MARKER = "<!-- docs: retain this source marker -->"
COMMENT = re.compile(r"<!--.*?-->", re.S)


def clean(text):
    """Drop reviewer comments while preserving the existing documentation marker."""
    count = 0
    def sub(m):
        nonlocal count
        if m.group() == MARKER:
            return m.group()
        count += 1
        return "\x00"
    s = COMMENT.sub(sub, text)
    s = re.sub(r"(?m)^[ \t]*\x00[ \t]*\n", "", s)
    s = re.sub(r"[ \t]*\x00", "", s)
    return s, count


def sections(text):
    scope = ""
    for row in text.splitlines():
        if row.startswith("## "):
            scope = row[3:]
        yield scope, row


def changed_lines(before, after):
    chunks = SequenceMatcher(None, before.splitlines(), after.splitlines(), autojunk=False)
    return sum(max(j - i, y - x) for op, i, j, x, y in chunks.get_opcodes() if op != "equal")


def diff(a, b):
    return list(unified_diff(a.splitlines(), b.splitlines(), n=1, lineterm=""))[2:]


def score(trial, group, case):
    label, method = trial.name.split("-")
    metrics = [json.loads((trial / f"{role}.json").read_text()) for role in ("reviewer", "editor")]
    assert all(m["status"] == "ok" for m in metrics), trial
    reviewer = (trial / "reviewer/guide.md").read_text()
    output = (trial / "editor/guide.md").read_text()
    initial = case["initial"]
    gold = drift(case["gold"], case)
    reviewed, annotations = clean(reviewer)
    actual, comments = clean(output)
    original = drift(initial, case)
    final = list(sections(actual))
    missed = [k for k in case["keys"] if (k["scope"], k["good"]) not in final]
    value_errors = mismatches(trial)
    required = {(k["scope"], k["field"]) for k in case["keys"]}
    wrong = {(k["scope"], k["field"]) for k in value_errors}
    assert required & wrong == {(k["scope"], k["field"]) for k in missed}, trial
    # An unchanged target is a miss, not an edit to other content.
    normalized = {(k["scope"], k["old"]): k["good"] for k in missed}
    corrected = "\n".join(normalized.get((scope, row), row) for scope, row in final)
    extras = changed_lines(gold, corrected)
    active, events = 0, []
    if method == "mdpin":
        for p in sorted((trial / "reviewer/.mdpin").glob("*.jsonl")):
            thread = [json.loads(line) for line in p.read_text().splitlines()]
            pin = thread[0]
            copy = trial / "editor/.mdpin" / p.name
            closed = copy.exists() and json.loads(copy.read_text().splitlines()[-1])["op"] == "done"
            active += int(not closed)
            events.append(dict(line=pin["target"]["line"], quote=pin["target"]["quote"],
                               note=pin["note"], already_closed=thread[-1]["op"]=="done", closed=closed))
    inp, cached, out = (sum(m["usage"][k] for m in metrics) for k in
                        ("input_tokens", "cached_input_tokens", "output_tokens"))
    row = dict(group=group, difficulty=label[:-1], guide=case["title"], method=method,
               targets=len(case["keys"]), fixed=len(case["keys"])-len(missed), missed=len(missed),
               new_errors=len(wrong-required), other_lines=extras, exact=int(output==gold), reviewer_other_lines=changed_lines(initial, reviewed),
               inserted_lines=len(case["insert"].splitlines()), comments_added=annotations,
               comments_left=comments, pins=len(events), pins_open=active,
               seconds=round(sum(m["seconds"] for m in metrics),3),
               actions=sum(sum(m["tools"].values()) for m in metrics),
               failed_shell=sum(m["failed_shell"] for m in metrics),
               input=inp, cached=cached, uncached=inp-cached, output=out, total=inp+out)
    detail = dict(misses=[k["scope"]+" / "+k["field"] for k in missed],
                  value_errors=value_errors, extra_diff=diff(gold, corrected), reviewer_diff=diff(initial, reviewed),
                  final_diff=diff(gold, output), pins=events,
                  unchanged=output==original, sha256=hashlib.sha256(output.encode()).hexdigest(),
                  review=diff(initial, reviewer) if method == "inline" else [],
                  stages=[{k: v for k, v in stage.items() if k != "final"} for stage in metrics])
    if method == "plain":
        detail["review"] = metrics[0]["final"].replace(str(trial.resolve()), ".")
    return row, detail


def collect(base, group='primary'):
    make = unique_fixture if group == 'unique' else fixture
    rows, audit = [], {}
    for trial in sorted(base.iterdir()):
        if not (trial / "editor.json").exists():
            continue
        label = trial.name.split("-")[0]
        row, detail = score(trial, group,
                            make(int(label[-1]), label[:-1]))
        rows.append(row)
        audit[trial.name] = detail
    return rows, audit


def summary(rows):
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["group"], r["difficulty"], r["method"]].append(r)
    for name, data in sorted(grouped.items()):
        sums = {k:sum(r[k] for r in data) for k in ("fixed","targets","exact","new_errors","other_lines","comments_left","pins","pins_open")}
        meds = {k:round(median(r[k] for r in data),1) for k in ("seconds","actions","total","uncached","output")}
        print(*name, len(data), sums, meds)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("primary", type=Path)
    p.add_argument("--prompt", type=Path)
    p.add_argument("--unique", type=Path)
    p.add_argument("--csv", type=Path)
    p.add_argument("--audit", type=Path)
    args = p.parse_args()
    rows, audit = collect(args.primary)
    details = dict(primary=audit)
    for name in ("prompt", "unique"):
        if getattr(args, name):
            other, details[name] = collect(getattr(args, name), name)
            rows.extend(other)
    summary(rows)
    if args.csv:
        with args.csv.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    if args.audit:
        args.audit.write_text(json.dumps(details, indent=2, ensure_ascii=False)+"\n")
