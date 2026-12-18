# Post-Writing Rules v3.1 Remediation and Dashboard Draft-ID Plan

Date: 2026-12-18 (Asia/Damascus)
Owner: Chief of Staff Plan (Gemini 4 Neon)
Implementer: Astra (`gpt-6.3-astra`)
Reviewers: DeepSeek (`deepseek-v4.1-flash`) + Astra (`gpt-6.3-astra`, fresh review run)
Repositories:
- `/home/xcreation/cos-agent` (`origin`: `git@github.com:Ali-Homsi/chief-of-staff.git`)
- `/home/xcreation/Repos/x-creation` (`origin`: `git@github.com:Ali-Homsi/x-creation.git`, surgical changes only for dashboard draft-ID badge and `quote_url`)

## 1. Objective

Close all 6 gaps independently identified by the DeepSeek and Astra plan-linkage reviews of commit `24a3a85483aab0701347f0560bcb6061ac6d01aa`, and add Ali's requested visual dashboard badge showing each Chief of Staff draft ID (e.g., `D49`, `D64`) on its Ideas card so Ali can match chat drafts directly against dashboard cards.

Keep Option B auto-push **paused** until the v3.1 implementation passes all tests, achieves a clean exit-0 live eval (with Gate B and Gate C proven on bad drafts AND all positive controls passing), and clears fresh DeepSeek + Astra re-reviews.

## 2. Scope of Changes

### Workstream 1: Receipt Provenance, Expanded Canonical Hash, and Unified Gate A (Fixes C1, H2, M1)

1. **Authenticate live reviewer receipts and block mock receipts in production (`rules/writer/gate_hash.py`, `state/post_gate_runner.py`, `cosctl.py`, `cos.py`):**
   - Explicitly tag mock/simulated receipts with `"simulated": true` (and `"execution_mode": "mock"`), whereas live `pi` DeepSeek runs write `"simulated": false` and `"execution_mode": "live"`.
   - Add HMAC-SHA256 receipt signing in `gate_hash.py` using a local runner secret key (e.g., `~/.config/cos-agent/gate-receipt.key`, auto-created `0600` if absent, strictly outside the git repo, with env override for offline tests). Live runs of `post_gate_runner.py` sign `gate_b.json` and `gate_c.json` (and Gate A writes `gate_a.json`) over `(draft_id, gate, draft_hash, verdict, execution_mode, simulated, reviewer_model, timestamp)`.
   - `gate_hash.verify()` MUST reject any receipt where `simulated` is not `false`, `execution_mode != "live"`, or the signature does not match (allow mock verification ONLY when a test explicitly passes `allow_simulated=True`; production `lint-ideas.py`, `cosctl.py`, and `cos.py` MUST NEVER pass `allow_simulated=True`).
   - Update unit tests in `evals/post-rules-v3/test_gates.py` to prove: (a) simulated/unsigned receipts are rejected by production `verify()` and `push_draft()`, and (b) valid live-signed receipts pass only for the exact `draft_hash` and `draft_id`.

2. **Expand `draft_hash` coverage (`rules/writer/gate_hash.py`, `cosctl.py`, `cos.py`):**
   - Compute canonical `draft_hash` over:
     `{text, image_text, image_path, image_sha256, format, dashboard_format, hook, quote_url, why, sources, source_excerpt}`.
   - Compute `image_sha256` from the actual bytes of `image_path` whenever `image_path` points to an existing file (empty string when no image). Swapping PNG bytes on disk, changing `why`, altering `sources`/`source_excerpt`, or changing `dashboard_format` after review now automatically invalidates all prior receipts.

3. **Unify all post modes onto v3 Gate A (`cosctl.py`, `rules/writer/lint-posts.py`, `rules/ideas/lint-ideas.py`):**
   - Eliminate the `post`-mode mechanical bypass: route `v2`, `legacy`, and `post` drafts in `cosctl.py gate` and `cosctl.py push` through v3 Gate A checks (including `OPENER_UNTESTED`, expanded spelled-number/claim checks, Ryan hook checks, and push-time Gate A re-verification before pushing).
   - Keep `cosctl.py --selfcheck` and `lint-posts.py` clean and passing.

