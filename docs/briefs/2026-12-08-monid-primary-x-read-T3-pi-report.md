# T3 report: `state/cold_hunt_helper.py` (wording + one assert)

Implementer: T3 (pi). Date: 2026-12-08. Brief: `2026-12-08-monid-primary-x-read.md` section 9.
Edited exactly one code file. No other file changed except this report and the T3 tick in the progress file.

## Lines changed (`state/cold_hunt_helper.py`, post-edit numbering)

1. Module docstring, lines 4-6: the rich-cold-cards sentence now says the full untruncated read "now comes from
   `monidread.py` or `xread.py`, and both write state/last-xread.json with the same nonce, so a search is taken from
   that file when it is newer than the call". One sentence, rest of the paragraph unchanged.
2. Line 418 (`run_search_and_filter`, `subprocess.TimeoutExpired` branch): `burner read timed out after` ->
   `X read timed out after`. `HELPER_READ_TIMEOUT_S`, the "read slot is already spent" sentence and the
   `cosctl.py x status` advice are byte-identical.
3. Line 437 (`run_search_and_filter`, right after `full = load_last_xread(nonce)` and the `full`/`parse_xsearch_output`
   branch that sets `rows`), one added line at the surrounding 4-space indent (block body indent):
   `print(f"[{source_tag}] read: {len(rows)} rows, source: {(full or {}).get('source') or 'unknown'}")`
   Placed after `rows` is bound so `len(rows)` is always defined; variable names are the file's own.
4. Line 749 (`replies_check`, timeout branch): `stopped: burner read timed out after` ->
   `stopped: X read timed out after`. Rest of the sentence unchanged.

## Assert added

Group 5 of `selfcheck()` (reply grouping / read-error detection) gets one new sub-case, labeled `# 5b.` after the
existing `read_error` asserts at line 1578, following the file's numbered-group convention:

```python
# 5b. the full-read handoff takes monid's write with this call's nonce and rejects a stale nonce
hx = tmp / "last-xread.json"
real_xread = globals()["LAST_XREAD"]
try:
    globals()["LAST_XREAD"] = hx
    monid_payload = {"nonce": "n1", "source": "monid", "kind": "search",
                     "result": [{"tweet_id": "900", "author": "monidrow", "text": "row",
                                 "author_followers": 5000, "views": 300, "likes": 3,
                                 "replies": 1, "reposts": 0,
                                 "created_at": "2026-12-07T09:00:00Z"}]}
    _atomic_write_json(hx, monid_payload)
    accepted = load_last_xread("n1")
    _atomic_write_json(hx, dict(monid_payload, nonce="n0"))
    stale = load_last_xread("n1")
    assert (accepted or {}).get("source") == "monid" and stale is None, (accepted, stale)
finally:
    globals()["LAST_XREAD"] = real_xread
```

Notes on the two deviations, both forced by the file:

- This file has no `_ck(...)` helper. Its selfcheck uses plain `assert` with a value message inside 13 numbered
  groups, so the new case uses `assert` and the group's existing letter/number convention (`5b.`).
- `LAST_XREAD` is monkeypatched through `globals()` and restored in `finally`, which is exactly how groups 10 and 11
  already patch `load_last_xread`, `load_follower_map` and `subprocess.run`. The temp file lives in the selfcheck's
  existing `TemporaryDirectory`; `_atomic_write_json` is the file's own writer.
- Payload shape follows brief section 3.2: `source`, `kind: "search"`, `nonce`, and `result` as a non-empty list of
  rows. `load_last_xread` only checks nonce, mtime and a non-empty list, so this proves the Monid write is accepted
  and a stale nonce is refused.

## Untouched, as required

`HELPER_READ_TIMEOUT_S` (still 600), `COSCTL`, `LAST_XREAD` default value, `new_nonce`, `group_reply_rows`,
`read_error`, `push_cold`, the tone-read logic, every other message string and every other selfcheck case.
`_n = 13` and the group count were left alone because the assert joined an existing group, not a new one.

## Verification

None run, per instructions (Ali tests). No selfcheck, no python execution, no tests, no git. Edits made with the
edit/write tools only.
