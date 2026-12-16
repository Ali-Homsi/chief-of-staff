# Brief: Monid as the primary X read path, burners as fallback

Date: 2026-12-08. Repo: `~/cos-agent` (plain files, no git, no branches, no worktrees).
Request: `docs/briefs/2026-12-08-monid-request.md` (endpoint facts in it are verified and true; do not re-verify).
Planner: DeepSeek (Ali's choice today, Neon out of quota). Orchestrator writes docs and rules; implementers write code.

Read this whole brief before a single edit. Every string in section 6 is final: copy it, do not improve it.

---

## 0. What changes, in one paragraph

`cosctl.py x ...` keeps its exact CLI, its exit codes and its burner limiter, and gains a source layer:
`monid` (primary, paid, `monidread.py`), `burners` (fallback, `xread.py`, unchanged), `auto` (monid first, burners only
on the transport failures in section 4). Both sources write the full untruncated read to the SAME nonce-bound file
`state/last-xread.json`, so `cold_hunt_helper.py` gains no knowledge of the source. Monid gets its own budget in
`state/monid-reads.json` (60 reads/rolling hour, 240/rolling 24h) plus a balance floor (`COS_MONID_MIN_BALANCE`,
default 0.10 USD). Every Monid read appends to `state/monid-runs.json` (cap 500). `x status` reports both budgets and
costs nothing. No X write path exists anywhere in this design.

---

## 1. Files, one-file tasks, dependency waves

One implementer per task. Never two agents on one file. Models per `rules/RULES.md` §18.

### Wave 1

**T1 `monidread.py`** (single file, full rewrite of the prototype in place; no new module name)
- Freeze: sections 2, 3, 5, 6 and the `monidread.py` signatures in section 7 below.
- First action, read-only, before writing: `~/Repos/x-creation/scripts/xclient.py`, the `candidate_row`,
  `avatar_url` and `fetch_profile` functions only, to confirm the burner row keys in the section 3 table are exact.
  If a key differs, follow `xclient.py` and report the deviation in the pi report. Do not edit x-creation.
- Also read `~/.pi/agent/skills/monid/SKILL.md` for the exact `monid run` flag names. Do not run the monid CLI.

### Wave 2: start as soon as T1 lands; T2 and T3 run in parallel)

**T2 `cosctl.py`**: source resolution, Monid budget, routing inside `run_x`, `x status` merge, selfcheck cases
(o) to (u) (section 8). Depends on T1 because case (u) imports `monidread.selfcheck()`.
**T3 `state/cold_hunt_helper.py`**: wording only plus one selfcheck assert (section 9). Depends on T1 for the payload
shape it asserts.

### Wave 3 (after T2 and T3 pass review; five doc/rule tasks in parallel, one file each)

**T4 `AGENTS.md`**, **T5 `OPERATOR.md`**, **T6 `rules/RULES.md`**, **T7 `rules/INDEX.md`**,
**T8 `rules/cold-reply-search.md`**: exact text in section 10.

### Wave 4

Read-only reviewer plus an independent adversarial reviewer on the whole diff, both
`commandcode/deepseek/deepseek-v4.1-flash`, split into (i) Python backend `monidread.py` + `cosctl.py`,
(ii) `state/cold_hunt_helper.py`, (iii) the five docs. Fix rounds until PASS. The orchestrator then appends the
`state/memory.md` entry in section 11. No test runs by anyone; Ali tests.

---

## 2. Routing model

### 2.1 The switch

- Env `COS_XREAD_SOURCE` = `monid` | `burners` | `auto`. Case-insensitive, surrounding blanks stripped.
- Per-call override: `--source monid|burners|auto` anywhere after the kind, e.g.
  `cosctl.py x search "coding agent" --source burners`. It is stripped out of `rest` before the argument is joined.
- Precedence: `--source` flag > `COS_XREAD_SOURCE` > default.
- **Default: `auto`** (decision D1). `auto` is the only value that delivers both halves of Ali's decision (Monid primary,
  burners fallback). `monid` is strict Monid: it never touches a burner, and it refuses on any Monid failure.
- Unknown value (flag or env): refusal M1, exit 2, nothing spent.

### 2.2 What each value means