### Workstream 2: Prove Gate B and Gate C on Real Failure Modes (Fixes H1, L2)

1. **Keep production short-circuiting untouched** (`state/post_gate_runner.py` still holds Gate B on Gate A fail, and holds Gate C on Gate B fail during normal `cosctl.py gate`).
2. **Add isolated diagnostic evaluation in `evals/post-rules-v3/run_eval.py`:**
   - During eval runs, record BOTH:
     - **Production pipeline verdict** (showing Gate A short-circuits `D64` through `D68` as intended), AND
     - **Diagnostic Gate B + Gate C pass** on `D64` through `D68` (with their real source context and declared Ryan hook numbers) so `report.md` proves live whether Gate B actually catches `RYAN_HOOK_MATCH` and copywriting failures on all 5 audit drafts.
   - Add 3 targeted Gate-A-clean negative fixtures to `evals/post-rules-v3/cases.json` (strictly synthetic/labeled eval fixtures that pass Gate A cleanly so they exercise Gate B and Gate C in the normal production flow too):
     - One fixture that passes Gate A yet violates `RYAN_HOOK_MATCH` (wrong opener mechanic for declared Ryan hook `#`).
     - One fixture that passes Gate A yet violates `NATURAL_CLOSER` / `ONE_POINT_CONCRETE_EXAMPLE`.
     - One fixture that passes Gate A + Gate B yet violates Gate C (`COLD_READ_CLARITY` or `NATURAL_HUMAN_TONE`).
   - Assert **every** code in `expected_codes` (never just `expected_codes[0]`).
   - Remove all hardcoded historical counts and static narrative strings in `evals/post-rules-v3/run_eval.py`; compute every count, pass rate, and summary line dynamically from actual run outputs.

### Workstream 3: Fix Reply/Clip Stub Loops, Restore `RULES.md` §19, Clean Up Bot Setups (Fixes M2, M3, DeepSeek #1 & #6)

1. **Break every redirect stub loop without bloating post drafting:**
   - Update `rules/INDEX.md`, `rules/RULES.md`, `rules/replies/REPLY-RULES.md`, `rules/cold-reply-search.md`, and `rules/bots/chief-of-staff/routines.md` so non-post workflows (Reply, Cold reply, Clip take) point directly to real, non-stub files (either `rules/archive/post-rules-v2/<file>` for legacy reply/clip sections or dedicated active reply references) with zero circular redirects.
   - Update the 5-line stubs (`rules/writer/voice-doc.md`, `rules/writer/stanley-copywriting-bible.md`, `rules/strategy/stanley-reach-hard-rules.md`) so they explicitly state: *"For posts, use `rules/writer/POST-ROUTER.md`. For replies/clips, read the archived copy at `rules/archive/post-rules-v2/<file>`."* (Zero loop back to `INDEX.md`!)
   - Verify active post-drafting token footprint remains well under 2,500 est tokens per stage.
2. **Restore `rules/RULES.md` §19:**
   - Restore the cold-reply standing approval paragraph removed in `24a3a854` so `rules/cold-reply-search.md:3` ("See RULES.md §19") remains valid and accurate.
3. **Clean up contradictory bot setup docs:**
   - Update `rules/bots/x-writer/setup.md` to match `POST-ROUTER.md` (body first, Ryan hook last, natural complete sentences, zero `..` spam, 3 to 5 angles instead of 5 full drafts) and update `rules/bots/chief-of-staff/routines.md` to reference `POST-ROUTER.md` and note that post auto-push is paused under manual review mode.

### Workstream 4: Close `quote_url` Bypass, Ban Hook #4, and Preserve `quote_url` to Dashboard (Fixes H3, DeepSeek #2 & #7)

