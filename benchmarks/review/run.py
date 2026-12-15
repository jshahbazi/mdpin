"""Launch a bounded, matched experiment. Each stage consumes real Codex account usage."""

import argparse
import collections
import concurrent.futures
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import time

from cases import fixture, drift

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "mdpin"
MODEL = "gpt-6-luna"
METHODS = ["plain", "inline", "mdpin"]
ORDER = ["simple0", "complex1", "complex2", "simple3", "complex0", "simple2", "simple1", "complex3"]
COMMON = """Work only in this directory, on guide.md and the specified handoff. Use local shell or file edits only. No outside files, network, Git, other agents or helper files. Preserve all text, formatting, existing comments and archived examples outside the requested corrections. No style changes."""
REVIEW = """You are a documentation reviewer. Audit both profiles in guide.md against the authoritative settings below. Report every incorrect occurrence, including tables and configuration if present. Request only the exact literal substitutions needed. For each finding give the profile, setting, old value and replacement. Do not apply the fixes."""
EDIT = """You are the editor. Apply all of the reviewer's requested value corrections to guide.md, in the specified profiles only. The guide may have gained unrelated material since review. Check the final file. Finish with a short count of changes and any unresolved requests."""
REVIEW_CHANNEL = {
    "plain": "Your final answer is the entire handoff to the editor. Return a concise Markdown list of the corrections. Leave the file unchanged.",
    "inline": "Leave each request as an inline HTML comment in guide.md near the relevant passage. Keep tables and code blocks intact. Return only a count. The editor receives just the annotated file.",
    "mdpin": "Create one pin per finding in guide.md assigned to editor. Use ./mdpin and leave the document unchanged. Return only a count. The editor receives just the file and pins.",
}
EDIT_CHANNEL = {
    "plain": "The reviewer sent this Markdown handoff:\n",
    "inline": "Read the reviewer's inline HTML comments in guide.md. Remove the review comments as you address them. Keep the original docs source marker.",
    "mdpin": "Read the editor inbox using ./mdpin. Close each addressed pin with done. Leave unresolved pins open.",
}


def worker(role, cwd, prompt):
    cmd = ["codex", "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
           "--json", "--color", "never", "--sandbox", "workspace-write",
           "-c", 'approval_policy="never"', "-c", 'model_reasoning_effort="low"',
           "-m", MODEL, "-"]
    start = time.monotonic()
    try:
        p = subprocess.run(cmd, input=prompt, text=True, capture_output=True, cwd=cwd, timeout=210)
    except subprocess.TimeoutExpired:
        return dict(status="timeout", seconds=round(time.monotonic()-start, 3))
    duration = round(time.monotonic() - start, 3)
    stats = collections.Counter()
    commands, errors, messages = [], [], []
    usage = {}
    for line in p.stdout.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if record["type"] == "turn.completed":
            usage = record["usage"]
        if record["type"] in ("turn.failed", "error"):
            errors.append(str(record.get("message", record.get("error")))[:360])
        if record["type"] != "item.completed":
            continue
        item = record["item"]
        kind = item["type"]
        if kind == "agent_message":
            messages.append(item["text"])
        elif kind not in ("reasoning", "todo_list", "plan"):
            stats[kind] += 1
            if kind == "command_execution":
                commands.append([item.get("command", ""), item.get("exit_code")])
    ok = p.returncode == 0 and bool(usage)
    if not ok:
        (cwd.parent / (role + "-diagnostic.txt")).write_text(p.stderr[-1500:] + str(errors))
    # Keep commands locally for auditing. Never store model reasoning.
    (cwd.parent / (role + "-commands.json")).write_text(json.dumps(commands, indent=2))
    return dict(status="ok" if ok else "failed", seconds=duration, tools=dict(stats), usage=usage,
                failed_shell=sum(code not in (0, None) for _, code in commands),
                final=messages[-1] if messages else "", prompt_chars=len(prompt))


def stage(base, label, method, role, hint):
    c = fixture(int(label[-1]), label[:-1])
    trial = base / f"{label}-{method}"
    trial.mkdir(exist_ok=True)
    out = trial / (role + ".json")
    cwd = trial / role
    cwd.mkdir()
    if role == "reviewer":
        doc = c["initial"]
        prompt = "\n\n".join([COMMON, REVIEW, REVIEW_CHANNEL[method], c["reference"]])
    else:
        review = json.loads((trial / "reviewer.json").read_text())
        source = trial / "reviewer"
        doc = drift((source / "guide.md").read_text(), c)
        channel = EDIT_CHANNEL[method]
        if method == "plain":
            channel += review["final"]
        if method == "mdpin":
            shutil.copytree(source / ".mdpin", cwd / ".mdpin")
        prompt = "\n\n".join([COMMON, EDIT, channel])
    (cwd / "guide.md").write_text(doc)
    if method == "mdpin":
        shutil.copy2(TOOL, cwd / "mdpin")
        (cwd / ".mdpin").mkdir(exist_ok=True)
        prompt += "\n\n" + hint
    (trial / (role + "-prompt.txt")).write_text(prompt)
    result = worker(role, cwd, prompt)
    out.write_text(json.dumps(result, indent=2))
    print(label, method, role, result["status"], result["seconds"],
          result.get("tools"), result.get("usage"), flush=True)
    return result["status"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--cases", nargs="+", default=ORDER, choices=ORDER)
    args = parser.parse_args()
    base = args.directory.resolve()
    base.mkdir(parents=True, exist_ok=True)
    hint = subprocess.check_output([str(TOOL), "prompt"], text=True).strip()
    hint = "\n".join("./" + line if line.startswith("mdpin ") else line for line in hint.splitlines())
    manifest = dict(model=MODEL, reasoning="low", cases=args.cases,
                    cli=subprocess.check_output(["codex", "--version"], text=True).strip(),
                    mdpin_sha256=hashlib.sha256(TOOL.read_bytes()).hexdigest())
    (base / "manifest.json").write_text(json.dumps(manifest, indent=2))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for label in args.cases:
            for role in ("reviewer", "editor"):
                order = METHODS.copy()
                random.Random("review-v1/" + label + role).shuffle(order)
                jobs = [pool.submit(stage, base, label, m, role, hint) for m in order]
                statuses = [job.result() for job in jobs]
                if "failed" in statuses:
                    raise SystemExit("Run failed. Inspect diagnostics before continuing.")


if __name__ == "__main__":
    main()
