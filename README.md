# mdpin

Assign a note to a passage in Markdown, send it to another agent, and track the discussion through edits. One executable, Python 3.9+ standard library, macOS or Linux. Markdown stays untouched until an agent edits it.

## Give it to an agent

Put the executable on the agent's path. For a checkout at `~/development/mdpin`, run

```sh
export PATH="$HOME/development/mdpin:$PATH"
mdpin prompt
```

Copy the output into the agent's instructions. It uses 64 tokens with `o200k_base`. The agent can discover line ranges, reattachment and stdin with `mdpin --help`.

## A review round

From the project containing `guide.md`, the reviewer pins a unique quote.

```sh
export MDPIN_AGENT=reviewer
mdpin add guide.md editor "Correct the retention period to 30 days" --quote "14 days"
```

The editor runs the following in the same project. Replace `a1b2c3d4` with the returned ID.

```sh
export MDPIN_AGENT=editor
mdpin inbox
mdpin show a1b2c3d4
# Edit guide.md with the usual editing tool.
mdpin pass a1b2c3d4 reviewer "Updated retention to 30 days"
```

The reviewer checks the actual change, then closes the thread.

```sh
mdpin inbox reviewer
mdpin done a1b2c3d4 "Verified"
```

Agents with a shared directory see the same inbox immediately. Across clones, commit and exchange `.mdpin/` alongside the reviewed Markdown in each direction, or copy both with paths intact. Passing changes the assignee. The caller handles transport and scheduling.

## Command behavior

- `mdpin add guide.md:12-15 editor "Clarify the limit"` pins whole lines, inclusive and numbered from 1. Use this for repeated phrases. Exact quotes must occur once.
- `mdpin inbox [AGENT]` lists open pins as JSON Lines. It defaults to `MDPIN_AGENT`, or everyone if unset. Add `--all` to include closed pins. An empty inbox produces zero lines.
- `mdpin show ID` returns the full quote, discussion and whether the source changed since the last attachment. Inbox previews clip quotes to 120 characters and notes to 200.
- `mdpin reply ID "question"` keeps the assignee. `mdpin pass ID AGENT [NOTE]` transfers the thread. `mdpin done ID [NOTE]` closes it permanently. Supply `-` as a note to read stdin.
- `MDPIN_AGENT` optionally records the author. Agent names are case-sensitive routing labels. Anyone with write access to the directory can update a pin.
- Writes return a JSON receipt with `id`, `op` and `to`. Errors produce JSON on stderr and a nonzero exit.

## When the document changes

| Anchor | Meaning |
| --- | --- |
| `ok` | Selection remains at the saved position. |
| `moved` | The exact passage is unique and moved. Use `at`. |
| `stale` | Original quote disappeared. Verify the edit before closing. |
| `ambiguous` | The file changed and the selection was or is repeated. |
| `missing` | The file is gone or was renamed. |

Uncertain locations return `was` and omit `at`. To reattach an open pin, use `mdpin move ID renamed.md:8-9` or `mdpin move ID renamed.md --quote "30 days"`. The original selection stays in the thread.

## Storage and tests

The nearest ancestor containing `.git` or `.mdpin` is the workspace, defaulting to the current directory. Paths must resolve inside it. Supported files are UTF-8 `.md`, `.markdown` and `.mdx`.

Each `.mdpin/<id>.jsonl` stores the selected text, relative path, SHA-256 of the source and ordered events. Share it only with agents allowed to read that material. Local writes use a directory lock and atomic replacement. Independent threads use separate files. Concurrent edits to one thread across branches can require a Git merge. Resolve conflicts before running mdpin again.

Run `python3 -m unittest discover -s tests -v` to exercise the CLI and a handoff between two local Git clones.
