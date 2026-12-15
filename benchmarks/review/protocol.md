# Agent review protocol

Freeze the cases, prompts and evaluation rules before running the agents. The goal is to measure one review and one repair in a shared workspace. The test uses synthetic settings to make every correction checkable.

- Run four matched guides at each difficulty, with three methods per guide. Launch the three reviewers concurrently in separate directories. After all three finish, launch three fresh editors in separate directories. The same CLI, model, low reasoning setting, time limit and sandbox apply throughout. Shuffle launch order deterministically.
- Each simple guide has one wrong value in six active fields. Each complex guide has 12 wrong values in 20 active fields, repeated content across profiles, tables, code and a protected archive. Beacon and Delta receive the same nine-line insertion across methods between review and repair in complex runs only.
- The reviewer gets the reference. The editor sees only the guide, handoff and instructions. In plain, pass the final Markdown message verbatim. In inline, pass the annotated guide. In mdpin, pass the guide and pin directory. Include the usage hint for both mdpin roles. Require inline comment removal and pin closure. Limit each role to 210 seconds. No follow-up coaching, selective retries or human repairs. Report any infrastructure failures separately.
- Primary quality measures are corrected target values, unresolved targets, incorrect edits to other content, and exact final document matches. A target counts once when the intended literal is correct in the right profile and setting. Count other content changes by affected lines after accounting for target substitutions and review markup. Count leftover markup and open threads separately. Check every non-exact result manually against the frozen key. Track any reviewer changes outside permitted markup.
- Measure elapsed process seconds for both roles summed per handoff. Count completed shell, file-edit and other action events, excluding messages, reasoning and plans. A batch in one action counts once. Sum CLI input plus output, also report cached input, uncached input and output separately. Include repeated context, tool feedback, instructions and startup. Do not infer dollars or latency outside this environment.
- Compare methods within a matched guide and summarize by difficulty. Report all cases. The guide is the unit of comparison. Four examples per difficulty support a descriptive pilot only.

## Supplemental check

After the first simple run, one reviewer looked for a nonexistent handoff file and another struggled with a duplicate quote. Retain that run. Use fresh agents for all three methods on four additional matched guides, two per difficulty. Change the common opening to tell the agent to read the guide and say that all instructions are in the message. Choose unique incorrect passages for each target. Use the same scoring and roles. Report these 12 handoffs separately since both the prompt and the values change. This tests sensitivity to the combination and cannot isolate either cause.

After two simple plain reviewers asked for a handoff file, add an intermediate prompt-only check. Run the two simple guides selected for the supplement (Arcade and Cedar) with the original repeated text and the clarified opening, using all three methods again. This adds six handoffs. Keep these results separate to distinguish prompt sensitivity from quote uniqueness. Stop after the original and two supplemental sets.

## Reproduction

The harness uses Python 3.9+, the local mdpin executable and an authenticated Codex CLI. The original run used Codex CLI 0.169.0 with `gpt-6-luna` at low reasoning effort. Each role starts a separate ephemeral CLI process in a new folder. The experiment uses the workspace-write sandbox, never approves escalation, and does not load personal CLI configuration. It sends synthetic prompts through the signed-in account. Running all three sets uses 84 live agent sessions and can consume significant account quota.

Run from the checkout root with a new scratch directory. The synthetic guides, reference prompts, worker outputs and command records remain in that directory. The workers never need the answer key.

```sh
d=$(mktemp -d)
b=benchmarks/review
python3 "$b/run.py" "$d/primary"
python3 "$b/control.py" "$d/prompt" --prompt-only
python3 "$b/control.py" "$d/unique"
python3 "$b/score.py" "$d/primary" --prompt "$d/prompt" --unique "$d/unique" \
  --csv "$d/results.csv" --audit "$d/evidence.json"
```

Use `--cases simple0` with `run.py` for one matched six-session wave. The mdpin build under test is the root executable. Its SHA-256 is `3da8c0e3d6f51144cd43c63ed14b72d36c77d51425030f2650d6b1dd7f326d26`. The tool hint comes from `mdpin prompt` with an explicit `./` executable prefix so the worker needs no installation.

## Reading the data

Each CSV row covers a reviewer and a fresh editor. `primary` is the original run, `prompt` repeats two simple inputs with the opening line clarified, and `unique` uses that clarification plus unique incorrect passages. The four guide indices 0–3 correspond to Arcade, Beacon, Cedar and Delta.

- `fixed` and `missed` refer to seeded incorrect fields. `new_errors` counts initially correct active fields made wrong. `exact` compares the entire final guide to the target document, including the scheduled insertion.
- `other_lines` counts affected lines after neutralizing missed substitutions and removing review comments. It includes new field errors and formatting changes. Do not add it to `new_errors`. `reviewer_other_lines` compares the reviewer copy, with comments removed, against its source.
- `comments_left` excludes the protected source marker. `pins` counts threads created, including any closed by the reviewer. `pins_open` counts those left unresolved at the end. Pin status is independent of document correctness.
- `actions` counts completed execution and file-change events. `failed_shell` counts nonzero shell exits, which can include searches with no matches. `seconds` sums process runtimes and excludes the wait for other methods. `total` is input plus output. `uncached` is input less cached input. Reasoning tokens are already included in output.
- `evidence.json` includes review messages, comment diffs or pin notes, final diffs against the answer key, field mismatches, output hashes and per-role usage in reviewer/editor order. Raw agent traces and local execution paths stay out of the published evidence.

The two checks use different inputs. `score.py` compares scoped lines to the generated answer key. `values.py` parses the actual reviewer prompt and extracts values from the editor's file. A disagreement on missed fields stops scoring for manual review. A fresh run can produce different results because generation and service latency vary.
