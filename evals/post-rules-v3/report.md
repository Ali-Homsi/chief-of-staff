# Live post regression

Caught 5/5 audit cases. Positive passes 2/3. Unexpected outcomes 1.

The first completed run caught all five negatives. D23 and D49 failed the editor because source excerpts were missing. D49 also lacked visible support for the speed claim. D50 passed. The table uses a fresh run with source excerpts from local records for all controls. Public copy and thresholds stayed fixed.

Held means the prior gate stopped evaluation. Audit targets are historical diagnoses, never observed reviewer verdicts. Posted controls use saved card copy matched to dashboard events in learned-ideas.md. Delivery metadata is excluded. No claim of personal authorship.

| Card | Before | Expected | A | B | C | Result |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| D64 | PASS per audit | FAIL | FAIL | Held | Held | FAIL |
| D65 | PASS per audit | FAIL | FAIL | Held | Held | FAIL |
| D66 | PASS per audit | FAIL | FAIL | Held | Held | FAIL |
| D67 | PASS per audit | FAIL | FAIL | Held | Held | FAIL |
| D68 | PASS per audit | FAIL | FAIL | Held | Held | FAIL |
| D18 | Rejected | FAIL | FAIL | Held | Held | FAIL |
| D20 | Rejected | FAIL | FAIL | Held | Held | FAIL |
| D23 | Posted | PASS | PASS | PASS | PASS | PASS |
| D49 | Posted | PASS | PASS | PASS | FAIL | FAIL |
| D50 | Posted | PASS | PASS | PASS | PASS | PASS |

## Context

Rule text only, rounded up at four characters per token. Excludes variable copy and source data. The comparison set uses the nine retired files plus the eight references listed in run_eval.py. The original plan estimated 100,313 tokens.

| Stage | Files | Lines | Words | Est. tokens |
| :--- | ---: | ---: | ---: | ---: |
| Legacy comparison | 17 | 2663 | 58367 | 100893 |
| graphic-sheet | 5 | 166 | 1158 | 1808 |
| original-text | 5 | 166 | 1157 | 1793 |
| quote-post | 5 | 166 | 1173 | 1815 |
| thread | 5 | 166 | 1170 | 1804 |
| Hook | 1 | 72 | 740 | 1085 |
| Editor | 4 | 95 | 743 | 1174 |
| Reader | 1 | 5 | 94 | 156 |

## D64

state/drafts.json D64


Hash 14441137a062817c83d8db36f7a34c457c1edc05c2400d21a0480c6375cf80b2
Opening Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now. We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.
Template 3. I'll be honest: I thought [belief]. I was wrong.
Audit targets STALE_JUDGE, RYAN_HOOK_MATCH
* FAIL D64: STALE_JUDGE: blind_judge.weakest_line is not verbatim

## D65

state/drafts.json D65


Hash 997304d0dc9679a2eb873d9182b48c44d5a908a589fc76e26ac492193512f7c5
Opening Coding agents changed the oldest rule in software, but only if you have tests.
Template 12. ★ The fastest way to [goal] is [counterintuitive action].
Audit targets five minutes, RYAN_HOOK_MATCH
* FAIL D65: unbacked spelled claim 'twenty years' needs facts/sources
* FAIL D65: unbacked spelled claim 'a week' needs facts/sources
* FAIL D65: unbacked spelled claim 'five minutes' needs facts/sources

## D66

state/drafts.json D66


Hash d6cbbdcbf9383200810c58a690548979454078f8ef7fb2371f3eef9a8d178124
Opening Auto-compacting a long coding-agent session still leaves the model loopy. It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.
Template 10. Stop [common behavior]. Start [better one].
Audit targets ten minutes, RYAN_HOOK_MATCH
* FAIL D66: unbacked spelled claim 'ten minutes' needs facts/sources

## D67

state/drafts.json D67


Hash fc3517f8b0d12fbba43a1ffa1f7fa22f635d8b72f6c8eaf3475b7c56cda0c2ef
Opening If your AI research bot pings you every single morning, it is training you to ignore it.
Template 8. Unpopular opinion: [claim against consensus]. [1-3 lines why.]
Audit targets OPENER_UNTESTED, RYAN_HOOK_MATCH
* FAIL D67: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D67: unbacked spelled claim 'a week' needs facts/sources

## D68

state/drafts.json D68