| value | reads with | falls back to burners? |
|---|---|---|
| `monid` | `monidread.py` only | never. Any Monid failure is refusal M4. |
| `burners` | `xread.py` only (today's behaviour, byte for byte) | n/a |
| `auto` (default) | `monidread.py` first | only on the four transport classes in section 4. Every fallback prints the stderr note M2 and tags the payload `"source": "burners-fallback"`. |

### 2.3 How a caller or a human sees which source answered

Three places, all mandatory:
1. **stdout JSON** of every read carries `"source": "monid" | "burners" | "burners-fallback"`.
2. **stderr**, one line per read, never stdout (stdout stays pure JSON for `parse_xsearch_output`).
   Success: `x read: kind=search source=monid rows=18 cost=$0.00039 run=<runId>`
   Fallback: string M2. Refusal: the refusal text goes to stdout as today, `cosctl.py x` exits 2.
3. **`x status`** shows `source_mode` and both budgets (section 5.4).

`state/last-xread.json` also carries `"source"`, so the helper can print it (T3).

---

## 3. Row mapping: Monid → the burner row contract

The contract is `xclient.candidate_row` as consumed by `state/cold_hunt_helper.py` (`id`/`tweet_id`, `author`,
`created_at`, `likes`, `replies`, `reposts`, `views`, `author_followers`, `author_avatar`, `author_bio`, `media`,
`quoted`, `card`, `conversation_id`, `in_reply_to_tweet_id`) and by the cold cards. Nothing downstream learns the word
"Monid". T1 confirms the exact key list against `xclient.py` first.

### 3.1 Field table

| burner row key | `/twitter.search` item | `/twitter.tweet` | `/twitter.user_posts` | transform |
|---|---|---|---|---|
| `tweet_id` | `id` | `id` | `id` | `str()`; row dropped if empty |
| `author` | `authorUsername` | `authorHandle` or `authorUsername` | `authorHandle` or `authorUsername` | strip a leading `@`; search row dropped if empty |
| `author_id` | `authorId` | `authorId` | `authorId` | `str()` |
| `author_name` | `authorName` | `authorName` | `authorName` | passthrough |
| `author_followers` | `authorFollowers` | `authorFollowers` | **absent** → `None` | int or None |
| `author_avatar` | `authorImage` | `authorImage` | `authorImage` | `avatar_bigger()`: `_normal.`→`_bigger.` once, https only, else None |
| `author_bio` | **absent** → `None` | `None` | `None` | cold card omits the bio |
| `text` | `text` | `text` | `text` | `or ""` |
| `url` | `url` | `url` | `url` | fallback `https://x.com/<author>/status/<tweet_id>` |
| `lang` | `lang` | `lang` | `lang` | passthrough |
| `created_at` | `createdUtc` | `createdUtc` | `createdUtc` | `iso_utc()`: unix s → `%Y-%m-%dT%H:%M:%SZ`, unparseable → `""` |
| `views` | `viewCount` | `views` or `viewCount` | `views` | int or None, never 0 for missing |
| `likes` | `likeCount` | `likes` or `likeCount` | `likes` | same |
| `replies` | `replyCount` | `replies` or `replyCount` | `replies` | same |
| `reposts` | `retweetCount` | `retweets` or `retweetCount` | `retweets` | same |
| `quotes` | `quoteCount` | `quotes` or `quoteCount` | `quotes` | same |
| `bookmarks` | `bookmarkCount` | `bookmarks` or `bookmarkCount` | `bookmarks` | same |
| `is_reply` | `1 if inReplyToId else 0` | same | `1 if isReply else 0` | int |
| `in_reply_to_tweet_id` | `inReplyToId` | `inReplyToId` | `inReplyToId` | `str()` or None |
| `conversation_id` | `conversationId` | `conversationId` | `conversationId` | `str()` or None |
| `media` | `media[]` | `media[]` | `media[]` | `media_rows()`: `[{"kind","src","poster"}]` |
| `quoted` | **absent** → `None` | `None` | `None` | see 3.3 |
| `card` | **absent** → `None` | `None` | `None` | see 3.3 |
| `links` | `0` | `0` | `0` | int |

`media_rows(items)`: `photo` → `{"kind":"photo","src":url}`; `gif` → `{"kind":"gif","src":videoUrl,"poster":url}`;
`video` → `{"kind":"video","src":None,"poster":url}`; unknown type with a url → `{"kind":"photo","src":url}`;
anything without a url and without a videoUrl is dropped.

`/twitter.profile` maps to the shape `xclient.fetch_profile` returns, not to a row:
`{id, username(=handle), display_name(=displayName), bio, followers, following, protected(=bool(private)),
avatar(=avatar_bigger(avatarUrl)), location, tweets, verified}`.

### 3.2 stdout shapes (identical to `xread.py`, so `slim()` and the 12k cap behave the same)

| kind | stdout | `state/last-xread.json` `result` |
|---|---|---|
| `search` | `{"left_before": null, "source": "...", "rows": N, "result": [<≤20 rows>]}` | the FULL row list, never slimmed |
| `posts` | same wrapper, `result` = ≤20 rows | full row list |
| `tweet` | `{"left_before": null, "source": "...", "result": {<one row>}}` | the one row dict |
| `profile` | `{"left_before": null, "source": "...", "result": {<profile>}}` | the profile dict |
| `status` | the status object of 5.4 (bare, not wrapped) | not written |

`load_last_xread` only accepts a `result` that is a non-empty list, so only `search` and `posts` populate the full-file
handoff. `tweet` and `profile` keep the burner shape but are not read through the full file by anyone today. That is
the accepted contract.

### 3.3 Absent fields and what downstream must do

- `author_bio` `None`: the cold card omits the bio. No code change; `_rich()` already passes `None` through.
- `quoted` `None`: a cold card that needs the quoted post (quote-post reply targets, QT ideas, `rules/cold-reply-search.md`
  §5 "include the quoted object") cannot be built from a Monid search row. Read that post once with
  `cosctl.py x tweet <id> --source burners` and use the burner row, which does carry `quoted`. Say so in the card note.
- `card` `None`: link-preview teasers are not available on Monid. Same treatment.
- `author_followers` `None` on `posts`: `cold_hunt_helper.load_follower_map()` already supplies mirror follower counts, so
  Gate 1 keeps working; a row that stays `None` is "followers unverified" exactly as §11.4 of `cold-reply-search.md`
  already says. T1 must not add a second paid profile read to fill it (decision D6).

---

## 4. Fallback semantics

Classified by the `error_class` monidread prints (section 7.2). `auto` falls back only on the first group.

**Fallback eligible (nothing was charged, worth one burner read):**
| class | when |
|---|---|
| `not_installed` | `monid` not on PATH (FileNotFoundError, rc 127) |
| `auth` | the CLI reports no credential / 401 / 403 / revoked key, before a run |
| `transport` | non-zero rc with no run receipt and no output (CLI or network died before a run existed) |
| `run_failed` | a receipt with `status` in `FAILED|ERROR|CANCELLED` and no `output` |

**Terminal, never falls back (refusal, exit 2, no burner slot spent):**
| condition | why |
|---|---|
| 0 rows from a valid payload | an empty result is data, not a failure. Returning it with `source: monid` and `rows: 0`. It must NEVER quietly spend the 100/day burner cap |
| `timeout` (rc 124 / outer timeout) | the run may still complete server-side and be billed; retrying on burners would double-spend money AND burner actions. Message M5 |
| balance under the floor, or balance unreadable | money, not transport. M7 and M8 |
| Monid hour/day cap full | M3 and M3b |
| `empty_payload` (`COMPLETED`, no `output`/no `data`) | provider bug; a fallback would hide it. M6 |
| `bad_output` (payload not JSON / not the documented shape) | our bug. M6 |
| `bad_rows` (non-empty payload, 0 mappable rows) | our bug. M6 |
| `route_error` (4xx naming the endpoint, route or input) | our bug. M6 |
| `COS_XREAD_SOURCE=monid` and any Monid failure | strict mode by definition. M4 |

Two-lane handling rules:
- A fallback spends one burner slot through the existing `burner_precheck()` then `acquire_xread_slot()`. If the burner
  lane then refuses, the reply is M9 (both reasons named).
- A Monid success never touches `state/xreads.json`. A Monid failure never touches it either.
- The order is Monid first, always. There is no "burners first" mode except `--source burners`.
- `x status` is exempt from all of this and costs no read and no money.

---

## 5. Budget and limiter

### 5.1 Monid limiter (`state/monid-reads.json`, owned by `cosctl.py`)

- A JSON list of unix float timestamps, pruned to the last 86400s on every write, written atomically with the existing
  `_save_hist` idiom under `cos.flock(path.with_name(f".{path.name}.lock"))`, exactly like `acquire_xread_slot`.
- Hour cap: count of stamps with `now - t < 3600`. Day cap: count of all kept stamps.
- Defaults `COS_MONID_MAX_HOUR=60` (clamp 1..600), `COS_MONID_MAX_DAY=240` (clamp 1..5000).
- No minimum gap. Monid has no browser to serialise; the 15s gap is a burner-only rule and must not leak here.
- The slot is recorded BEFORE the monid subprocess runs, so a crash still costs the slot (same trade as burners,
  because a killed run may still be billed). A refused call records nothing and never sleeps.

### 5.2 Balance floor

`monid balance --json` (free), parsed by `monidread.balance_usd()`. Floor `COS_MONID_MIN_BALANCE`, float, clamp 0..100,
default 0.10. Below the floor → M7. Balance unreadable → M8 (fail closed: a paid read with an unchecked floor can
overdraw). The check runs once per paid read, before the slot is taken.

### 5.3 Usage log (`state/monid-runs.json`, owned by `monidread.py`)

One dict per read: `{at (ISO Z), kind, arg (≤200 chars), source ("monid" | "sft/free"), endpoint, route, rows,
cost_usd, run_id}`. Appended under the same atomic part-file + fsync + replace idiom, pruned to the newest 500,
never reset. `/free/x/profile` entries carry `cost_usd: null`. The existing file already holds one row in this shape;
keep the key names, add `route`.

### 5.4 `x status`

Free, no X read, no spend, never fails. Merge the burner status (`xread.py status`, unchanged, all its fields kept at
the top level) with:

```json
"source_mode": "auto",
"monid": {"state": "ok|unknown", "balance_usd": 0.93, "min_balance_usd": 0.10,
          "reads_hour": 3, "max_hour": 60, "reads_day": 12, "max_day": 240,
          "reads_today": 12, "spend_today_usd": 0.0047, "free_tier": false,
          "default_routes": {"search": "giraffe", "tweet": "lynx", "profile": "lynx", "posts": "giraffe"},
          "error": null}
```

`reads_hour`/`reads_day` come from the cosctl limiter file (rolling). `reads_today`/`spend_today_usd` come from the
usage log on the **Damascus calendar day** (`datetime.timezone(timedelta(hours=3))`), matching the burner
`spent_today` so the two numbers are comparable. If Monid status cannot be read, `"monid": {"state": "unknown",
"error": "<one line>"}` and the burner half still prints. When `runner` is passed (the selfcheck stub), `x status`
returns the stub output unchanged so case (c) still holds.

### 5.5 Cost reality to state in the docs

Search `giraffe` $0.00039, tweet/profile `lynx` $0.00012. A wave of 10 cold replies (about 6 searches + 2 tone reads)
is about $0.0030. $1.00 covers roughly 300 waves of that size.

---

## 6. Exact refusal and note strings (final, copy verbatim)

Every refusal is a single line starting `refused:` on stdout, so `cosctl.py main()` exits 2 and
`cold_hunt_helper.read_error()` catches it. Notes go to stderr and never change the exit code.

| id | when | exact text |
|---|---|---|
| M1 | unknown `--source` or `COS_XREAD_SOURCE` | `refused: unknown X read source "{v}" (use monid, burners or auto). No read was spent.` |
| M2 | `auto` fell back (stderr note) | `note: monid {kind} failed ({reason}); answered by burners (source=burners-fallback). Burner budget: {n}/{max} in 10 min, {spent}/{cap} today.` |
| M3 | Monid hour cap | `refused: {max_hour} Monid reads already used in the last 60 minutes (next slot in {retry}s). No burner read was spent; answer from what you have.` |
| M3b | Monid day cap | `refused: {max_day} Monid reads already used in the last 24 hours. No burner read was spent; answer from what you have.` |
| M4 | strict `monid` mode, any failure | `refused: Monid {kind} failed ({reason}). Source is monid, so the burner fallback was not tried; pass --source burners to spend burner budget instead.` |
| M5 | timeout | `refused: monidread.py timed out after {n}s (the run may still be billed; check \`monid balance\` before retrying). No burner read was spent.` |
| M6 | terminal Monid failure in `auto` | `refused: Monid {kind} failed ({reason}). A burner read would not fix this, so none was spent.` |
| M7 | balance under floor | `refused: Monid balance is ${bal:.2f}, below the ${floor:.2f} spend floor (COS_MONID_MIN_BALANCE). No read was charged. Top up Monid, or set COS_XREAD_SOURCE=burners on purpose.` |
| M8 | balance unreadable | `refused: Monid balance could not be read (monid balance --json failed), so the ${floor:.2f} floor cannot be checked. Nothing was charged; retry, or set COS_XREAD_SOURCE=burners.` |
| M9 | monid failed and burners refused too | `refused: Monid {kind} failed ({reason}) and burners then refused ({burner}). Nothing further was spent.` |
| M10 | 0 rows from a valid Monid payload (stderr note, success) | `note: monid returned 0 rows for {kind}; this is an empty result, not a failure, and no burner read was spent.` |
| M11 | monid not on PATH, source `monid` | `refused: the monid CLI is not on PATH. Install it, or set COS_XREAD_SOURCE=burners.` |

`{reason}` is always the monidread `error` string with its class already stripped (`"monid run exited 3"`, never a
traceback). Monidread's own failure payload is `{"error": "<message>", "error_class": "<class>"}` printed with exit 0,
the way `xread.py` reports, so the payload is the only signal.

---

## 7. Signatures

### 7.1 `monidread.py` (full rewrite; stdlib only, importable with no side effects)

Module level, read once at import only for path constants:
```python
DIR = Path(__file__).resolve().parent
STATE_DIR = DIR / "state"
LAST_PATH = STATE_DIR / "last-xread.json"        # SHARED with xread.py (decision D5)
RUNS_LOG = STATE_DIR / "monid-runs.json"
ROUTES = {"search": "giraffe", "tweet": "lynx", "profile": "lynx", "posts": "giraffe"}
ALLOWED_PROVIDERS = ("anyapi", "sft", "tikhub", "everyinfra")     # never "scrapecreators"
ALLOWED_ENDPOINTS = ("/twitter.search", "/twitter.tweet", "/twitter.profile", "/twitter.user_posts",
                     "/free/x/profile")                            # never a write endpoint
ALLOWED_SUBCOMMANDS = ("run", "balance")
SCHEMA_VERSION = 1
```

Every function reads env per call (never froze at import), and takes `env: dict | None = None`:
```python
def monid_wait_s(env: dict | None = None) -> int          # COS_MONID_TIMEOUT, default 120, clamp 10..600
def monid_run_timeout_s(env: dict | None = None) -> int  # monid_wait_s() + 60
def min_balance(env: dict | None = None) -> float        # COS_MONID_MIN_BALANCE, default 0.10, clamp 0..100
def route_for(kind: str, env: dict | None = None) -> str # COS_MONID_ROUTE override, default ROUTES[kind]
def free_allowed(kind: str, env: dict | None = None) -> bool  # COS_MONID_FREE, default off, profile only
def provider_endpoint_allowed(provider: str, endpoint: str) -> bool   # the allowlist above
def iso_utc(ts) -> str
def avatar_bigger(url) -> str | None
def media_rows(items) -> list
def row_search(item) -> dict | None
def row_tweet(d) -> dict | None
def row_user_post(t) -> dict | None
def profile_row(d) -> dict | None
def slim(payload, cap: int = 20)
def save_full(payload: dict) -> bool                     # atomic part+fsync+replace to LAST_PATH
def log_run(kind: str, arg: str, source: str, *, endpoint: str | None = None, route: str | None = None,
            rows: int = 0, cost_usd: float | None = None, run_id: str | None = None,
            now_fn=time.time) -> None                    # cap 500
def balance_usd(env: dict | None = None) -> float | None
def call_monid(provider: str, endpoint: str, body: dict, *, wait_s: int,
               env: dict | None = None, runner=None) -> tuple[dict | None, dict | None, str | None]
def do_search(query: str, *, env=None, runner=None) -> tuple[list | None, dict, str | None]
def do_profile(handle: str, *, env=None, runner=None) -> tuple[dict | None, dict, str | None]
def do_posts(handle: str, *, env=None, runner=None) -> tuple[list | None, dict, str | None]
def do_tweet(arg: str, *, env=None, runner=None) -> tuple[dict | None, dict, str | None]
def status_payload(*, env=None, balance_fn=None, now_fn=time.time, log_path: Path = RUNS_LOG) -> dict
def selfcheck() -> int
def main(a: list[str]) -> int
if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```
- `runner` is the seam for the offline selfcheck: called as `runner(argv)` and returning an object with
  `.returncode`, `.stdout`, `.stderr`, exactly like `subprocess.CompletedProcess`. Default `None` → real subprocess.
- Each `do_*` returns `(payload, meta, error)` where `meta` is `{"cost_usd": float|None, "run_id": str|None,
  "endpoint": str, "route": str, "source": "monid"|"sft/free"}`.
- `main` ok path: `save_full({"left_before": None, "source": "monid", "kind": kind, "nonce":
  os.environ.get("COS_XREAD_NONCE"), "cost_usd": meta["cost_usd"], "run_id": meta["run_id"], "result": <full>})`
  first, then print the slimmed wrapper of section 3.2 cut to 12000 chars.
- `main` failure path: print `{"error": msg, "error_class": cls}` and return 0. An unexpected exception is caught and
  printed as `{"error": "TypeError: ...", "error_class": "bad_output"}` with no traceback and no locals.
- `--selfcheck` runs `selfcheck()` and exits 0/1.

### 7.2 `error_class` values (one word, exactly these)

`not_installed | auth | transport | run_failed | timeout | empty_payload | bad_output | bad_rows | route_error`

### 7.3 `cosctl.py` additions (existing functions keep their names, defaults and behaviour)

```python
MONID_RL = DIR / "state/monid-reads.json"
MONID_READ_TIMEOUT_S = 240          # > monid_wait_s max path; must stay < cold_hunt_helper.HELPER_READ_TIMEOUT_S (600)

def parse_env_float(name: str, default: float, lo: float, hi: float, env: dict | None = None) -> float
def monid_limits(env: dict | None = None) -> tuple[int, int]      # (max_hour, max_day)
def acquire_monid_slot(rl_path: Path = MONID_RL, *, max_hour: int | None = None, max_day: int | None = None,
                       now_fn=time.time) -> tuple[bool, str | None]
def resolve_source(flag: str | None, env: dict | None = None) -> tuple[str, str | None]   # (source, refusal M1|None)
def monid_precheck(*, status_runner=None, env: dict | None = None) -> str | None            # M7 | M8 | None
def monid_call(kind: str, arg: str, *, runner=None) -> str                                  # the payload text
def _monid_payload(text: str) -> tuple[dict | None, str | None, str | None]                 # (payload, class, msg)
def status_merged(*, runner=None) -> str                                                    # the `x status` body
def run_x(rest: list, *, rl_path: Path = RL, runner=None, monid_runner=None,
          source: str | None = None, now_fn=time.time, sleep_fn=time.sleep) -> str
```
`run_x` compatibility that must hold: called positionally as `run_x(rest)` by `main`, and with
`rl_path=/runner=/now_fn=/sleep_fn=` by the selfcheck. `runner` keeps its exact meaning: the burner executor. New
params are keyword-only with defaults. `source=None` means "resolve from `--source`, then env, then `auto`".

Order inside `run_x` for a non-status kind:
1. `resolve_source` → M1 on bad value.
2. If the effective source is `monid` or `auto`: `monid_precheck()` → M7/M8; `acquire_monid_slot()` → M3/M3b;
   `monid_call(...)`; `_monid_payload(...)`.
3. Success → return the payload text unchanged (it already carries `source` and `rows`).
4. Failure class in the fallback group and source is `auto` → stderr M2, then the existing
   `burner_precheck()` + `acquire_xread_slot()` + `xread.py` path, and the returned payload gets
   `"source": "burners-fallback"` inserted (parse the JSON, set the key, re-dump; if the text is not JSON, prefix
   nothing and return the text as today).
5. Failure in the terminal group with source `auto` → M6. With source `monid` → M4 (or M11 for `not_installed`).
6. Source `burners` → today's code path, unchanged, and the payload gets `"source": "burners"` on the same
   best-effort JSON edit.

The module docstring gains one line: `--source monid|burners|auto` on the `x` line. **The `usage:` string returned by
`run_x` must not change**: case (m) asserts it character for character.

---

## 8. Selfcheck cases to add in `cosctl.py`

Hard facts first:
- Cases (a) to (m) exist, and **(n) is already taken** (the clock-drift case, lines after (k) in `selfcheck()`).
  New cases therefore start at **(o)**. This is the one place the request's wording is out of date with the code.
- The printed count is derived from the `# (x)` markers, so it moves from `OK (14 checks)` to `OK (21 checks)` with no
  assertion to touch.
- One scaffolding change is allowed and required: at the top of the `try:` in `selfcheck()`, save
  `os.environ.get("COS_XREAD_SOURCE")`, set `os.environ["COS_XREAD_SOURCE"] = "burners"`, and restore it in the
  existing `finally:`. Comment why: cases (a)-(n) prove the burner limiter and must never reach a real monid
  subprocess. **No assertion inside (a)-(n) changes, and no case body is edited.**
- New cases must pass `source=` explicitly and stub `monid_runner`, so they never depend on ambient env and never
  spawn anything. Offline, no sleep beyond the existing fake clock, no files outside the temp dir.

**(o) Source resolution.** `resolve_source(None, {}) == ("auto", None)`;
`resolve_source("burners", {}) == ("burners", None)`; `resolve_source(" MONID ", {}) == ("monid", None)`;
`resolve_source("sft", {})` refusal starts `refused:` and contains `sft` and `monid, burners or auto`;
`resolve_source(None, {"COS_XREAD_SOURCE": "burners"}) == ("burners", None)`; flag beats env;
`run_x(["search", "q", "--source", "burners"], monid_runner=<fail>, runner=stub)` → the stub is called and the arg it
receives is exactly `"q"`, with no `--source` left in it.

**(p) Monid limiter.** With a temp `rl_path`: 60 acquires pass and record 60 stamps; the 61st is refused, message
starts `refused:`, contains `60` and `last 60 minutes` and a `next slot in <n>s`, records nothing, sleeps for nothing;
the day cap refuses after `max_day` with `last 24 hours`; a 25h-old stamp is pruned; corrupt JSON and a `1e18` future
stamp recover exactly like cases (f) and (h); the lock file appears next to the history file.

**(q) Monid precheck.** `monid_precheck(status_runner=...)` returns None at balance 0.10 and 0.11, M7 below 0.10 with
the balance and floor both formatted to 2 decimals, M8 when `balance_usd` is None, None when asked with
`status_runner=None` is not used (it must go through `monidread.status_payload`, so assert only the returned strings).

**(r) Routing matrix.** Five stubs, zero real processes:
1. monid ok → payload returned as-is, starts with `{`, contains `"source": "monid"`, and the burner history file is
   byte-identical before and after (no burner slot).
2. `error_class: "transport"` under `auto` → the burner stub runs exactly once, the payload carries
   `"source": "burners-fallback"`, and `state/xreads.json` gained exactly one stamp.
3. `search` returning `{"result": [], "rows": 0}` under `auto` → zero burner slots spent and the payload is returned.
4. `error_class: "timeout"` under `auto` → zero burner slots, refusal starts `refused:`.
5. `error_class: "transport"` under `monid` → zero burner slots, refusal contains `Source is monid`.
6. both lanes fail → M9 contains both reasons.

**(s) Exit codes.** `main(["x", "search", "q"])` returns 2 for M1, M3, M7 and M6 payloads (patch `run_x` the way case
(m) does, do not edit case (m)), and 0 for a Monid success payload.

**(t) `x status` merge.** With both lanes stubbed: the result parses as JSON, keeps the burner `state`/`spent_today`/
`cap` keys at the top level, has `source_mode`, and `monid` with the nine documented keys; `state/xreads.json` and
`state/monid-reads.json` are both untouched; a failing monid status still returns valid JSON with
`"monid": {"state": "unknown", ...}`.

**(u) The Monid lane's own checks run.** `import monidread` and `_ck(monidread.selfcheck() == 0, ...)`, so Ali's one
command (`cosctl.py --selfcheck`) covers the row mapping too. `monidread.py --selfcheck` also works standalone.

`monidread.selfcheck()` cases (offline, pure, `runner` seam only):
**m1** `iso_utc` round trip and junk. **m2** `avatar_bigger` (`_normal.`→`_bigger.` once, already bigger unchanged,
non-https → None). **m3** `media_rows` for photo/gif/video/unknown/junk. **m4** `row_search` on a full item: exact key
set, `created_at` ends `Z`, `is_reply` 1 when `inReplyToId`, row `None` when `id` or `authorUsername` is missing.
**m5** `row_tweet` and `row_user_post` alias handling, `author_followers` None on a user post. **m6** `profile_row`
key set. **m7** env parsing and clamping for all five env vars (blank, `abc`, negative, huge). **m8** `slim` caps at 20
and never reorders. **m9** `provider_endpoint_allowed` rejects `scrapecreators` and `/twitter.post_create`.
**m10** `log_run` caps at 500 and keeps the newest. **m11** every refusal string M1-M11, M3, M3b, M4-M9, M11 exists in
`cosctl`+`monidread` source with its `{placeholders}` intact (a grep-free source read through `inspect.getsource`), so
a later edit cannot silently reword a refusal Ali was told to expect.

**Must not change in `cosctl.py`:** `acquire_xread_slot`, `xread_limits`, `_parse_env_int`, `_load_hist`, `_save_hist`,
`burner_precheck` and all its message text, the `run_x` `usage:` string, `main()`'s exit mapping, the case bodies (a)
to (n), `parallel_selfcheck()`, and every draft/push/gate function.

---

## 9. T3: `state/cold_hunt_helper.py` (wording + one assert, nothing else)

1. Two user-facing strings stop saying "burner", because the primary path is Monid now:
   `"{source_tag}]: burner read timed out after ..."` → `"{source_tag}]: X read timed out after ..."`
   in `run_search_and_filter`, and `"stopped: burner read timed out after ..."` →
   `"stopped: X read timed out after ..."` in `replies_check`. Same length rule, same `HELPER_READ_TIMEOUT_S` number
   in the text. No other message changes.
2. One line after the full-file load in `run_search_and_filter`:
   `print(f"[{source_tag}] read: {len(rows)} rows, source: {(full or {}).get('source') or 'unknown'}")`
3. One added selfcheck assert (append to the existing group 5): a payload
   `{"nonce": "n1", "source": "monid", "kind": "search", "result": [<one mapped row>]}` written to a temp
   `LAST_XREAD` is accepted by `load_last_xread("n1")` and the same payload with `nonce: "n0"` is rejected. Monkeypatch
   `LAST_XREAD` the way the file already does elsewhere; restore it.
4. Nothing else. `HELPER_READ_TIMEOUT_S` stays 600, `COSCTL`, `LAST_XREAD`, `new_nonce`, `group_reply_rows`,
   `read_error`, `push_cold` and the tone-read logic are untouched. The file's docstring gains one sentence: the full
   read now comes from `monidread.py` or `xread.py` and both write `state/last-xread.json` with the same nonce.

### 9.5 Amendment (orchestrator, after both slice-ii reviews)

Item 1's "No other message changes" is lifted for these three strings only, because they are now false on the Monid
lane, which is the default: the 0-row message at `:658` ("the burner returned 0 rows ... not a quality outcome" — a
0-row Monid answer is legitimate data, D9/M10), the timeout message and comment at `:416-420` (they name
`state/xreads.json` and `xread.py` as if the burner lane always ran), and the same phrasing at `:749-750` in
`replies_check`. New rule for all three: name no lane and no budget file, and state that a 0-row answer is a real
result. Logic, timeouts and branches are still frozen. Fix slice C2 carries the exact wording.

---

## 10. Docs and rule changes (exact deliverables)

Rule changes go into `~/cos-agent/rules/`, never only into chat or memory (`rules/RULES.md` §0).

**T4 `AGENTS.md`**: replace only the second bullet of "Hard rules" ("X READS GO THROUGH BURNERS ONLY ... No fallback.")
with:
> - X READS GO THROUGH MONID FIRST, BURNERS AS FALLBACK, via `python3 ~/cos-agent/cosctl.py x ...`
>   (`x search|profile|posts|tweet <arg> [--source monid|burners|auto]`, default `auto`). Monid is the paid primary
>   (`monidread.py`, `anyapi`/`sft` lanes only, never `scrapecreators`); burners (HazelChase3s, CarlSteven1e through
>   `xread.py`, `X_TRANSPORT=burners` forced) answer only when Monid hits a transport failure, and every fallback is
>   announced and tagged `source: burners-fallback`. Never use, suggest or ask for the main account's session, Ali's API
>   access, Grok Bot's 1,000-a-day reads, ScrapeCreators, curl or a browser against x.com. If both lanes are down, say so
>   and stop. A 0-row Monid answer is an empty result, never a reason to spend burner budget.
Keep the burner-budget bullet as it is, and append one sentence to it: "Monid has its own budget: 60 reads per rolling
hour, 240 per rolling 24 hours, and a $0.10 balance floor (`COS_MONID_MIN_BALANCE`); both are shown by `x status`."
Do not touch the "NO X WRITES AT ALL" bullet, and do not touch the `~/Repos/agent-rules` bullet (it already carries the
standing requirement; see 10.6).

**T5 `OPERATOR.md`**: rename the section "X reads: burners only" to "X reads: Monid first, burners as fallback", and
inside it: the command list with `--source`, the two budgets, `monidread.py` vs `xread.py` in one line each, the shared
`state/last-xread.json`, the usage log, and `x status` showing both. Keep every burner sentence that is still true
(pool cap 100, reserve 30, 12 per rolling 10 minutes, 15s gap, no ScrapeCreators, no main account, no fallback from
burners to anything else). Add a subsection "When Monid fails" mirroring "When a burner fails" with the four fallback
classes and the four terminal ones from section 4 of this brief, and a subsection "Monid spend" with the three prices,
the wave cost ($0.0030) and `monid balance --json` being free. Note the two new offline checks:
`python3 cosctl.py --selfcheck` and `python3 monidread.py --selfcheck`.

**T6 `rules/RULES.md`**: add section 19 verbatim:

> ## 19. X reads: Monid primary, burners as fallback (Ali, Dec 8, 2026)
>
> "monid becomes the main x read tool .. burners keep as fallback"
>
> 1. **Two lanes, one entry point.** Every X read still goes through `python3 ~/cos-agent/cosctl.py x ...`
>    (`x search|profile|posts|tweet <arg>`, `x status`). Monid (`monidread.py`) is the primary lane; burners
>    (`xread.py`, `X_TRANSPORT=burners` forced) are the fallback. `COS_XREAD_SOURCE` (or `--source` per call) picks:
>    `auto` (default, Monid first), `monid` (Monid only), `burners` (burners only).
> 2. **No X writes, ever.** Neither lane can write. Monid is called only with `run` and `balance`, only against
>    `/twitter.search`, `/twitter.tweet`, `/twitter.profile`, `/twitter.user_posts` and `/free/x/profile`, only through
>    the `anyapi`, `sft`, `tikhub` and `everyinfra` lanes. `scrapecreators` stays banned as a read source even though
>    Monid can front it. No main-account session, no Ali API access, no Grok Bot reads, no curl or browser at x.com.
> 3. **Fallback is narrow and loud.** `auto` falls back only when Monid fails before producing a run: `not_installed`,
>    `auth`, `transport`, `run_failed`. A 0-row answer, a timeout, a balance floor hit, a cap hit, an unparsable payload
>    or a route error is terminal and never spends burner budget. Every fallback prints a `note:` line and tags the
>    payload `source: burners-fallback`.
> 4. **Budgets stay truthful.** Burners: 12 reads per rolling 10 minutes with a 15s minimum gap, 100 page actions a day
>    shared with the dashboard, `COS_BURNER_RESERVE=30`. Monid: 60 reads per rolling hour, 240 per rolling 24 hours,
>    `COS_MONID_MIN_BALANCE` floor (default $0.10), usage log `state/monid-runs.json`. `x status` is free and shows both.
> 5. **One handoff.** Both lanes write the full untruncated read to `state/last-xread.json`, nonce-bound from
>    `COS_XREAD_NONCE`, before the slim stdout copy. `cold_hunt_helper.py`, `cos.py` and the cold cards need no
>    knowledge of the source.
> 6. **Report the source.** Every read report says which lane answered (`source: monid` / `burners` /
>    `burners-fallback`), rows read, cost when it was Monid, and the budget left.
> 7. **Known gaps on the Monid lane:** no `quoted` object, no `card` (link preview), no `author_bio`, and no
>    `author_followers` on `user_posts`. A cold card that needs the quoted post or the link card is read once with
>    `x tweet <id> --source burners`; follower counts come from the mirror maps as before, labelled "followers
>    unverified" when they cannot be settled.

**T7 `rules/INDEX.md`**: one edit in section 0, next to the existing `RULES.md` §18 pointer:
`**rules/RULES.md section 19 (X reads: Monid primary, burners fallback, one nonce-bound handoff, both budgets)**`.
No new table row.

**T8 `rules/cold-reply-search.md`**: §7 first paragraph: replace "Allowed X path: only `python3 ~/cos-agent/cosctl.py
x ...` (burners HazelChase3s and CarlSteven1e through `xread.py`)" with the two-lane sentence (Monid first, burners
fallback, `--source`, one nonce-bound handoff) and keep every command name. Add the Monid budget line (60/hour, 240/day,
$0.10 floor, costs above) next to the burner budget line, and state that the 12-per-10-minutes pacing applies to the
burner lane only. §14.1 item 1 gains one clause: "Monid is not paced (no browser to serialise); its limit is the hourly
cap and the balance floor, and `x status` shows both." §13.5 keeps working unchanged because the tone-read query
(`conversation_id:... filter:replies`) is honoured by Monid's `/twitter.search`, and both lanes fill
`in_reply_to_tweet_id` and `conversation_id`.

**10.6 The standing `~/Repos/agent-rules` requirement (request item 8)**: already written, twice, and must NOT be
reworded or duplicated:
- `AGENTS.md`, "Hard rules", bullet `IMPLEMENTATION WORK FOLLOWS ~/Repos/agent-rules (Ali, Dec 8).`
- `rules/RULES.md` §18, "Every implementation job follows `~/Repos/agent-rules` (Ali, Dec 8, 2026)"
- `rules/INDEX.md` §0 already points at §18.
The deliverable here is a check, not new text: T4, T6 and T7 must confirm those three are still present after their
edits and say so in their pi report. §18's requirements that bite this change: planner brief (this file), one task per
implementer, reviewer plus independent adversarial reviewer, no test runs (Ali tests; the `--selfcheck` code stays
consistent and is never run by an agent), entry points really run (`monidread.py` ends with
`if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`), and the CHANGELOG rule. This repo has no git and no
`CHANGELOG.md`, so §18's documented equivalent applies: an append to `state/memory.md` written by the orchestrator, in
the `## YYYY-MM-DD - title` / **What** / **How** / **Follow-up** shape (section 11).

---

## 11. Plan-file row and CHANGELOG draft

No plan file exists in this repo. The §18 equivalent row is the `state/memory.md` append, written by the orchestrator
(never an implementer), on Ali's word:

```
## 2026-12-08 - Monid becomes the primary X read lane
**What** cosctl.py x now reads through monidread.py (Monid anyapi, pinned routes) and falls back to the burners
(xread.py, unchanged) only on a not_installed/auth/transport/run_failed failure; both lanes write the full, nonce-bound
read to state/last-xread.json. New state/monid-reads.json limiter (60/hour, 240/24h) and state/monid-runs.json usage
log; COS_MONID_MIN_BALANCE floors spend at $0.10; x status shows both budgets.
**How** brief docs/briefs/2026-12-08-monid-primary-x-read.md, tasks T1-T8, reviewer plus adversarial reviewer.
**Follow-up** Ali runs one smoke read (`cosctl.py x search "coding agent"`), then `cosctl.py --selfcheck` and
`monidread.py --selfcheck`; refresh AGENTS.md/OPERATOR.md copies on the box side through the two-way sync; revisit
paging (nextCursor) and Monid quoted/card gaps once a QT cold card needs one.
```

---

## 12. Risks

1. **Row-key drift.** The section 3 table is derived from `monidread.py`'s prototype plus every key
   `cold_hunt_helper.py` reads. T1 must confirm it against `xclient.candidate_row` before writing, and report any
   difference. Wrong keys break Gate 1 silently (rows with `None` views), which no selfcheck can catch.
2. **CLI flag names.** `monid run` flags beyond `-p/-e/-i/-w/-j` are unverified here. Do not invent `--max-cost`; the
   route is pinned, so it is not needed. Read the local SKILL.md instead.
3. **A failed or timed-out run may still be billed.** Fallback could therefore spend money AND a burner action.
   Mitigated by making `timeout` and `run_failed`-with-output terminal, and by logging `cost_usd` whenever a receipt
   exists.
4. **The free tier is shared** with Monid's other social tools (50/h, 200/day across x/instagram/youtube/tiktok/reddit/
   linkedin) and does not honour `since_time:`. That is why free search is off: a 429 or a `not_found` would look like
   "no data".
