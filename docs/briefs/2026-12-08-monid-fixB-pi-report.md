# Fix report B: cosctl.py (adversarial FAIL findings F1-F7)

File edited: `/home/xcreation/cos-agent/cosctl.py` only. Nothing was run: no selfcheck, no py_compile, no monid CLI,
no git. `monidread.py`, docs and rules untouched.

## F1 (should-fix) `source` is always tagged on the burner lane

Change: the burners branch of `run_x` now returns `_tag_source(text, "burners")` unconditionally, so
`COS_XREAD_SOURCE=burners` and the plain default path label their payload too. `_tag_source` is unchanged: it never
overwrites an existing `source`, never touches an `{"error": ...}` payload or non-JSON text.

Deviation (required by F1): case (l) asserted `ok_payload == good`, i.e. byte equality of a burner success. That
invariant is now false by design, because F1 adds the tag to that same path. The assert was changed to parse the
payload and compare the read's own fields plus `source == "burners"`. It is strictly stronger than before (it now
pins the tag as well) and still proves the original point: a success is never misread as a refusal or mangled. No
other case body was touched.

## F2 (should-fix) a truncated-but-paid wrapper is a success, not a refusal

Change: new `_looks_like_truncated_wrapper(raw)`, used from the `json.loads` failure path in `_monid_payload`. When
the text starts with `{"` and contains both `"source"` and `"result":`, `_monid_payload` returns
`({"truncated": True}, None, None)`, which satisfies the existing `payload is not None and not cls` success test in
`run_x`; `run_x` returns the text untouched, so `cold_hunt_helper.load_last_xread(nonce)` still reads the FULL rows
from `state/last-xread.json`. No row is invented.

The guard is deliberately narrow so it can never swallow a refusal: a text that starts `{"error"` / `{"error_` or
contains `"error_class"` is not treated as a wrapper, and anything else that fails `json.loads` stays `bad_output`.

Selfcheck case (v) added: a truncated wrapper is success-with-no-class, a truncated `{"error": ...}` (crafted to
contain both `"source"` and `"result":` so the error guard itself is exercised) still refuses as `bad_output`, a
non-wrapper truncation stays `bad_output`, and one end-to-end `run_x` call returns the truncated text byte for byte.

## F3 (should-fix) `--source` can no longer hijack a query

Change: a trailing `--source <v>` is stripped only when `<v>` (stripped, lowercased) is in `SOURCES`;
`--source=<v>` follows the same rule. Anything else stays in the joined query text and reaches the read unchanged.
M1 is untouched, and `resolve_source` still refuses an unknown value from the env var or the `source=` parameter.

Case (o) extended: `run_x(["search", "getting --source right"], monid_runner=<ok stub>, source="monid")` must hand
the stub the full string `getting --source right`, and `--source=bogus` must stay inside the query. Both run with
`monid_precheck` and `monid_cli_missing` stubbed and `MONID_RL` in the temp dir, so they stay offline.

## F4 (should-fix) the timeout stack now fits under the helper's 600s

Change: `MONID_READ_TIMEOUT_S = 240` -> `150`, with the hop-by-hop arithmetic in a comment at the constant:
balance probe 30 + monidread.py 150 + burner precheck 60 + xread.py 300 = 540 < 600. xread.py's 300s is unchanged.

The redundant 60s hop was removed: `burner_precheck` gained an optional `seen` dict that receives the status payload
it already paid for, and the M2 note reuses it instead of calling `_burner_status_probe` a second time. The
fallback path now spawns exactly the four processes counted above.

## F5 (nit) the note no longer prints a false `0/0`

Change: when the reused probe has no usable `spent_today`/`cap`, the note is `MSG_M2B`, which keeps every M2 field
and says `today unknown (the burner status probe did not answer)` in place of the two numbers. `MSG_M2` itself is
byte-identical (monidread's m11 compares it), so no other pair was reworded.

## F6 (nit) `x status --source monid`

Change: `run_x`'s status branch passes the stripped `flag` to `status_merged(source=...)`, which resolves
`resolve_source(source, env)` so the flag wins over the env var. `source=None` keeps the old env/default behaviour.
Case (c) still holds (a `runner` stub returns its text before any of this). Case (t) gained one assert:
`status_merged(monid_fn=..., env={"COS_XREAD_SOURCE": "burners"}, source="monid")` reports `source_mode: "monid"`.

## F7 (cheap) an absent CLI costs no Monid slot

Change: new `monid_cli_missing()` (`shutil.which("monid") is None`, fails open). `run_x` checks it before
`monid_precheck` and before the slot, sets the class to `not_installed` and skips both the balance probe and
`acquire_monid_slot`, so nothing is recorded. Routing is unchanged afterwards: `auto` spends exactly one burner read,
`--source monid` still answers M11.

Case (w) added: with the CLI reported absent, `auto` falls back once with no `state/monid-reads.json` written, the
paid read is never attempted, and `--source monid` returns M11.

## Tolerance for monidread's in-flight changes

- New `billed` key: `_monid_payload` reads only `error` / `error_class`, so an extra key is ignored.
- New `money` class: added to `MONID_ERROR_CLASSES` so it stays a truthful named refusal instead of being reported as
  `bad_output`. It is deliberately NOT in `FALLBACK_CLASSES` (money is not transport), so `auto` refuses with M6 and
  `--source monid` with M4, matching spec section 4.

## Extra selfcheck hardening (no case body weakened)

- The (r) region now also stubs `monid_cli_missing` to `False`, so cases (r1)-(r6) stay deterministic on a host that
  has no `monid` on PATH, and restores it in its `finally`.
- The selfcheck prologue pins `COS_MONID_MAX_HOUR` / `COS_MONID_MAX_DAY` (restored in the outer `finally`), because
  the (o)/(v)/(w) cases now drive `run_x` itself and an ambient value must not turn a stubbed read into an M3 refusal.
- Case count is derived from the `# (x)` markers, so it now reports 23 checks; (a)-(n) bodies are otherwise intact
  apart from the single F1-required assert in (l).

## Not done on purpose

No test, build or lint was executed (Ali tests). Nothing outside `cosctl.py` was read for writing; `monidread.py` is
owned by the parallel fixer.