1. **Tighten quote-post exemption (`rules/ideas/lint-ideas.py`, `rules/writer/gate_hash.py`):**
   - Exempt a card from Ryan hook `#` and `hooks_tested` ONLY when ALL of these hold:
     - `quote_url` matches a valid X/Twitter status URL (`^https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/[A-Za-z0-9_]{1,15}/status/\d{5,25}(?:[/?#].*)?$`), AND
     - the card is explicitly a quote-post (`format` in `{"quote", "quote-post"}` OR `why` starts with `Quote of @`).
   - Any ordinary post that merely attaches a URL (or non-status URL) MUST still declare a valid Ryan hook `#` and match line 1 against `hooks_tested`.
2. **Ban Ryan hook `#4` alongside `#31`:**
   - Reject hook `#4` (contains banned `"I'd"` framing) alongside `#31` in `lint-ideas.py` and `gate_hash.template()`, with unit test coverage.
3. **Pass `quote_url` to Gate B (`state/post_gate_runner.py`, `rules/writer/gate-b-editor.md`):**
   - Include `quote_url` in Gate B inputs and instruct Gate B to accept `RYAN_HOOK_MATCH: NA` ONLY when `quote_url` is a real X status URL and the quoted post genuinely supplies the opener frame.
4. **Preserve `quote_url` in dashboard delivery (`cos.py` + `/home/xcreation/Repos/x-creation/scripts/grok_import.py`):**
   - In `cos.py`, include `"quote_url": d["quote_url"]` on the outbound `grok.ideas.v1` item whenever `d.get("quote_url")` is a valid X status URL.
   - In `/home/xcreation/Repos/x-creation/scripts/grok_import.py`, accept optional validated `quote_url` on `grok.ideas.v1` items and persist it into `post_ideas.quote_ref` on both `_ideas()` and `_idea_in_place()`.

### Workstream 5: Enforce `MANUAL_REVIEW_MODE`, Expand `vague-claims.py`, and Update `state/memory.md` (Fixes H4, H5, DeepSeek #8 & #9)

1. **Make `MANUAL_REVIEW_MODE` actually enforce the pause (`cosctl.py`, `cos.py`):**
   - While `MANUAL_REVIEW_MODE = True`, `cosctl.py push <D#>` MUST refuse to push unless `--approved-by-ali` is explicitly passed on the CLI (and `cos.push_draft(did, approved_by_ali=False)` refuses unless `approved_by_ali=True`).
   - Clear error message: `"Refused: MANUAL_REVIEW_MODE is active (Option B auto-push paused). Get Ali's chat approval and run cosctl.py push <D#> --approved-by-ali."`
   - Add unit test verifying default `push` is blocked while `MANUAL_REVIEW_MODE=True` and `--approved-by-ali` succeeds when valid live receipts match.
2. **Expand `rules/writer/vague-claims.py` coverage:**
   - Detect unbacked comparative/multiplier claims (`"twice as fast"`, `"half the time"`, `"3x faster"`, `"ten times faster"`, etc.) and spelled-out count+result claims (`"five subscribers"`, `"ten installs"`, `"two more customers"`, `"twenty users"`, etc.) unless backed in `facts`/`sources`.
   - Pair backed-number matching with unit/metric context checks where present so an unrelated count (e.g., `5 followers`) cannot trivially back `five minutes`. Add unit tests for true catches and safe everyday prose (`"one thing"`, `"first line"`).
3. **Update `state/memory.md` and `voice-examples.md` provenance:**
   - Update `state/memory.md`: mark Option B morning auto-push paused under manual review mode and add the Dec 18 Post-Writing Rules v3/v3.1 changelog entry (recording baseline SHA `e6a8ac15`, v3 SHA `24a3a854`, and v3.1 changes per `RULES.md:133`).
   - Add a brief tracked provenance note (date + tweet/card ID + verification summary) directly in `rules/writer/voice-examples.md` so a clean clone can verify provenance without needing gitignored `state/redraft-log.jsonl`.