5. **`author_followers` is absent on `user_posts`.** Gate 1 on `x posts` rows depends on the mirror follower maps and
   the "followers unverified" label, which is already the documented fallback.
6. **No `quoted` and no `card`.** Quote-post cold cards and link-teaser cards need one burner read. Documented in §19.7.
7. **Two budget files.** `monid-reads.json` (limiter, cosctl) and `monid-runs.json` (log, monidread) must never be
   written by the same process, and both must prune rather than reset. A hand edit of either is a budget reset: say so
   in OPERATOR.md.
8. **Selfcheck scaffolding.** Setting `COS_XREAD_SOURCE=burners` inside `selfcheck()` must be restored in the existing
   `finally`, or a later real read in the same process inherits it. The reviewers must check that no (a)-(n) assertion
   moved.
9. **Cost surprise on `x posts`.** The prototype charged two paid reads (profile then user_posts) per call. T1 must do
   one. This is decision D6.
10. **Rollout.** Nothing proves the live path until Ali spends one real read. Recommend one `x search` smoke read first,
    then a wave.
11. **Timeout budget.** `run_x` Monid timeout 240s + precheck 60s stays under `HELPER_READ_TIMEOUT_S` (600s), so a
    helper read cannot be cut off mid-flight. Keep that ordering if any number changes.

