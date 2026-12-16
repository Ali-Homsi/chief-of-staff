# T5 pi report: OPERATOR.md (Monid primary X read)

Task: brief `docs/briefs/2026-12-08-monid-primary-x-read.md` section 10 "T5". Docs edit only.
File touched: `/home/xcreation/cos-agent/OPERATOR.md` (no other file, no git, nothing run).

## What changed

**Heading.** `## X reads: burners only` renamed to `## X reads: Monid first, burners as fallback`.

**Section body (same section).**
- Command list through the single entry point `python3 ~/cos-agent/cosctl.py x ...` with
  `x search "<query>" [--source monid|burners|auto]`, `x profile`, `x posts`, `x tweet`, `x status`; default `auto`,
  `--source monid` strict, `COS_XREAD_SOURCE` sets the default.
- One line on `monidread.py` (primary, paid, `anyapi`/`sft` only, never `scrapecreators`, pinned routes search
  `giraffe`, tweet/profile `lynx`).
- One line on `xread.py` (fallback, unchanged, HazelChase3s/CarlSteven1e, `X_TRANSPORT=burners` forced, fresh process).
- Kinds mapped to the unchanged `xclient` functions.
- Shared nonce-bound handoff `state/last-xread.json` written by both lanes, so the helper and cold cards need no
  knowledge of the source.
- Usage log `state/monid-runs.json` (kind, arg, endpoint, route, rows, cost, run id, newest 500, never reset).
- `x status` free, shows both budgets and the current source mode.
- Burner sentences kept true: pool cap 100 page actions per Damascus day shared with the dashboard, profile about 2
  actions, at most 3 reads per turn, reserve 30 (`COS_BURNER_RESERVE`), no ScrapeCreators, no main account or Ali
  session, no Grok Bot reads, nothing falls forward from the burners, plus 12 reads per rolling 10 minutes and the
  15s minimum gap.

**New `### When Monid fails`.** Four fallback classes (`not_installed`, `auth`, `transport`, `run_failed`) with what
each means and the rule that every fallback prints a `note:` line and tags `source: burners-fallback`; terminal cases
(0 rows, timeout, balance floor, hour/day cap, empty or unparsable payload, route error) that never spend burner
budget; `--source monid` never falls back; explicit sentence that a 0-row answer is data, never a reason to spend burner
budget.

**New `### Monid spend`.** Search $0.00039 (`giraffe`), tweet/profile $0.00012 (`lynx`), a wave of 10 cold replies
(about 6 searches and 2 tone reads) about $0.0030, `monid balance --json` free and checked before each paid read, caps
60/rolling hour and 240/rolling 24h, floor `COS_MONID_MIN_BALANCE` ($0.10), the no-hand-edit sentence ("a hand edit is
a budget reset" for `state/monid-reads.json` and `state/monid-runs.json`), and the two offline checks
`python3 cosctl.py --selfcheck` and `python3 monidread.py --selfcheck`.

## Not touched

Every other section is byte-identical: header note, intro, `## Talk to it`, `## Writes: none`, `## Burners: add, swap,
disable`, `## When a burner fails` (kept as the burner-side counterpart to the new Monid subsection), `## Files`,
`## Stop, start, remove`, `## Limits vs the Grok Bot Chief of Staff`.

## Notes for review

- The old `@@x_search` / `@@x_profile` / `@@x_posts` / `@@x_tweet` / `@@burner_status` action names were replaced by the
  `cosctl.py x` command forms, because the brief specifies that command list. Burner health is still reachable via
  `x status` and the existing "burner status" line in `## When a burner fails`.
- No tests run, per §18 and the task rules.