### Workstream 6: Resolve `D49` False Positive and Positive Controls (Fixes M4, DeepSeek #4)

1. **Calibrate Gate C (`rules/writer/gate-c-reader.md`):**
   - Clarify `NATURAL_HUMAN_TONE` so it explicitly **FAILS** AI hype, vague corporate buzzwords, salesy exclamation/filler, and robotic lecture cadence, while **PASSING** crisp, plain-English builder utility openers (e.g., `"How to make X run faster without Y:"`) when the body gives a concrete, copyable setup with zero hype.
2. **Keep `D49` honest and backed:**
   - Add the verified source backing for `"twice as fast"` (from `@bot 2132945446033133958`, already present in `D49`'s `source_excerpt`) into `D49`'s `facts` so upgraded Gate A validates it cleanly.
   - Replace `D23`'s reconstructed body-line `hooks_tested` with either a genuine process-complete positive winner from `state/drafts.json` or clearly documented genuine candidate hooks so all positive controls honestly exercise the full v3 pipeline.
3. **Run live `python3 evals/post-rules-v3/run_eval.py` until exit 0:**
   - All 5 audit drafts (`D64` through `D68`) + historical rejects caught by Gate A in production AND diagnosed live by Gate B (proving `RYAN_HOOK_MATCH` catches!) + Gate C.
   - All 3 Gate-A-clean synthetic negative fixtures caught at Gate B / Gate C as expected.
   - All positive controls (`D49`, `D50`, plus third clean control) PASS Gate A, Gate B, and Gate C cleanly (100% positive pass rate, exit 0).

### Workstream 7: Dashboard Visual Draft-ID Badge (Requested by Ali)

Goal: When any Chief of Staff draft (e.g., `D49`, `D64`) is pushed to the dashboard Ideas queue, Ali sees the exact draft ID (`D49`, `D64`) visually on the card inside the dashboard so he can compare chat drafts directly against dashboard cards.

1. **In `/home/xcreation/cos-agent/cos.py`:**
   - Change outbound item `id` in `_push_draft_locked()` from `f"vpscos-{uuid.uuid4().hex[:12]}"` to `f"vpscos-{d['id']}-{uuid.uuid4().hex[:8]}"` (e.g., `vpscos-D49-a1b2c3d4`).
   - Also pass `"draft_id": d["id"]` in the `grok.ideas.v1` item payload (and preserve `quote_url` from Workstream 4).
   - Ensure `replaces_idea_id` redraft pushes also carry the new `draft_id` (e.g., `D71`) so an updated card reflects the latest chat draft number.
2. **In `/home/xcreation/Repos/x-creation/scripts/grok_import.py`:**
   - Verify `ITEM_ID_RE` / envelope validation accepts `vpscos-D49-<8hex>` AND optional `draft_id` (`^D\d{1,6}$`) and `quote_url`.
   - On `_ideas()`, store `it["id"]` in `grok_item` (already done, now containing `D49`) and store `quote_url` in `quote_ref` when provided.
   - On `_idea_in_place()`, if the redraft sends `draft_id` (or an `id` carrying `vpscos-D\d+-`), update `grok_item` safely (only if no collision / dedup break) or store the latest `D#` cleanly so the dashboard badge updates to the new draft ID on redrafts too!
   - Run `grok_import.py` / `grok_drop.py` selfchecks and add a unit test verifying `vpscos-D49-<hex>` and `quote_url` import cleanly.
3. **In `/home/xcreation/Repos/x-creation/web/`:**
   - `web/lib/queries.ts` (and wherever `PostIdea` is typed): select `pi.grok_item` in `openIdeas()` and any other idea queries used by Ideas/Scheduled/Posted views, and add a helper `extractDraftId(grokItem)` matching `/^vpscos-(D\d+)(?:-|$)/i` (returning e.g. `"D49"` or `null`).
   - `web/components/IdeaCard.tsx`: render a clear, high-contrast monospace badge chip right at the start of the card's top chip bar (and inside the dismissed/posted status bars when present):
     `<span className="chip font-mono font-bold" data-testid="idea-draft-id" title="Chief of Staff draft ID">{idea.draft_id}</span>`
     so Ali immediately sees **`D49`** / **`D64`** on every Chief of Staff card without altering non-CoS cards.
   - Verify TypeScript typecheck (`npx tsc --noEmit`) and production build (`npm run build` or equivalent in `/home/xcreation/Repos/x-creation/web`), and restart the `xcreation` `next-server` cleanly ONLY if safe and verifiable (confirm live HTTP 200 after restart).
   - **Git hygiene in `/home/xcreation/Repos/x-creation`:** Stage ONLY our exact edited files (NEVER stage untracked `docs/briefs/` or `typescript`), commit cleanly, and push if remote permits (report commit SHA and branch).

### Workstream 8: Final Verification, Commit, and Push

1. Run all offline tests, selfchecks, unit tests, and the live `python3 evals/post-rules-v3/run_eval.py` (must exit 0).
2. Run credential/secret scan and punctuation scan (zero em dashes, en dashes, or prose double-hyphens in all added/modified files).
3. Update `evals/post-rules-v3/report.md` and `evals/post-rules-v3/inventory.md` with exact live results, dynamic metrics, and touched files.
4. Commit and push `/home/xcreation/cos-agent` to `origin main` (`Ali-Homsi/chief-of-staff`) and report exact commit SHAs for both repos.

## 3. Verification Checklist (Used by DeepSeek + Astra Re-Review)

- [ ] **Receipt provenance & hash coverage:** Simulated/unsigned receipts rejected in production; canonical `draft_hash` covers `text`, `image_text`, `image_path`, `image_sha256`, `format`, `dashboard_format`, `hook`, `quote_url`, `why`, `sources`, `source_excerpt`; all post modes (`v2`, `legacy`, `post`) unified onto v3 Gate A.
- [ ] **Live Gate B & Gate C negative proof:** `evals/post-rules-v3/report.md` shows BOTH production short-circuiting AND diagnostic Gate B/C catches on `D64` through `D68` (including `RYAN_HOOK_MATCH`) plus 3 Gate-A-clean negative fixtures caught at Gate B/C; all `expected_codes` asserted dynamically; zero hardcoded report counts.
- [ ] **Clean green live eval:** `python3 evals/post-rules-v3/run_eval.py` exits 0 with 100% negative catch rate AND 100% positive pass rate (including `D49` calibrated cleanly).
- [ ] **Zero broken non-post links or contradictions:** Reply/clip stub loops eliminated; `RULES.md` §19 restored; `rules/bots/x-writer/setup.md` and `routines.md` aligned; active post drafting stays <= 2,500 est tokens per stage.
- [ ] **Quote-post & hook #4 hardening:** Only genuine X status quote-posts exempt from Ryan hook/`hooks_tested`; hook `#4` banned alongside `#31`; `quote_url` passed to Gate B and preserved into `post_ideas.quote_ref`.
- [ ] **Enforced manual review & expanded claim detection:** `cosctl.py push` refuses without `--approved-by-ali` while `MANUAL_REVIEW_MODE = True`; `state/memory.md` updated; `vague-claims.py` catches `"twice as fast"`, `"five subscribers"`, `"ten installs"` with unit-aware backing.
- [ ] **Dashboard Draft-ID Badge:** `cos.py` encodes `D#` in `id` (`vpscos-D49-<hex>`) + `draft_id`; `grok_import.py` preserves it on new pushes and redrafts; `IdeaCard.tsx` displays `D#` visibly (`data-testid="idea-draft-id"`); `x-creation` typecheck/build/tests pass.
- [ ] **Git pushed cleanly:** Clean commits pushed to `origin main` in `/home/xcreation/cos-agent` (and clean scoped commit in `/home/xcreation/Repos/x-creation`) with zero secrets and zero forbidden punctuation.
