# T2b: cosctl.py selfcheck cases (o)-(u) + env isolation

T2 already wrote and landed the routing code in `/home/xcreation/cos-agent/cosctl.py` (1,065 lines, parses OK):
`parse_env_float`, `monid_limits`, `acquire_monid_slot`, `resolve_source`, `monid_precheck`, `monid_call`,
`_monid_payload`, `status_merged`, `_tag_source`, `_burner_read`, `_burner_status_probe`, the M1-M11 constants
(`MSG_M1`..`MSG_M11`), and the new `run_x` with the 6-step order. T2 was cancelled at the 15-minute DeepSeek cap
before it added the offline test coverage.

**Do ONLY this:**

1. In `selfcheck()`'s `try:`, before the temp dir work: save `os.environ.get("COS_XREAD_SOURCE")`, set
   `os.environ["COS_XREAD_SOURCE"] = "burners"`, and restore the saved value (or delete the key when it was unset) in
   the existing `finally:`. One comment saying why: cases (a)-(n) prove the burner limiter and must never reach a real
   monid subprocess. **Change no assertion and no case body inside (a)-(n).**
2. Add cases `(o)`, `(p)`, `(q)`, `(r)`, `(s)`, `(t)`, `(u)` exactly as brief section 8 specifies:
   `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read.md`.
   Read section 8 only (roughly lines 380-460 of the brief), not the whole file.

Hard requirements for those cases:
- Offline and pure. No real subprocess: pass `monid_runner`/`runner` stubs (`subprocess.CompletedProcess` lookalikes)
  and a temp `rl_path`/`MONID_RL`. No real sleep beyond the existing fake clock.
- Every new case passes `source=` explicitly so ambient env cannot influence it.
- Case (r) must prove the burner history file is byte-identical when Monid answers, and gained exactly one stamp on a
  `transport` fallback.
- Case (u) must `import monidread` and assert `monidread.selfcheck() == 0`.
- The count is derived from the `# (x)` markers, so it should print `OK (21 checks)` once (o)-(u) exist. Do not hardcode
  a count.
- If a case cannot be written as specified because a helper it needs does not exist, write the closest faithful version
  and say exactly why in your report. Never weaken an assertion silently.

Rules:
- Edit ONLY `/home/xcreation/cos-agent/cosctl.py`.
- Edit/write tools only, no bash writes, no git.
- **Do NOT run anything.** No `--selfcheck`, no `py_compile`, no python execution, no monid CLI. Ali tests. Reading with
  `read`/`grep`/`sed -n` is fine.

When done: write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read-T2b-pi-report.md` with the
letter of each case, one line on what it asserts, and any deviation with its reason.
