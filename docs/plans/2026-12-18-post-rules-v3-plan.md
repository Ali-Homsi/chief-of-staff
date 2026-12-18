# Post-Writing Rules v3 Implementation Plan

Date: 2026-12-18 (Asia/Damascus)
Owner: Chief of Staff Plan (Gemini 4 Neon)
Implementer: Astra (`gpt-6.3-astra`)
Reviewers: DeepSeek (`deepseek-v4.1-flash`) + Astra (`gpt-6.3-astra`, fresh review run)
Repository: `/home/xcreation/cos-agent` (`origin`: `git@github.com:Ali-Homsi/chief-of-staff.git`)

## 1. Problem Statement and Goals

Our post-writing rules grew to 17 overlapping files (~2,574 lines / ~100,313 tokens) with 5 active contradictions, self-attested judge fields, and weak deterministic checks. As a result, drafts `D64` through `D68` passed `cosctl.py gate` despite mismatched Ryan hooks, an unbacked "five minutes" claim, a stale `weakest_line` from an earlier revision (`D64`), a final hook absent from `hooks_tested` (`D67`), and weak copywriting.

This plan restructures post-writing rules and enforcement around five concrete goals:
1. Shrink active writer context from ~100k tokens (17 files) to under ~2,500 tokens per stage via a 1-page Decision Tree Router and hard archival of overlapping prose docs.
2. Eliminate all 5 active rule contradictions with one Single Source of Truth.
3. Enforce a 3-gate sequential pipeline (Gate A Python + Gate B Rules/Hook/Source Editor + Gate C Blind Cold Reader) bound to a canonical `draft_hash` so writer self-certification and post-review edits cannot slip through.
4. Prove the new system works on a permanent regression eval suite (`D64` through `D68` + 3 to 5 verified strong posts) before re-enabling auto-push.
5. Enforce a standing Git version-control discipline: commit and push all code and rules changes to `origin` (`Ali-Homsi/chief-of-staff`) with secret-safety checks so every change is tracked and reversible.

## 2. Standing Decisions Locked by Ali (2026-12-18)

- **Approval mode:** Manual review in chat is active by default until the new Gate A/B/C pipeline passes the `D64` through `D68` eval suite and Ali explicitly approves re-enabling Option B auto-push.
- **Hook order (settled via Ryan `@ryangrowthh` `2132853192862085289`):** Body first, Ryan hook last (generate 5 to 10 candidate hooks after the body/core substance is solid, then pick the strongest).
- **Exploration method:** 3 to 5 distinct short angles (at least 2 unusual) before drafting the body, plus 5 to 10 hook candidates (10 for articles/pillars), replacing legacy 5-full-draft stub theater on idea cards.
- **Authorship hygiene (`rules/RULES.md` section 5):** `voice-examples.md` may ONLY contain verified self-written Ali posts/replies or verified substantive Ali additions from primary records. Never treat unchanged AI approvals, generated redrafts, cosmetic edits, or uncertain authorship as Ali's voice.
- **GitHub tracking:** All rules and code changes in `/home/xcreation/cos-agent` must be committed and pushed to `origin` (`git@github.com:Ali-Homsi/chief-of-staff.git`) after checking that no secrets, API keys, cookies, or private credentials are staged.
- **Zero X writes:** Strictly read-only on X during implementation and evaluation. Zero Grok Bot calls needed unless strictly required (use local cache/exports first).
- **Formatting ban:** Zero em dashes, zero en dashes, and zero prose double-hyphens in any rule file, draft, or report.

## 3. Step-by-Step Implementation Plan

### Step 0: Git Safety Baseline Snapshot (Before Any Edits)

1. Inspect `git status`, `.gitignore`, and the existing uncommitted working tree in `/home/xcreation/cos-agent`.
2. Ensure `.gitignore` protects sensitive files (`.env*`, `*secret*`, `*cookie*`, `*token*`, `*.key`, `*.pem`, runtime lock/cache files as appropriate).
3. Stage and commit the pre-existing safe working-tree changes as a clean baseline snapshot commit (e.g., `chore: snapshot pre-v3 rules and tooling baseline`) and push to `origin main`.
   - If any untracked/modified file contains secrets or ephemeral junk, exclude/gitignore it and report it explicitly.
   - Verify `git push origin main` succeeds and record the baseline commit SHA so we have an exact rollback point.
