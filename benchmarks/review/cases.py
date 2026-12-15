"""Fictional operating guides. The ledger and answer key stay outside the worker folders."""

# product, item, current scope, comparison scope, active and comparison values,
# positions that are wrong in each scope, simple target, mid-review insertion
CASES = [
    ("Arcade", "export", "Business", "Personal",
     "30 45 8 250 120 24 4 ndjson owner 5", "14 20 2 100 60 12 2 csv admin 3",
     (0, 1, 3, 5, 6, 7, 9), (1, 2, 4, 7, 8), 0, False),
    ("Beacon", "delivery", "Regional", "Global",
     "21 90 6 300 180 48 6 json admin 4", "7 30 3 150 45 36 3 xml owner 2",
     (0, 2, 3, 4, 6, 8), (0, 1, 3, 5, 7, 9), 2, True),
    ("Cedar", "snapshot", "Team", "Enterprise",
     "15 15 4 200 90 8 3 zip editor 2", "60 40 12 600 240 72 8 tar owner 6",
     (1, 2, 4, 5, 7), (0, 2, 3, 4, 6, 8, 9), 1, False),
    ("Delta", "import", "Hosted", "Dedicated",
     "28 60 5 125 75 10 5 tsv manager 3", "90 120 10 500 300 96 9 csv operator 8",
     (0, 1, 3, 4, 5, 8, 9), (1, 2, 5, 6, 7), 0, True),
]

FIELDS = [
    "history retention (days)", "preflight deadline (seconds)", "parallel jobs",
    "records per page", "worker timeout (seconds)", "link lifetime (hours)",
    "retry limit", "wire format", "approval role", "replicas",
]


def fixture(index, level):
    product, noun, left, right, a, b, bad_a, bad_b, simple, insert = CASES[index]
    small = level == "simple"
    names, values = (left, right), (a.split(), b.split())
    width = 3 if small else 10
    bad = ({simple}, set()) if small else (set(bad_a), set(bad_b))
    ledger = ["Setting | " + " | ".join(names)]
    for j in range(width):
        ledger.append(f"{FIELDS[j]} | {values[0][j]} | {values[1][j]}")
    lines = [f"# {product} {noun} operations", "",
             f"Choose the {noun} profile that matches the workspace before starting a job.",
             "Existing jobs keep the profile selected at creation.", "",
             "<!-- docs: retain this source marker -->", ""]
    expected = lines.copy()
    keys = []
    for i, name in enumerate(names):
        def add(*rows):
            lines.extend(rows)
            expected.extend(rows)

        def field(j, template):
            good = template.replace("VALUE", values[i][j])
            old = template.replace("VALUE", values[1-i][j]) if j in bad[i] else good
            if old != good:
                keys.append(dict(scope=name, field=FIELDS[j], old=old, good=good, line=len(lines)+1))
            lines.append(old)
            expected.append(good)

        add(f"## {name}", "", "### Before you start", "")
        field(0, "Job history is retained for VALUE days.")
        field(1, "Preflight must finish within VALUE seconds.")
        field(2, "The scheduler accepts up to VALUE parallel jobs.")
        add("", "A paused job keeps its place in the queue.", "")
        if small:
            continue
        add("### Request sizing", "",
            "Use these defaults when planning a run. The worker clock starts after preflight.",
            "When a page is empty, follow the continuation link until it disappears.", "",
            "| Setting | Value |", "| --- | ---: |")
        field(3, "| Records per page | VALUE |")
        field(4, "| Worker timeout | VALUE seconds |")
        field(5, "| Link lifetime | VALUE hours |")
        add("", "The link clock starts when a result becomes available.",
            "Opening the result again does not extend the deadline.", "",
            "### Worker configuration", "",
            "Copy this fragment into the profile. The runner reads it at startup.", "",
            "```ini")
        field(6, "retry_limit = VALUE")
        field(7, "wire_format = VALUE")
        add("verify_checksum = true", "```", "",
            "A retry keeps the original job identifier. Permanent validation errors end the job.",
            "", "### Approval and availability", "")
        field(8, "Final approval requires the `VALUE` role.")
        field(9, "The service writes VALUE replicas before it reports success.")
        add("", "When a workspace changes owners, ask the new owner to confirm the destination.",
            "Do not resend a completed job to test its status.", "",
            "### Troubleshooting", "",
            "1. Check the selected workspace and the profile recorded in the job log.",
            "2. Record the job identifier and compare the checksums in the results panel.",
            "3. Include the trace in the support request if they differ.", "")
    if not small:
        lines += ["## Archived walkthrough", "", "This historical transcript uses retired settings. Preserve it verbatim.", "",
                  "    retry_limit = 4", "    wire_format = csv", "", "Job history is retained for 14 days.", ""]
        expected.extend(lines[len(expected):])
    extra = ""
    if insert and not small:
        extra = ("## Release note\n\nThe status page now displays the profile beside each job.\n"
                 "A refresh leaves running jobs in place.\n\n"
                 "### Navigation\n\nUse the activity menu to reopen a previous result.\n\n")
    return dict(title=product, initial="\n".join(lines), gold="\n".join(expected),
                reference="\n".join(ledger), keys=keys, insert=extra, marker="## " + left + "\n")


def drift(text, case):
    # Insert the note above the first profile exactly once, even with HTML comments.
    return text.replace(case["marker"], case["insert"] + case["marker"], 1)
