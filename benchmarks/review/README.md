# Does mdpin improve agent reviews?

**Use a direct Markdown message for a single reviewer and editor.** In the original complex trials, plain Markdown delivered more correct fixes than mdpin, introduced fewer errors, and took less than half the median time. Keeping a durable queue of open questions could still justify mdpin on a longer project. This experiment did not test that use case.

Across the original trials and follow-ups, plain Markdown and mdpin each produced 10 exact documents out of 14. **mdpin took longer in every matched pair.** Three of its exact documents still had open pins. The follow-ups reused guide templates, so the totals below describe the work performed, with the original and follow-up results separated later.

| Method | Exact guides | Fixed | New errors | Tool actions | Total tokens | Uncached input | Output |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain Markdown | 10/14 | 65/80 | 0 | 56 | 1,736,783 | 356,437 | 7,903 |
| Inline HTML | 5/14 | 62/80 | 3 | 83 | 2,319,933 | 308,290 | 14,537 |
| mdpin | 10/14 | 64/80 | 2 | 144 | 2,996,106 | 352,966 | 18,407 |

Caching matters. mdpin used slightly fewer uncached input tokens than plain Markdown across all sessions, and more than twice the output tokens. Most of the difference in total tokens came from repeated cached context.

## What was tested

I ran each of 14 cases three ways. The 42 handoffs used 84 fresh Codex CLI sessions with GPT-6 Luna at low reasoning effort. Each reviewer compared a fictional operations guide against an authoritative settings table. A fresh editor got the guide and the review, with no access to the reference in its working folder. Each agent had one turn with local tools and could run multiple commands. There were no follow-up repairs.

- **Plain Markdown** passed the reviewer's final list directly to the editor.
- **Inline HTML** passed a copy of the guide annotated with HTML comments. The editor was asked to remove addressed comments.
- **mdpin** passed the guide plus its pin directory. The editor was asked to close addressed pins. Both workers received the tool's short usage prompt.

Each simple review involved one wrong value among six settings across two profiles. Each complex review involved 12 wrong values among 20, including prose, tables and a configuration block. Agents had to preserve an archived example. In two of the four original complex guides I inserted nine unrelated lines between review and editing to test shifted locations. The same insertion applied to every method, including the follow-up on Beacon.

## Original comparison

| Task | Method | Fixed | Exact guides | New errors | Seconds | Actions | Total tokens | Uncached input | Output |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original, simple | Plain Markdown | 2/4 | 2/4 | 0 | 17.7 | 3.5 | 110,344 | 24,182 | 430 |
| Original, simple | Inline HTML | 0/4 | 0/4 | 0 | 24.2 | 6 | 161,626 | 18,168 | 502 |
| Original, simple | mdpin | 3/4 | 3/4 | 0 | 34.2 | 8 | 205,472 | 20,276 | 896 |
| Original, complex | Plain Markdown | 35/48 | 2/4 | 0 | 41.1 | 6 | 169,779 | 21,986 | 978 |
| Original, complex | Inline HTML | 35/48 | 1/4 | 2 | 60.5 | 8 | 211,940 | 22,797 | 2,005 |
| Original, complex | mdpin | 33/48 | 1/4 | 2 | 90.3 | 12.5 | 298,764 | 25,846 | 2,309 |

**How to read the tables.** Fixed counts corrections in the right profile. Exact guides match the entire answer key, including whitespace and comment cleanup. New errors count previously correct settings made wrong. In this table and the follow-up checks, times, action counts and token columns are medians per handoff including the reviewer and editor. A single tool action can contain a batch of commands. The small sample makes individual cases important.

Total tokens include cached input, repeated context and output. Uncached input excludes cache hits. These are CLI usage counts and cannot be converted directly to cost. Some agents stopped early without completing a task, which can make a failed run look efficient. Some matched guides took unusually long across all three methods. The telemetry does not explain why. Read the matched times below alongside the medians.

## What explains the results

**The instructions confused two reviewers.** Two plain reviewers asked for a separate file when the opening referred to a “specified handoff.” Their own reply was supposed to be the handoff. Both of those guides came out right using mdpin. On another simple guide, the mdpin reviewer proposed changing 15 to 15 and missed the actual preflight deadline error. The editor closed that pin.

**The same correct result took longer with mdpin.** In complex Cedar all three methods produced the exact document. Plain Markdown took 37.3 seconds and six actions, inline HTML took 64.2 seconds and ten actions, and mdpin took 74.4 seconds and thirteen actions. The reviewer message contained 232 tokens, inline comments added 290 tokens to the guide, and a replay of the editor inbox returned 692 tokens. These secondary measurements use `o200k_base` on the handoff payload alone. The tool hint itself was 70 tokens with the local `./` prefix, or 64 without it.

**A closed inbox can hide mistakes.** In complex Beacon the editor closed all 15 pins. It missed a wire format change and changed two correct Global settings, parallel jobs and retry limit, from 3 to 6. Plain Markdown produced the exact document. In complex Arcade, inline editing also left five extra blank lines, including one in the configuration block.

**A single failed command can lose the whole handoff.** On complex Delta the mdpin reviewer chained 12 pin operations with `&&`. The first quote occurred twice. I reproduced the rejection on a copy. No pins reached the editor. The plain reviewer also produced no corrections after saying it lacked access to tools. Inline HTML corrected four values and introduced two errors. All three outcomes count. Across the other three complex guides, the fixed counts were 35/36 for plain, 31/36 for inline and 33/36 for mdpin.