4. Add a concise standing rule to `rules/RULES.md` (and `rules/writer/POST-ROUTER.md`): every change to rules or scripts in `/home/xcreation/cos-agent` must be committed with a clear message and pushed to `origin main` after verifying no secrets are staged.

### Step 1: Slimmed Decision Tree and Single Source of Truth

Create the clean v3 active writing rules under `rules/writer/`:

1. **`rules/writer/POST-ROUTER.md` (~50 to 75 lines, always loaded first for post drafting):**
   - A clear 1-page Decision Tree routing every post idea to exactly one format leaf:
     - `original-text`: standalone text post (no graphic, not a quote, not a thread) -> load `rules/writer/formats/original-text.md`
     - `graphic-sheet`: post with copyable visual/sheet/blueprint -> load `rules/writer/formats/graphic-sheet.md`
     - `quote-post`: commentary quoting another post (`quote_url` required) -> load `rules/writer/formats/quote-post.md`
     - `thread`: multi-part post separated by `---` -> load `rules/writer/formats/thread.md`
   - Resolves all 5 prior contradictions explicitly in one short "Core Laws" table:
     1. **Order:** Angle (3 to 5 options, at least 2 unusual) -> Body first -> Ryan hook last (5 to 10 candidates from `rules/hooks/ryan-50-hooks.md`, loaded ONLY at the hook step; N/A for pure `quote-post`).
     2. **Voice:** Clear, complete spoken English sentences with natural capitalization (`I`, `T3`, `Grok Bot`). Zero `..` spam, zero em/en dashes, zero AI slop frames, zero `"I'd <verb>"`.
     3. **Numbers & Claims:** Every digit and every spelled-out time/effort/growth claim must be backed in `facts`/`sources`. Never invent numbers or stories.
     4. **Value & Attribution:** Must add genuine new value beyond the source (zero-value recap kill). Credit creators naturally when quoting/referencing or on sheet footers; keep URLs out of public post text. Public-shareable setups only (zero private CoS plumbing/workarounds).
     5. **Approval & Git:** Manual review in chat is ACTIVE (Option B auto-push paused until Ali lifts it after eval passes). Every rule/code update commits and pushes to `origin main`.
   - Explicit staged execution order:
     1. Route via Decision Tree -> load ONLY `POST-ROUTER.md` + `VOICE-AND-COPY.md` + 1 format leaf + `voice-examples.md` + active `corrections.md`.
     2. Draft angles and body.
     3. Load `rules/hooks/ryan-50-hooks.md` -> write 5 to 10 candidate hooks -> pick the strongest and place it verbatim as line 1.
     4. Run Gate A -> Gate B -> Gate C via `cosctl.py gate <id>`.

2. **`rules/writer/VOICE-AND-COPY.md` (~60 to 90 lines):**
   - Distilled, checkable copywriting laws combining Stanley's non-redundant craft rules and Ali's hard bans:
     - One clear `point` + named `audience` + named `forward_test` friend-kind before writing.
     - Back every claim with a concrete example, runnable prompt, or verified fact, or cut it.
     - Plain-fact or clean natural closer (never a tacked-on moral lesson, never spammy engagement solicitation like "bookmark this" / "drop a comment").
     - Cold-read clarity: every sentence must make immediate sense to a builder seeing it cold (no unexplained insider shorthand).
     - Complete 12 AI tells summary (pointed to deterministic enforcement in Gate A, not bloated prose).
   - Points to `rules/writer/voice-examples.md` and `rules/writer/corrections.md`.

