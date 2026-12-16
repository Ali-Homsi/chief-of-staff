# Adversarial review brief: slice (i), Python backend

Your job is to BREAK this change, not to approve it. Assume the diff is wrong and find the way it fails.

Read-only. Never edit a file. Never run anything (no selfcheck, no py_compile, no python, no monid CLI, no git).

Files under attack:
- `/home/xcreation/cos-agent/monidread.py` (1,346 lines, new)
- `/home/xcreation/cos-agent/cosctl.py` (1,399 lines; new Monid source layer + selfcheck cases (o)-(u))

Spec: `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read.md` (sections 2-8). Request with verified
endpoint facts: `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-request.md`. Rules:
`/home/xcreation/cos-agent/rules/RULES.md` sections 18-19 and `/home/xcreation/cos-agent/AGENTS.md` "Hard rules".

You have NOT been given the correctness reviewer's findings. Do not go looking for them. Form your own view.

## Attack surface to work through

1. **Fallback logic.** Find the input that makes `auto` spend a burner read when it should not, or refuse when it
   should fall back. Consider: an error payload with no `error_class`; an `error_class` value not in the nine;
   a payload that is valid JSON but a list; `monidread` exiting 0 with `{"error": ...}`; a monidrun receipt with
   `status: STARTED`; stdout with a leading blank line; stdout of `"null"`; a 12001-char payload.
2. **The 0-row path.** A payload `{"source": "monid", "rows": 0, "result": []}` must be returned as data and must
   never spend burner budget. Find a payload shape that slips past `_monid_payload` into the fallback.
3. **Budget.** `acquire_monid_slot`: a corrupt json; a float stamp of `1e18`; a stamp 1 second in the future; two
   processes at once; a slot taken then a crash. Can the hour or day cap be exceeded, or can a refused call still
   record a slot? Can `x status` itself write to either limiter file?
4. **Money.** `monid_precheck`: balance `0.0999`, balance `"0.10"` as a string, balance unreadable, balance `0.0`,
   negative balance. Can a paid read be charged with the floor unchecked? Can `do_posts` charge twice?
5. **The shared handoff.** A `tweet` or `profile` result is a dict, not a list. What does `save_full` write, and what
   does `cold_hunt_helper.load_last_xread` do when it reads that file on the next call with a stale nonce? Can a
   stale or partial `last-xread.json` be accepted for the wrong call?
6. **Row mapping.** A search item with `id: 0`, `authorUsername: ""`, `createdUtc: null`, `viewCount: null`,
   `inReplyToId: 0`, `media: [{}]`, `media: "str"`. Which of these produce a row with `None` metrics that silently
   passes Gate 1, or a row that crashes the caller?
7. **Selfcheck integrity.** Does forcing `COS_XREAD_SOURCE=burners` inside `selfcheck()` leak when an exception is
   raised before the `finally:`? Do any of (o)-(u) spawn a real process, write a real state file, or sleep for real?
   Does case (c) still hold byte for byte?
8. **Rule contradiction.** Does the shipped code still let anything contradict `AGENTS.md` "Hard rules" or
   `rules/RULES.md` section 19? Are the Monid caps in the code the same numbers as in the docs?
9. **Entry points and timeouts.** `MONID_READ_TIMEOUT_S` vs `HELPER_READ_TIMEOUT_S`; `monid_wait_s` clamps; the
   `__main__` guard; `main()` exit codes.

## Output format

- Every finding: `file:line`, severity (blocker / should-fix / nit), and **the concrete failing input or state**.
  "This could fail on large inputs" is not a finding; "a payload with `result: {}` reaches line N and indexes a list"
  is.
- Anything you cannot pin to a concrete case goes into a separate "unverified suspicions" list, never in FAIL.
- End with exactly one line: `VERDICT: PASS` (you tried and could not break it) or `VERDICT: FAIL`.
- Cap the answer at 40 lines, no preamble. 15-minute hard cap.