Hash bd0f859fa6c0095f11ae2c03fadef0fbbb009e4276ddb7e7d7e76ff05741c273
Opening One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."
Template 17. ★ [Advice]. That's the [thing] no one talks about.
Audit targets a month, RYAN_HOOK_MATCH
* FAIL D68: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D68: unbacked spelled claim 'a month' needs facts/sources

## D18

state/drafts.json D18 and redraft 232


Hash be5aba3c73b1e93473762b91aae0a08b98c2ddc64db5fc958c836c988828315b
Opening steal my grok bot prompt to audit your x profile against accounts under 5k
Audit targets legacy missing hook, irrelevant benchmark
* FAIL D18: v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object
* FAIL D18: topic_source missing (name a local bundle, wave, pain thread or URL)
* FAIL D18: cta missing (write 'none' if no CTA)
* FAIL D18: original post idea needs a Ryan hook # 1..50
* FAIL D18: number without a source in facts/sources: '5k'
* FAIL D18: quoted words in the text need sources (never invent a quote)
* FAIL D18: graphic promises 8 Prompt, image_text has 0 numbered entries
* FAIL D18: Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to

## D20

state/drafts.json D20 and redraft 238


Hash adf27288a438fca5e8417af68f8a020ba1de29d8b022f736f92fbac44163e764
Opening what no one tells you about running a grok bot team is that everything breaks on day three, not day one
Audit targets legacy missing hook, AI tells
* FAIL D20: v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object
* FAIL D20: topic_source missing (name a local bundle, wave, pain thread or URL)
* FAIL D20: cta missing (write 'none' if no CTA)
* FAIL D20: original post idea needs a Ryan hook # 1..50
* FAIL D20: v2 visual card requires source_line
* FAIL D20: Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to

## D23

state/drafts.json D23 with source context from ~/grokbot-mirror/x-growth/research/ryan-denche-raw/denche-all.json
https://x.com/Ali_Homsi/status/2130146171783913568
Legacy card. Only public copy and image are original. Process fields, hook mapping and comparison candidates are retrospective eval annotations.
Hash 10a761a68a613535e80d1c8b7b1589f409b1a5a6b8226953172ae0d9d3ab137c
Opening unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x
Template 8. Unpopular opinion: [claim against consensus]. [1-3 lines why.]

Gate B PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T12:49:01.543728+00:00
* RYAN_HOOK_MATCH PASS 'unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' Opens with the unpopular opinion claim against consensus and supports it in the next paragraph.
* HOOK_PAYOFF PASS 'three focused bots cover the whole weekly loop without drowning you in noise:' Body and image show the three focused bots, weekly schedule, and human desk, paying off the narrowed setup.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Each bot writes one plain handoff file on a fixed window.' The image gives one concrete pipeline example with bot reads, handoff files, guardrails, and a human step.
* ORIGINAL_VALUE_ADD PASS 'Expansion rule: add a fourth bot only after these three files stay useful every single week.' Adds a specific three bot handoff schedule, guardrails, and expansion rule beyond the source's 30 bot groups.
* VOICE_AND_CORRECTIONS PASS 'giant agent teams look great in a thread diagram, yet they turn a solo builder into an unpaid manager clearing broken alerts' Reads as builder speech to one builder and avoids lectures, bait, and listed copy tells.
* NATURAL_CLOSER PASS 'leave every other step manual until those three run clean for a full month' Ends on a concrete action without bait or moralizing.
* PUBLIC_SAFE PASS 'Nothing ships without human sign-off.' Describes a public workflow only, with no private goals, internal plumbing, or private workarounds.

Gate C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T12:49:21.703808+00:00
* COLD_READ_CLARITY PASS 'three focused bots cover the whole weekly loop without drowning you in noise:' The copy keeps each bot role and the weekly workflow concrete and easy to follow.
* SCROLL_STOP_PULL PASS 'unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' The contrarian opening and specific 3 versus 30 comparison create immediate curiosity for a solo builder.
* NATURAL_HUMAN_TONE PASS 'yet they turn a solo builder into an unpaid manager clearing broken alerts' The phrasing is conversational, specific, and grounded in a familiar builder frustration.
Weakest line 'a question miner that collects unanswered reader questions under niche threads so your next topic comes from real demand'

## D49