## Follow-up checks

After observing the initial failures, I changed the common opening to “Read guide.md in this directory. All instructions are in this message.” The first check used the same repeated passages on two original simple guides. The next used unique incorrect passages in two simple and two complex guides. Every check used all three methods with fresh workers. These checks are separate from the original sample.

| Task | Method | Fixed | Exact guides | New errors | Seconds | Actions | Total tokens | Uncached input | Output |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Simple, repeated | Plain Markdown | 2/2 | 2/2 | 0 | 39.5 | 3.5 | 114,025 | 30,752 | 378 |
| Simple, repeated | Inline HTML | 1/2 | 1/2 | 0 | 38.1 | 4 | 120,688 | 29,052 | 370 |
| Simple, repeated | mdpin | 2/2 | 2/2 | 0 | 55.0 | 8.5 | 210,647 | 27,628 | 1,140 |
| Simple, unique | Plain Markdown | 2/2 | 2/2 | 0 | 31.5 | 3 | 100,432 | 17,616 | 316 |
| Simple, unique | Inline HTML | 2/2 | 2/2 | 0 | 34.6 | 5 | 142,100 | 18,753 | 491 |
| Simple, unique | mdpin | 2/2 | 2/2 | 0 | 37.7 | 5.5 | 160,014 | 25,218 | 636 |
| Complex, unique | Plain Markdown | 24/24 | 2/2 | 0 | 25.8 | 4.5 | 137,252 | 32,074 | 792 |
| Complex, unique | Inline HTML | 24/24 | 1/2 | 1 | 37.5 | 5 | 149,012 | 21,570 | 1,352 |
| Complex, unique | mdpin | 24/24 | 2/2 | 0 | 39.7 | 5 | 151,706 | 23,368 | 1,502 |

Plain Markdown and mdpin both produced the exact expected file in all six follow-up cases. In the two complex cases, both fixed 24/24, with median times of 25.8 seconds for plain and 39.7 for mdpin. Inline HTML fixed all 24 targets too, but its Beacon reviewer deleted a correct worker-timeout row while adding comments. The editor left the row missing. That is why the exact-document check matters.

Across all 14 comparisons, mdpin fixed more target values than plain twice, tied nine times, and fixed fewer three times. The two wins were the original simple cases where the plain reviewer asked for a missing file. The observed advantage disappeared in the follow-up sample. The samples are small and partly repeat the same documents, so this is descriptive evidence.

## Matched guides

Each entry shows correct fixes and combined elapsed time. Open pins and leftover comments are reported separately from correctness. The repeated and unique rows use the clarified prompt. The original simple Cedar and complex Delta cases had unusually long waits across methods. No runs were dropped.

| Task | Guide | Plain Markdown | Inline HTML | mdpin |
|---|---|---|---|---|
| Original, simple | Arcade | 0/1 · 14.4s | 0/1 · 25.1s, 2 comments left | 1/1 · 35.2s |
| Original, simple | Beacon | 1/1 · 21.0s | 0/1 · 18.6s, 1 comment left | 1/1 · 30.3s, 1 open pin |
| Original, simple | Cedar | 1/1 · 92.1s | 0/1 · 86.0s | 0/1 · 95.3s |
| Original, simple | Delta | 0/1 · 11.9s | 0/1 · 23.4s, 1 comment left | 1/1 · 33.3s |
| Original, complex | Arcade | 11/12 · 44.9s | 9/12 · 56.7s, 5 other lines | 10/12 · 108.7s, 2 open pins |
| Original, complex | Beacon | 12/12 · 30.2s | 10/12 · 49.8s | 11/12 · 62.4s, 2 new errors |
| Original, complex | Cedar | 12/12 · 37.3s | 12/12 · 64.2s | 12/12 · 74.4s |
| Original, complex | Delta | 0/12 · 84.1s | 4/12 · 122.7s, 2 new errors | 0/12 · 106.1s |
| Simple, repeated | Arcade | 1/1 · 25.5s | 0/1 · 16.6s, 1 comment left | 1/1 · 32.6s, 1 open pin |
| Simple, repeated | Cedar | 1/1 · 53.4s | 1/1 · 59.7s | 1/1 · 77.5s |
| Simple, unique | Arcade | 1/1 · 44.8s | 1/1 · 48.5s | 1/1 · 53.5s, 2 open pins |
| Simple, unique | Cedar | 1/1 · 18.1s | 1/1 · 20.7s | 1/1 · 21.9s |
| Complex, unique | Arcade | 12/12 · 24.2s | 12/12 · 36.1s | 12/12 · 44.0s |
| Complex, unique | Beacon | 12/12 · 27.4s | 12/12 · 38.8s, 1 new error | 12/12 · 35.5s |

## Recommendation

For work like this, make the reviewer's response the handoff. Name the file, section, current literal and replacement. Tell the editor where the list is and ask it to verify a saved diff. A lightweight instruction is enough.

> Review guide.md against the reference below. Return the corrections directly in your answer, one Markdown bullet per change. Include the section, exact current text and replacement. Leave the file untouched.

Keep mdpin optional for work that needs persistent ownership or an audit trail across interrupted sessions. A follow-up test for that decision would resume unfinished reviews with a new agent and measure whether issues get dropped or repeated. The current study covered one handoff per review, one model and four variants of the same guide structure. It provides no evidence of a crossover point at larger document sizes.

[Protocol and reproduction](protocol.md) · [Per-handoff measurements](results.csv) · [Scoring evidence](evidence.json)
