"""Second pass. Extract active values directly from worker files and reference prompts."""

import re

PATTERNS = [
    r"history is retained for (\d+)", r"Preflight must finish within (\d+)",
    r"up to (\d+) parallel", r"Records per page\s*\|\s*(\d+)",
    r"Worker timeout\s*\|\s*(\d+)", r"Link lifetime\s*\|\s*(\d+)",
    r"retry_limit\s*=\s*(\d+)", r"wire_format\s*=\s*(\w+)",
    r"approval requires the `(\w+)`", r"service writes (\d+)",
]


def mismatches(task):
    text = (task / "reviewer-prompt.txt").read_text().split("Setting | ")[1].split("\n\n")[0]
    head, *rows = text.strip().splitlines()
    profiles = head.split(" | ")
    fields = [r.split(" | ") for r in rows]
    assert len(profiles) == 2 and len(fields) in (3, 10)
    doc = (task / "editor/guide.md").read_text()
    clean = re.sub(r"<!--.*?-->", "", doc, flags=re.S)
    errors = []
    for p, profile in enumerate(profiles):
        section = clean.split("## " + profile + "\n", 1)[1].split("\n## ", 1)[0]
        for field, pattern in zip(fields, PATTERNS):
            values = re.findall(pattern, section)
            if values != [field[p + 1]]:
                errors.append(dict(scope=profile, field=field[0], found=values, required=field[p + 1]))
    return errors