3. **Four compact format leaves under `rules/writer/formats/` (~25 to 40 lines each):**
   - `rules/writer/formats/original-text.md`
   - `rules/writer/formats/graphic-sheet.md` (references `rules/images/sheet-design-spec.md` and `state/sheet_renderer.py`, forbids duplicating post text on the graphic)
   - `rules/writer/formats/quote-post.md` (requires `quote_url`, forbids summarizing the quoted tweet, requires clear original angle, clarifies Ryan hook `#` is optional/N/A when the quoted tweet is the opener frame)
   - `rules/writer/formats/thread.md` (requires `---` separators, 1 distinct item per post, strong fold on post 1)

4. **Hard Archival of Overlapping Legacy Prose Docs:**
   - Move overlapping/contradictory post-writing prose files into `rules/archive/post-rules-v2/` (with a short `README.md` explaining they are archived reference only and superseded by `rules/writer/POST-ROUTER.md`):
     - Legacy full prose versions of `WRITER-RULES.md`, `IDEA-RULES.md`, `HOOK-RULES.md`, `ideation-playbook.md`, `stanley-copywriting-bible.md`, `voice-doc.md`, `ryan-greg-context.md`, `stanley-reach-hard-rules.md`, `hook-bank.md`.
   - **Backward-compatibility stubs (10 to 15 lines max each):** If existing scripts, cron prompts, or `rules/INDEX.md` reference `WRITER-RULES.md`, `IDEA-RULES.md`, `HOOK-RULES.md`, `ideation-playbook.md`, or `voice-doc.md`, either update those references cleanly OR leave a tiny 5-line redirect stub pointing straight to `rules/writer/POST-ROUTER.md` and `rules/writer/VOICE-AND-COPY.md` so nothing breaks while eliminating all ~100k tokens of duplicate prose!
   - Keep `rules/ideas/learned-ideas.md` and `rules/ideas/swipe-file.md` strictly as reference/analytics logs (NEVER loaded into drafting prompts).
   - Keep all executable Python linters in place (`rules/ideas/lint-ideas.py`, `rules/writer/lint-posts.py`, `rules/writer/vague-claims.py`, `rules/writer/copybible.py`, `rules/writer/anti-gaming.py`, `rules/reply-bot/lint-drafts.py`, `rules/images/lint-images.py`) and ensure zero broken imports.
   - Update `rules/INDEX.md` and `rules/RULES.md` to reflect the v3 structure and manual-review-first status.

### Step 2: Three Separated Learning Collections

1. **`rules/writer/voice-examples.md` (Active Writer Input, Compact):**
   - Strictly obey `rules/RULES.md` section 5 ("Ali's writing only").
   - Populate ONLY with 3 to 5 verified self-written Ali posts/replies or verified substantive Ali additions confirmed from primary dashboard exports / repo records (include tweet ID / source record and why it is verified). If fewer than 3 verified whole-post self-written examples exist locally, include only what is genuinely verified and explicitly leave slots open for Ali to add more, rather than faking or using unchanged AI approvals.

2. **`rules/writer/corrections.md` (Active Writer Input, Capped):**
   - Structured `{date, card_or_source, rejected_excerpt, ali_feedback, fixed_or_rule}` log seeded with real, verified rejections from Ali (including the Dec 18 `D64` through `D68` audit findings and recent explicit chat feedback like removing generated-looking PR-tracking / vague paragraphs).
   - Maintain a top `## Active Rules (Max 8)` section loaded during drafting; older entries live below in `## Archive` or separate history so the active section stays tiny.

3. **`evals/post-rules-v3/cases.json` (Eval-Only, NEVER Loaded During Drafting):**
   - Permanent regression test suite containing:
     - **Negative cases (must FAIL):**
       - `D64`, `D65`, `D66`, `D67`, `D68` captured verbatim from `state/drafts.json` / `state/drafts-dec18/` (preserving their exact final text, `image_text`, `hook`, `hooks_tested`, `facts`, `sources`, `why`, and stale/flawed `blind_judge` data), annotated with expected failure codes (e.g., stale judge quote on `D64`, unbacked `"five minutes"` claim on `D65`, hook mismatch vs Ryan templates on `D64` through `D68`, final line 1 absent from `hooks_tested` on `D67`, copywriting/voice issues).
       - 2 to 3 additional historical rejected drafts from local `state/` or dashboard export if available with clear rejection reasons.
     - **Positive cases (must PASS):**
       - 3 to 5 strong real posts from Ali's primary records (`grok_export` / `state/drafts.json` / posted winners), clearly labeled `authorship: "self_written"` vs `"approved_posted"`, with full fields (`text`, `format`, `hook` or `quote-post`, `hooks_tested`, `facts`, `sources`) so we prove the new gates do not falsely block genuinely good posts.

