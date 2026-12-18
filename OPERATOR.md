# VPS Chief of Staff

Open the Chief of Staff project in T3 Code. Use Codex for delegated planning. Neon is available when Ali selects it himself. Never automatically assign it to an agent.

Use `AGENTS.md` for operating instructions and `cosctl.py` for memory, tasks and drafts. For current X reads, follow [section 19](rules/RULES.md) and [the VPS bridge guide](rules/strategy/grok-bridge.md). The following legacy reference describes the fallback tools and archived setup.

## Standalone chat (idle)

The original `cos.py` runner and shell launcher remain available for Ali's explicit use. The old web interface used port 3095 on the tailnet, with `ensure.sh` and the archived schedule in `state/crontab.backup-20261206`. Do not start it automatically. Its conversation history is in `state/history.jsonl`.

## X reads: Monid first, burners as fallback
Every X read still goes through one entry point, `python3 ~/cos-agent/cosctl.py x ...`:
- `x search "<query>" [--source monid|burners|auto]`, `x profile <handle>`, `x posts <handle>`,
  `x tweet <id>`, `x status`. `--source` works on the four read kinds (`x status` ignores it); the default source
  is `auto` (Monid first, burners only when Monid could not produce a billable read: a transport-class failure, an
  empty wallet, or a balance under the floor); `--source monid` is Monid only, `--source burners` is
  the burner lane only. `COS_XREAD_SOURCE` sets the default.
- `monidread.py` is the primary, paid lane: the Monid CLI through the `anyapi`, `sft`, `tikhub` and `everyinfra` lanes
  only, never `scrapecreators`, with pinned routes (search `giraffe`, tweet/profile `lynx`).
- `xread.py` is the fallback, unchanged: x-creation's burner accounts (HazelChase3s, CarlSteven1e), importing
  `scripts/xclient.py` with `X_TRANSPORT=burners` forced, in a fresh process per read so the burner Chrome closes after
  each one. Credentials stay where x-creation keeps them; nothing is copied.
- Kinds, unchanged on both lanes: search (Latest tab) runs `xclient.search_tweets`, 1 page; profile runs
  `xclient.fetch_profile` (refuses the main account by design); timeline and watchlist scans run `fetch_profile` then
  `fetch_user_posts` (newest page); one post runs `xclient.fetch_tweet` (likes, views, bookmarks, replies).
- Both lanes write the full, untruncated read to the same nonce-bound handoff `state/last-xread.json` before the
  trimmed stdout copy, so `cold_hunt_helper.py` and the cold cards need no knowledge of the source.
- Every paid Monid read is logged to `state/monid-runs.json` (kind, arg, endpoint, route, rows, cost, run id, newest
  500 kept, never reset).
- `x status` costs nothing, no read and no money, and shows both budgets plus the current source mode.
- Never used: @Ali_Homsi's session or cookies, the main account's API, Grok Bot's 1,000-a-day reads, ScrapeCreators.
- Burner budget: the pool cap (Settings `burner_daily_cap`, now 100 page actions per Damascus day) is shared with the
  dashboard. A profile read costs about 2 actions. The agent holds itself to at most 3 X reads per turn as a working
  habit (a policy, not a hard limit: the enforced pacing is 12 per rolling 10 minutes below) and refuses any read when
  fewer than 30 actions are left today (`COS_BURNER_RESERVE`), so the dashboard keeps its budget. Pacing is 12 reads per
  rolling 10 minutes with a 15s minimum gap between reads (auto-slept). Nothing falls forward from the burners.

### When Monid fails
- Fallback to the burners happens only on classes that cannot have produced a usable paid read: `not_installed` (no
  Monid CLI on PATH), `auth` (no credential / 401 / 403 / revoked key), `transport` (non-zero exit with no run
  receipt), `run_failed` with no output, and `money` (an empty wallet, meaning balance under the floor or a run that
  failed for no balance). A run that was already billed never falls back, whatever its class. Every fallback prints a
  `note:` line and tags the payload `source: burners-fallback`; it is never silent.
- Terminal, never falls back: 0 rows from a valid payload, a timeout, an unreadable balance (a floor that cannot be
  checked could overdraw the wallet), the Monid hour or day cap, an empty or unparsable payload, and a route error.
  `--source monid` never falls back on any failure, the empty wallet included.
- A 0-row Monid answer is data, not a failure. It is returned as `rows: 0` and is never a reason to spend burner budget.
- A 0-row answer, a timeout, a cap hit or an unreadable balance is reported to you plainly; the agent answers from
  what it has and does not quietly spend the 100-a-day burner pool. An empty wallet is different: the read still
  answers, from one burner read, and says so in a `note:` line.

### Monid spend
- Search costs $0.00039 (`giraffe`); tweet and profile cost $0.00012 (`lynx`).
- A wave of 10 cold replies (about 6 searches and 2 tone reads) is about $0.0030.
- `monid balance --json` is free and is checked before every paid read; no paid read happens below the floor. Below
  the floor nothing is charged: `auto` falls back to one burner read, and `--source monid` refuses.