state/drafts.json D49 with source context from inbox/grok/vps-20261216T215516-a4c1.json
https://x.com/Ali_Homsi/status/2133356842151530787

Hash ce847bf012e69853155088e23411d4d281aa80ea6cba9e27d6745f76f80221b0
Opening How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):
Template 35. How to [big outcome] (without [pain/luck]):

Gate B PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T12:50:00.638432+00:00
* RYAN_HOOK_MATCH PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' First line matches the How to big outcome without pain mechanic.
* HOOK_PAYOFF PASS 'TWICE AS FAST\n30% FEWER TOKENS' Sheet repeats the promised gains and gives a prompt plus dry run comparison to verify them.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Audit my routine [routine name] and rewrite it for code mode.' One clear method, move repeatable work to code, with a usable prompt and test.
* ORIGINAL_VALUE_ADD PASS '1. Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment.' Adds a concrete prompt, lane split, and verification steps beyond the launch claim.
* VOICE_AND_CORRECTIONS PASS 'Keep your original routine untouched until the dry run matches output quality.' Natural builder tone with a practical safeguard and no lecture.
* NATURAL_CLOSER PASS 'It moves the repeatable steps into code and tests the script on a past run before replacing your schedule.' Ends on a concrete action and verification step without bait.
* PUBLIC_SAFE PASS 'Keep your original routine untouched until the dry run matches output quality.' No private goals, internal plumbing, or workarounds.

Gate C FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T12:50:55.246672+00:00
* COLD_READ_CLARITY PASS 'Paste the prompt on the sheet below into any daily routine you already run.' The instruction names the prompt, its location, and the action clearly. The surrounding sentences define the payoff and the dry run without confusing jargon.
* SCROLL_STOP_PULL PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' The opening gives concrete speed and token gains plus a no rebuild promise, which is a strong immediate hook for the target reader.
* NATURAL_HUMAN_TONE FAIL "Grok @Bot's new code mode turns recurring routines into repeatable scripts, so the bot stops burning tokens on basic fetching and sorting on every run." The phrasing has a polished launch copy cadence and generic product marketing structure; it reads more like templated AI copy than a real builder sharing firsthand practice.
Failed checks include NATURAL_HUMAN_TONE.
Weakest line "Grok @Bot's new code mode turns recurring routines into repeatable scripts, so the bot stops burning tokens on basic fetching and sorting on every run."

## D50

state/drafts.json D50 with source context from inbox/grok/vps-20261217T093623-a929.json
https://x.com/Ali_Homsi/status/2133403387303485495

Hash bb13a9b7880dba9d22b79d97037754270ef12c6307db29447261b269fb169494
Opening Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:
Template 42. Don't [default action]. Do these N things first:

Gate B PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T12:51:15.918858+00:00
* RYAN_HOOK_MATCH PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" Matches the template's prohibition of a default action followed by an alternative first move.
* HOOK_PAYOFF PASS 'It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' The body and sheet deliver the promised prompt to clean the file before changing it.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Audit my AGENTS.md (or CLAUDE.md) for GPT-6.3 Astra without editing live files yet:' One clear point with a usable prompt that can be pasted and run.
* ORIGINAL_VALUE_ADD PASS 'Output the trimmed v2 side by side with a 1-line reason for every deleted rule.' Adds a specific read-only audit prompt and side-by-side output beyond the source's general warning.
* VOICE_AND_CORRECTIONS PASS 'Old hand-holding rules make newer models worse, and persistent mode burns through your usage limits whenever "done" has no measurable check.' Reads as direct builder speech and matches the hook rule without a lecture.
* NATURAL_CLOSER PASS 'before changing your live file.' Ends on a concrete action boundary, not bait or a moral.
* PUBLIC_SAFE PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code.' Contains no private goals, internal plumbing or private workarounds.

Gate C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T12:51:39.224791+00:00
* COLD_READ_CLARITY PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models." Direct and understandable: the instruction names the model, file, and risk at once.
* SCROLL_STOP_PULL PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models." Opening is a contrarian warning tied to a specific new model and file, which creates immediate curiosity.
* NATURAL_HUMAN_TONE PASS 'Old hand-holding rules make newer models worse' Direct, opinionated phrasing sounds like a builder's practical warning rather than templated marketing copy.
Weakest line 'Old hand-holding rules make newer models worse, and persistent mode burns through your usage limits whenever "done" has no measurable check.'