### Step 3: 3-Gate Zero-Mercy Enforcement Pipeline

#### Shared Canonical Hash (`draft_hash`)
Implement a single shared helper (e.g., in `rules/writer/gate_hash.py` imported by `lint-ideas.py`, `cosctl.py`, and the Gate B/C runner):
- Computes `sha256` over canonical JSON of `{text, image_text, format, hook, quote_url}` (using consistent UTF-8 and trimmed line-ending normalization).
- Every gate receipt (`state/gate/<id>.ok`, `state/gate/<id>.gate_a.json`, `state/gate/<id>.gate_b.json`, `state/gate/<id>.gate_c.json`) stores `draft_hash`.
- Any edit to `text`, `image_text`, `format`, `hook`, or `quote_url` changes `draft_hash` and immediately invalidates all prior receipts.

#### Gate A: Deterministic Mechanical Checks (0-Token Python)
Upgrade `rules/writer/vague-claims.py` and `rules/ideas/lint-ideas.py`:
1. **Spelled-out numbers and unbacked time/effort/result claims:**
   - Extend `vague-claims.py` (and `lint-ideas.py` number backing) to catch spelled-out numbers paired with time, speed, effort, or result units (e.g., `"five minutes"`, `"ten minutes"`, `"two hours"`, `"three days"`, `"a week"`, `"thirty seconds"`, `"hundred"`, `"thousand"`) unless backed in `facts`/`sources`.
   - Keep false positives low on idiomatic non-claim phrases (add explicit unit tests for both true positives like `"in five minutes"` / `"took a week"` and safe prose like `"one thing"` / `"first line"`).
2. **Final opener must exist in `hooks_tested`:**
   - For every card requiring `hooks_tested`, normalize line 1 of `text` (strip leading/trailing whitespace, collapse internal spaces, normalize curly quotes/apostrophes) and verify it matches one of the entries in `hooks_tested`. (Eliminates the `D67` bypass.)
3. **Ryan hook validation (`hook` field):**
   - For non-quote posts, require `hook` in `1..50` excluding banned `#31` and banned `"I'd"` / `"how cooked"` frames.
   - Reject bare colon stat-list teasers on line 1 (e.g., `"a 20x. b 0.7x."`).
   - Load exact Ryan hook template text by number from `rules/hooks/ryan-50-hooks.md` via a clean helper so Gate B always receives the exact template wording.
4. **No writer self-certification & strict receipt verification:**
   - `lint-ideas.py` supports `--gate-a-only` (mechanical checks only, writing `state/gate/<id>.gate_a.json` with `draft_hash`) AND full gate verification mode requiring valid external receipts `state/gate/<id>.gate_b.json` and `state/gate/<id>.gate_c.json` whose `draft_hash` matches the exact draft, whose `verdict == "PASS"`, and whose quoted `weakest_line` / evidence lines actually appear verbatim in `text` or `image_text`!
   - Reject any draft where a reviewer receipt has a mismatched `draft_hash`, missing verbatim quote, or `verdict != "PASS"`.
   - `cosctl.py push` refuses to push unless `state/gate/<id>.ok`, `gate_a.json`, `gate_b.json`, and `gate_c.json` all exist, match the exact current `draft_hash`, and pass.
   - Preserve backward-compatible `--selfcheck` and add comprehensive unit tests covering every new Gate A rule.