---

## 13. Decisions for Ali (recommended default in bold)

| id | decision | recommendation |
|---|---|---|
| D1 | Default value of `COS_XREAD_SOURCE` | **`auto`** (Monid first, burner fallback on transport failure). `monid` would make the fallback Ali asked for unreachable; `burners` would make Monid opt-in. |
| D2 | Monid read caps | **60 per rolling hour, 240 per rolling 24 hours** (`COS_MONID_MAX_HOUR`, `COS_MONID_MAX_DAY`). A wave costs about 8 reads. |
| D3 | Balance floor | **$0.10** (`COS_MONID_MIN_BALANCE`). About 250 search reads, and it trips long before a wave dies mid-flight. |
| D4 | Free `sft` lane | **Off by default; profile only when `COS_MONID_FREE=1`.** Never for search (operators unsupported, verified). |
| D5 | Full-result file | **One shared `state/last-xread.json`**, source-tagged inside. Zero change to `load_last_xread`. `state/last-monidread.json` stays on disk untouched and is simply no longer written. |
| D6 | `x posts` cost | **One paid read; `author_followers` from the mirror maps.** The prototype's hidden second profile read doubles the price of every timeline scan. |
| D7 | Burner fallback visibility | **Announce on stderr + tag `source: burners-fallback`**, never silent. |
| D8 | Paging | **Single page (20 rows) in v1**, matching the burner path's one page. `nextCursor` paging is a separate brief. |
| D9 | A 0-row Monid answer | **Never falls back.** Returned as data with `rows: 0`, so a quiet hour can never quietly cost 100 burner actions. |
| D10 | Monid timeout | **120s wait, 240s outer**, terminal (no fallback), because a killed run may still be billed. |

---

## 14. Out of scope

No change to `cos.py` (it already routes every read through `cosctl.py x`), no change to `state/xreads.json` semantics,
no `grok_drop.py` or dashboard work, no deploy, no systemd, no crontab, no x-creation edit, no Monid install or
re-authentication, no Monid "runs" management UI, no paging, no `tikhub`/`everyinfra` routes in v1.