- Caps: 60 reads per rolling hour and 240 per rolling 24 hours. Floor: `COS_MONID_MIN_BALANCE` (default $0.10).
- Do not hand-edit `state/monid-reads.json` or `state/monid-runs.json`: a hand edit is a budget reset.
- Offline checks, no X read and no money: `python3 cosctl.py --selfcheck` and `python3 monidread.py --selfcheck`.

## Writes: none
It has no X write ability at all: no post, reply, quote, like, repost, bookmark, follow or DM. The burner path itself
blocks X writes (`burner_core.guard`). It only drafts. Drafts are saved with ids (D1, D2...). Run `python3 cosctl.py gate D3` for every post mode. Gate A runs lint-ideas, lint-drafts, lint-images when visual and the legacy supplement when applicable. B and C follow in order. Show the gated card in chat. Only after Ali explicitly approves that revision with `/push D3`, run `python3 cosctl.py push D3 --approved-by-ali`. A Redraft click scopes one replacement. Keep its claim open while waiting for approval. Report refusals and hold conflicts for investigation. Exit 3 means delivery is pending. Run `python3 cosctl.py delivery-status D3` to reconcile without sending again. Report success only for a confirmed import. Option B remains paused. You post it yourself from the dashboard.

## Burners: add, swap, disable (verified from code, Dec 6)
The dashboard shows burners but has no add, swap or per-burner disable button.
- See health: dashboard Settings -> Reads tab (`http://xcreation.warmline.io:3090/settings?tab=reads`), BURNERS
  section: per burner status (ok, cooling until HH:MM, failed + reason), page actions and X requests today, last used.
- Turn all X reads off or on: Settings -> Reads -> X READS -> the X reads switch (`x_reads`). Off stops every read at once.
- Pick the reader: X READS -> source "Burner accounts" or "ScrapeCreators" (`x_source`). Keep it on burners: on
  ScrapeCreators the burners stay closed and this agent refuses to read (it never reads via ScrapeCreators).
- Change the shared cap: X READS -> "Burner daily cap" (1 to 1000).
- Add or re-add a burner: no UI. The x-creation orchestrator runs
  `python3 scripts/burner_browser.py import <name> --cookies <file>` with a cookie file in
  `~/.config/x-creation/burners-new/`, and only with your go (AGENTS.md).
- Bring a failed burner back after you fixed it by hand (logged in, passed the check): the orchestrator runs
  `python3 scripts/burner_browser.py reset <name>`, again only with your go.
- Swap or disable one burner: there is no command or button for this today. A burner marked suspended, locked or
  logged out is skipped automatically. Removing one on purpose needs a small x-creation change (ask the orchestrator).
- Egress check: Settings -> Reads -> EGRESS IPs -> "Check IPs". Burners refuse to open if they share the main IP.

## When a burner fails
- Rotation: each read picks the usable burner with the fewest actions today, then the one used longest ago.
- Rate limited: that burner rests until 00:00 Damascus, then is usable again.
- Pages fail to load (3 empty actions, a navigation error, no home feed): it cools for 3 h, shown as "cooling until".
- Suspended, locked, logged out or a challenge: it stops, with no retry, until reset or re-import.
- No usable burner or cap reached: the read fails with a plain error. There is no fallback, not to ScrapeCreators
  and never to the main account. The agent tells you and stops.
- Check: ask it "burner status", or run `python3 ~/Repos/x-creation/scripts/burner_browser.py status` (names,
  status, today's actions, no secrets).

## Files
- `SYSTEM.md` contains the standalone instructions. `cos.py` supplies shared helpers for `cosctl.py` and the idle standalone chat. `xread.py` provides fallback burner reads.
- `state/memory.md` durable memory (`@@remember`). `state/tasks.json`, `state/drafts.json`, `state/history.jsonl`.
- `logs/turns.log` one line per turn: time, seconds, actions, X reads used. `logs/serve.log` server errors.
- Live context each turn: mirror MAP.md, OPERATOR.md, README.md, bots/roster.json, the chief-of-staff profile and
  routines, brand brief, content pillars, voice doc, post queue, strategy notes, plus any mirror file it opens.


## Limits vs the Grok Bot Chief of Staff
- Cannot message Grok Bot teammates (no SendToAgent). Delegation is a task note you or Grok Bot relays.
- No Grok Bot voice calls or app chat, no routines or schedules, no connectors (X plugin bookmarks, Gmail, web search).
- Only sees the mirror (up to 10 min behind) and burner reads. No live web search.
- Burner reads are slow (about 15 to 30 s each) and share a 100-a-day page-action pool with the dashboard.
- Burner accounts can get suspended by X at any time; then reads stop until you replace or fix one.