#### Gate B: Independent Compliance Editor (Binary PASS/FAIL)
1. Prompt file: `rules/writer/gate-b-editor.md` (concise, strict JSON output schema).
2. Inputs passed ONLY to an independent reviewer runner (`state/post_gate_runner.py`, invoked by `cosctl.py gate <id>` or directly):
   - Draft `text`, `image_text`, `format`, `why`, `sources` / source excerpt
   - Declared `hook` number AND the exact matching template line from `rules/hooks/ryan-50-hooks.md`
   - `rules/writer/VOICE-AND-COPY.md`, `rules/writer/voice-examples.md`, and active section of `rules/writer/corrections.md`
3. Seven strict binary `PASS`/`FAIL` checks (each requires `status: "PASS" | "FAIL" | "NA"` and `evidence`: verbatim quote from draft or explicit reason):
   - `RYAN_HOOK_MATCH` (`NA` allowed ONLY for `quote-post` without a Ryan hook): Does line 1 genuinely execute Ryan hook `#N`'s mechanic (not merely claim the number in metadata)?
   - `HOOK_PAYOFF`: Does the body pay off the exact promise/curiosity gap opened by line 1?
   - `ONE_POINT_CONCRETE_EXAMPLE`: Is there one clear central point backed by a concrete example, prompt, or usable setup?
   - `ORIGINAL_VALUE_ADD`: Does the draft add genuine new value beyond summarizing or paraphrasing the source?
   - `VOICE_AND_CORRECTIONS`: Does it sound like natural spoken English aligned with `VOICE-AND-COPY.md`, `voice-examples.md`, and active `corrections.md` (zero AI-lecture tone)?
   - `NATURAL_CLOSER`: Does it end on a plain fact, clean concrete takeaway, or natural question (zero tacked-on moral lesson or engagement bait)?
   - `PUBLIC_SAFE`: Safe to post publicly with zero internal Chief-of-Staff plumbing, private workarounds, or private goals?
4. **Hard rule:** `verdict` is `"PASS"` ONLY if zero checks are `"FAIL"`. Runner writes `state/gate/<id>.gate_b.json` with `draft_hash`, `reviewer_model`, `timestamp`, `checks`, `failed_checks`, and `verdict`. If Gate B fails, **stop immediately** and do NOT run Gate C.

#### Gate C: Independent Blind Cold Reader (1-Pass Sanity Check)
1. Runs ONLY after Gate A AND Gate B both pass for the current `draft_hash`.
2. Prompt file: `rules/writer/gate-c-reader.md`.
3. Inputs: ONLY the finished `text` and `image_text` (zero hook number, zero source, zero author notes, zero `why`).
4. Three strict binary `PASS`/`FAIL` checks + mandatory verbatim `weakest_line`:
   - `COLD_READ_CLARITY`: Does every sentence make immediate sense on first read to someone with zero prior context?
   - `SCROLL_STOP_PULL`: Is the opening sharp enough that a builder would stop scrolling rather than skim past?
   - `NATURAL_HUMAN_TONE`: Does it read like a real builder talking rather than templated AI copy?
   - `weakest_line`: exact verbatim substring from `text` or `image_text` (verified programmatically by `post_gate_runner.py` and `lint-ideas.py`; fails if not found verbatim!).
5. Runner writes `state/gate/<id>.gate_c.json` bound to `draft_hash`. `cosctl.py gate <id>` writes `state/gate/<id>.ok` ONLY when Gate A, Gate B, and Gate C all pass on the identical `draft_hash`.

#### Reviewer Runner Execution Details (`state/post_gate_runner.py`)
- Must be runnable from CLI (`python3 state/post_gate_runner.py --draft <path> --gate-dir state/gate`) and callable from `cosctl.py gate <id>`.
- Check what non-interactive local LLM runner/CLI is configured on the VPS (e.g., `pi` DeepSeek / OpenRouter / configured API / local bridge) so Gate B and Gate C execute genuinely fresh, independent reviewer invocations (never inheriting writer chat history, and never auto-assigning Neon per `RULES.md` section 18).
- Support a deterministic `--dry-run` / mock-reviewer mode for fast unit tests alongside real live reviewer execution for the `D64` through `D68` regression eval.
- **Manual review mode enforcement:** Add/verify a clean gate flag or status in `cosctl.py` / `rules/writer/POST-ROUTER.md` noting that morning/manual idea runs hold for Ali's chat approval before dashboard push while `MANUAL_REVIEW_MODE` is active (while still allowing explicit `cosctl.py push <D#>` when Ali approves a card).

