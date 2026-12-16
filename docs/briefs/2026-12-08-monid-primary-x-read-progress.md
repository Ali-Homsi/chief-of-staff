# Progress: 2026-12-08 monid primary X read

One box per implementer task. Tick your box when your file is written.

## Wave 1
- [x] T1 `monidread.py` (full rewrite of the prototype in place) — done, cancelled at cap, verified by orchestrator

## Wave 2
- [x] T2 `cosctl.py` — routing done, cancelled at cap; tests split to T2b
- [x] T2b `cosctl.py` selfcheck (o)-(u) + env isolation
- [x] T2c `cosctl.py` monid_call runner seam fix
- [x] T3 `state/cold_hunt_helper.py`

## Wave 3
- [x] T4 `AGENTS.md`
- [x] T5 `OPERATOR.md`
- [x] T6 `rules/RULES.md`
- [x] T7 `rules/INDEX.md`
- [x] T8 `rules/cold-reply-search.md`

## Wave 4
- [x] slice (i) adversarial: FAIL (2 blockers, 4 should-fix, 3 nits) -> fix slices A (monidread) + B (cosctl) running
- [x] slice (i) correctness: FAIL (1 blocker, 2 should-fix, 2 nits) -> B2 queued, rest in A/B
- [x] slice (ii) adversarial: FAIL (2 should-fix, 4 nits, all wording) -> C2 queued
- [x] slice (ii) correctness: PASS
- [x] slice (iii) docs: FAIL (1 blocker, 1 should-fix, 2 nits) -> fixed by orchestrator, re-review pending
- [x] fix A `monidread.py` (billed flag, in-flight=timeout, money class, id 0, junk items, m12)
- [x] fix C `xread.py` + helper (`source: burners` in handoff, `allow_empty`, case 5c)
- [x] fix C2 helper wording (0-row, timeout, 5b2 dict assert, docstring)
- [x] fix B `cosctl.py` (tag always, truncated wrapper ok, flag values, 150s cap, M2B, status source, no-CLI slot, case v/w)
- [x] fix B2 folded into B4; B3 folded into B4
- [x] fix B4 `cosctl.py` (billed routing, MSG_M12 money, flag anywhere) — verified
- [x] fix B5 `cosctl.py` (ALI DECISION: empty Monid wallet falls back under auto; unreadable stays terminal) — verified
- [x] docs update for the empty-wallet fallback (AGENTS.md, OPERATOR.md, RULES.md, cold-reply-search.md)
- [x] fix A2 `monidread.py` (wait clamp 10..90, default 60, m7 ceiling) — verified
- [x] re-review docs+helper: FAIL (5 findings) -> all fixed by orchestrator (probe 60 -> 570 sum, fallback wording x2, 3-per-turn, lane allowlist, helper docstring)
- [x] re-review backend adversarial: FAIL (1 blocker: pacing sleep hop -> 690 vs 600) + 6
- [x] fix D helper `HELPER_READ_TIMEOUT_S` 600 -> 720, case 9 real stack — verified
- [ ] fix E cosctl (billed fail-closed, dangling --source, truncated tweet, --, seen mandatory, tweet slot) — running
- [ ] re-review backend correctness: CANCELLED at 23 min (over cap, file mutating) -> relaunch as 2 smaller slices after E
- [ ] re-review of slices i, ii, iii after all fix slices
- [ ] `state/memory.md` CHANGELOG-equivalent entry (orchestrator)
