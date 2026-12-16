# T2b implementer report (Pi) - cosctl.py selfcheck cases (o)-(u) + env isolation

File changed: `/home/xcreation/cos-agent/cosctl.py` only. Nothing in (a)-(n) edited, no assertion inside them
touched, no protected function touched (`acquire_xread_slot`, `xread_limits`, `_parse_env_int`, `_load_hist`,
`_save_hist`, `burner_precheck`, the `run_x` `usage:` string, `main()`'s exit mapping, `parallel_selfcheck`, every
draft/push/gate function are byte-identical). Nothing was run.

S: scaffolding - `COS_XREAD_SOURCE` saved at the top of `selfcheck()`'s `try:`, forced to `"burners"` before the temp
dir work, restored (deleted when it was unset) in a `finally:`; one comment says cases (a)-(n) prove the burner
limiter and must never reach a real monid subprocess.
o: `resolve_source` - auto default, explicit burners, `" MONID "` trimmed+lowered, M1 for `sft` (starts `refused:`,
  contains `sft` and `monid, burners or auto`), env honoured, flag beats env; then `run_x(["search","q","--source",
  "burners"])` calls the burner stub with exactly `("search","q")` and never the monid stub.
p: Monid limiter - 60 acquires pass and record 60 stamps, the 61st refuses with `60`/`last 60 minutes`/`next slot in
  <n>s`, records nothing and does not move the fake clock; the day cap refuses with `last 24 hours`; a 25h-old stamp is
  pruned (with `max_day=1`, so it would refuse if not pruned); corrupt JSON and 60x `1e18` recover to exactly the one
  new stamp (as (f)/(h)); the lock file exists beside the history file.
q: floor - None at 0.10 and 0.11, M7 at 0.09 with `$0.09` and `$0.10` both 2dp, M8 for `None`/`"abc"`/`nan`/`True` and
  for a crashing probe (fail closed), and the real no-runner path refuses at 0.02 against a 0.50 floor.
r: routing matrix - (r1) monid ok returned as-is, starts `{`, has `"source": "monid"`, burner stub never called and the
  burner history file byte-identical; (r2) transport under auto -> burner stub called exactly once, payload carries
  `"source": "burners-fallback"`, the burner history gained exactly one stamp; (r3) `{"result": [], "rows": 0}` under
  auto -> zero burner slots and the payload returned; (r4) timeout under auto -> zero burner slots, `refused:` M5;
  (r5) transport under `monid` -> zero burner slots, `Source is monid`; (r6) both lanes fail -> M9 carries both reasons
  and exactly one burner slot is spent.
s: exit codes - `main(["x","search","q"])` with a patched `run_x` returns 2 for M1, M3, M7 and M6 payloads (M3 asserted
  twice, before and after the loop) and exits 0 for a Monid success payload (see S1).
t: `x status` merge - parses as JSON, keeps `state`/`spent_today`/`cap` at the top level, has `source_mode`, has the
  `monid` block with every documented key; the real `monidread.status_payload` path also parses, is `state: ok`, counts
  the 1970 stamp as 0 hour/0 day reads and writes neither limiter file; a raising monid status still returns valid JSON
  with `"monid": {"state": "unknown", ...}`, an error line, and the burner half intact.
u: `import monidread` (aliased `_mr`), `_mr.selfcheck` callable, and `_mr.selfcheck() == 0`.
C: count is still derived from the `# (x)` markers; with (o)-(u) present the set is a..u = 21, so it prints
  `OK (21 checks)` with no hardcoded number.

## Deviations, with reasons

S1: `selfcheck()` had no `finally:` of its own (only the nested ones in cases (l) and (m)), so I added a `finally:` to
  the existing `try:`/`except AssertionError:` pair - otherwise the saved `COS_XREAD_SOURCE` cannot be restored on a
  FAIL, which the brief requires.
Q1: the brief's "`status_runner=None` is not used (it must go through `monidread.status_payload`, so assert only the
  returned strings)" cannot be exercised against the real CLI offline, so the no-runner path is driven through
  `monidread.status_payload` with `monidread.balance_usd`, `monidread.min_balance` and `monidread.MONID_READS`
  temporarily stubbed/pointed at the temp dir (restored in `finally`) and only the returned string is asserted. Every
  (q) call also passes `env={}` so an ambient `COS_MONID_MIN_BALANCE` cannot move the floor.
P1: `acquire_monid_slot` has no sleep seam by design (no gap on this lane), so "sleeps for nothing" is proved as "the
  fake clock did not move" on the refused call.
R1 (the one real finding): `monid_call` accepts `runner` but never uses it - its body always calls
  `subprocess.run([sys.executable, monidread.py, ...])`. A `monid_runner` stub alone therefore spawns a real process,
  which (r)/(s)/(t) must not do. I did not patch production code (out of my slice), so case (r) installs
  `globals()["monid_call"] = _monid_seam` for the duration (restored in `finally`): the seam forwards run_x's
  `runner=` kwarg to the stub and returns a diagnostic `bad_output` payload, never a subprocess, if run_x ever stops
  passing it - so (r1) fails loudly instead of silently spawning. Fix belongs in T2 or a follow-up: add the missing
  `if runner is not None: return str(runner(kind, arg))` to `monid_call` before it can be trusted as a seam.
R2: (r)-(t) pin `COS_MONID_MAX_HOUR`/`COS_MONID_MAX_DAY`/`COS_MONID_MIN_BALANCE` and also
  `COS_XREAD_MAX_10M`/`COS_XREAD_MIN_GAP_S` (restored in `finally`) and point `cosctl.MONID_RL` and
  `monidread.MONID_READS` at the temp dir, so an ambient cap/floor cannot change the routing and no live limiter file
  is read or written. r2's M2 note goes to stderr and is captured with `redirect_stderr`.
S1b: `main()` returns `None` on success - it only returns a non-zero int on failure and the `__main__` guard maps
  `None` to exit 0 (case (m) relies on exactly this). "0 for a Monid success payload" is therefore asserted as "not a
  non-zero int", which is the entry point's own contract; the refusal side is asserted as literal `== 2`.
T1: the brief says the monid half has "the nine documented keys", but brief section 5.4 documents twelve (`free_tier`,
  `default_routes` and `error` on top of the nine) and `status_merged` initialises all twelve on every call. The case
  asserts all twelve - a superset of the nine, so this is stronger, not weaker.
T2: `_burner_status_probe` returns `None` whenever any `runner` stub is passed (its `if runner is not None` guard), so
  the burner half of `x status` cannot be stubbed through `runner`. It is stubbed at `subprocess.run` with a
  `subprocess.CompletedProcess` lookalike, the same technique case (l) already uses, which keeps the probe's own
  parsing in the loop and spawns nothing. For the "untouched" assertion I use temp stand-ins for both history files and
  additionally call the real `monidread.status_payload` (only `balance_usd` stubbed) to prove it reads the limiter file
  and writes it never; note `status_payload`'s `log_path` default is bound at import time, so
  `state/monid-runs.json` is read (never written) by that one call.