### Step 4: Run the Regression Eval Suite and Measure Before vs After

1. Implement `evals/post-rules-v3/run_eval.py` that runs Gate A, Gate B, and Gate C against every case in `evals/post-rules-v3/cases.json`.
2. Run the full real eval against:
   - Negative cases: `D64`, `D65`, `D66`, `D67`, `D68` (+ any historical rejected cases).
   - Positive cases: 3 to 5 verified strong Ali posts/winners.
3. Measure and record in `evals/post-rules-v3/report.md`:
   - Exact per-case results (Gate A fails, Gate B per-check PASS/FAIL with evidence, Gate C PASS/FAIL + verbatim `weakest_line`).
   - Exact failure catch rate on `D64` through `D68` (target: 5/5 caught with accurate root causes).
   - False-positive check on the positive cases (target: all positive cases pass, or any failure explicitly diagnosed).
   - Active drafting context size before vs after (file count, line count, word count, estimated tokens per stage).
   - All Python selfchecks and unit tests passing (`lint-ideas.py --selfcheck`, `cosctl.py --selfcheck` or existing test suite, `vague-claims.py` tests, `post_gate_runner.py` tests).

### Step 5: Clean Commit and Push to GitHub (`origin main`)

1. Run `git status` and review `git diff` to verify zero secrets, zero credentials, zero broken links, and zero em/en dashes or prose double-hyphens.
2. Commit the implementation cleanly in logical commit(s) (including this plan, v3 rules, archived legacy docs, Gate A/B/C code, and `evals/post-rules-v3/report.md`).
3. Push to `origin main` (`git@github.com:Ali-Homsi/chief-of-staff.git`).
4. Report exact commit SHAs, changed file inventory, test results, and the `D64` through `D68` before/after eval table.

## 4. Verification Checklist (Used by DeepSeek + Astra Reviewers)

Every item below will be independently verified by both reviewers against this plan:
- [ ] **Git Safety & Push:** Baseline snapshot committed & pushed first; v3 implementation committed & pushed to `origin main`; zero secrets/tokens staged; standing GitHub push rule recorded in `rules/RULES.md` and `rules/writer/POST-ROUTER.md`.
- [ ] **Manual Review Pause:** Option B auto-push paused cleanly in rules/config until Ali re-enables it, without breaking explicit `cosctl.py push <id>` after approval.
- [ ] **Context Reduction & Contradiction Elimination:** Active writer stack <= 2,500 est tokens per stage; 1-page `POST-ROUTER.md` decision tree routes to 4 format leaves; all 5 contradictions resolved cleanly; overlapping legacy prose docs archived (no duplicate competing active prompts).
- [ ] **Authorship Purity (`RULES.md` section 5):** `voice-examples.md` contains ONLY verified self-written Ali material; `corrections.md` capped; `evals/post-rules-v3/cases.json` strictly excluded from writer prompts.
- [ ] **Gate A Hardening:** Spelled-out unbacked numbers/time claims caught (`"five minutes"`, `"ten minutes"`, etc.); line 1 required to match an entry in `hooks_tested`; banned Ryan hooks/teasers rejected; `draft_hash` binds all receipts and invalidates on any edit; writer cannot self-certify Gate B/C inside draft JSON.
- [ ] **Gate B & Gate C Integrity:** Independent fresh reviewer runner (`state/post_gate_runner.py`); Gate B sees exact Ryan hook template + source and enforces 7 binary PASS/FAIL checks; Gate C runs ONLY after A + B pass, sees ONLY raw finished post + image text, enforces 3 binary checks + verbatim `weakest_line` verified in code.
- [ ] **Proven Eval Results:** `evals/post-rules-v3/report.md` shows live Gate A/B/C results proving `D64` through `D68` are caught for their real violations while verified positive cases pass cleanly, plus all unit tests/selfchecks exit 0.
