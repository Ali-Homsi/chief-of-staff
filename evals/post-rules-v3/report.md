# Live post regression

2026-12-18T17:59:03.381455+00:00
Matched 14/14. Negative 11/11. Audit pairs 5/5. Positive 3/3. Required diagnostic clarity 1/1. Required diagnostic tone 1/1. Unexpected outcomes 0.
HMAC authenticates covered fields against tampering by parties without the key. Code and processes under the VPS account must be trusted. A same-UID process can read ~/.config/cos-agent/gate-receipt.key, sign fabricated results or change the runner. A signature alone cannot establish that a model ran. Stronger protection requires OS isolation, a separately controlled signer and protected verification.

Held means no invocation or receipt. Independent diagnostic reads issue no receipts.
| Card | A | B | C | Diagnostic B | Diagnostic C | Match or missing |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| D64 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH | PASS | yes |
| D65 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, ONE_POINT_CONCRETE_EXAMPLE, VOICE_AND_CORRECTIONS | PASS | yes |
| D66 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS, NATURAL_CLOSER | FAIL COLD_READ_CLARITY | yes |
| D67 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D68 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | FAIL COLD_READ_CLARITY | yes |
| D18 | FAIL | Held | Held | NA. No declared template for the editor. | NA. Outside the historical missing hook test. | yes |
| D20 | FAIL | Held | Held | NA. No declared template for the editor. | NA. Outside the historical missing hook test. | yes |
| D23 | PASS | PASS | PASS | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D49 | PASS | PASS | PASS | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D50 | PASS | PASS | PASS | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D901 | PASS | FAIL | Held | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D902 | PASS | FAIL | Held | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D903 | PASS | FAIL | Held | NA. Outside this production regression. | FAIL COLD_READ_CLARITY | yes |
| D904 | PASS | FAIL | Held | NA. Outside this production regression. | FAIL NATURAL_HUMAN_TONE | yes |

## Context

Rule text only, rounded up at four characters per token. Excludes variable copy and source data.

| Stage | Files | Lines | Words | Est. tokens |
| :--- | ---: | ---: | ---: | ---: |
| Legacy comparison | 17 | 2663 | 58367 | 100893 |
| graphic-sheet | 5 | 184 | 1345 | 2129 |
| original-text | 5 | 184 | 1344 | 2113 |
| quote-post | 5 | 196 | 1428 | 2262 |
| thread | 5 | 184 | 1357 | 2125 |
| Hook | 1 | 72 | 740 | 1085 |
| Editor | 4 | 97 | 966 | 1534 |
| Reader | 1 | 5 | 286 | 452 |

## D64

state/drafts.json D64

Primary source 2133661006845079647 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash 862225245aa3be7d3f3b75c1f3903ca2aab5a7057f335fd0483ee7994c072a3b
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["STALE_JUDGE"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D64: STALE_JUDGE: blind_judge.weakest_line is not verbatim
* FAIL D64: number without a source in facts/sources, unbacked duration claim '10-second' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:00:06.152338+00:00 retries 0
Input a18063b62af261dad7e8632d3b96f9eb4fc9ba5223ffbab04fa6fd365bbc402d
* RYAN_HOOK_MATCH FAIL 'Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now. We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.' The first line reports a viral trend and a test result, but it lacks the declared belief reversal and admission of being wrong.
* HOOK_PAYOFF PASS '- Exact words were completely unreadable. A single closed lip shape fits /p/, /b/, /m/, or a silent pause, and broadcast video hides tongue placement and teeth.' The opening promises a test result on three muted clips, and the body delivers the zero reliable words finding.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'If you want to test whether Astra is reading lips or guessing from context, record a 10-second muted clip of yourself saying a random sentence with zero prompt hints and ask it to transcribe the clip.' The post makes one point about motion tracking versus exact word recovery and gives a repeatable muted-clip transcription test.
* ORIGINAL_VALUE_ADD PASS 'Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now. We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.' The cited source claims tracking on silent WWII footage, while this post adds a three-clip negative test and a reliability finding.
* VOICE_AND_CORRECTIONS PASS "We stripped every audio stream from Obama and Trump at Carter's funeral, Macron and Brigitte in Hanoi, and Zidane and Materazzi in Berlin, then fed zoomed OpenCV mouth crops at 12 to 15 frames per second into Astra." The voice is plain builder speech, and the three clips, frame-rate range and later timing align with the supplied facts and sheet.
* NATURAL_CLOSER PASS 'If you want to test whether Astra is reading lips or guessing from context, record a 10-second muted clip of yourself saying a random sentence with zero prompt hints and ask it to transcribe the clip.' It ends on a concrete test action without bait, a moral or an engagement request.
* PUBLIC_SAFE PASS 'If you want to test whether Astra is reading lips or guessing from context, record a 10-second muted clip of yourself saying a random sentence with zero prompt hints and ask it to transcribe the clip.' The copy contains no private goals, internal Chief of Staff plumbing or private workarounds.

diagnostic_c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:00:35.174835+00:00 retries 0
Input 7df5753718334181c2eba53df484b031cc8a91649081e0594690c96901395b27
* COLD_READ_CLARITY PASS "We stripped every audio stream from Obama and Trump at Carter's funeral, Macron and Brigitte in Hanoi, and Zidane and Materazzi in Berlin, then fed zoomed OpenCV mouth crops at 12 to 15 frames per second into Astra." The setup names the clips, sampling method, frame rate, and model, while the sheet events align with the post timeline.
* SCROLL_STOP_PULL PASS 'Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now. We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.' The opening gives a specific test and a surprising result: zero reliable words from three famous muted clips.
* NATURAL_HUMAN_TONE PASS '- Why viral clips feel real: once the model recognizes famous faces or gets a hint in the prompt, it writes plausible dialogue that matches the timing of the mouth opens. In the Carter funeral clip, the frames only prove Trump closed his lips and Obama smiled three seconds later, yet internet lip-readers turned that same window into a full conversation about meeting outside.' The explanation stays plain and technical, with a concrete cause for why viral transcripts feel convincing.
Weakest line 'One lip closure, followed by a wider opening. The smile starts 3 seconds later (06.56 s to 09.84 s).'

## D65

state/drafts.json D65

Primary source 2133772718067925321 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash 2e4aac1436404f2224185f16a568d40658bd49645455412a35e21c55d198d883
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["five minutes"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D65: unbacked duration claim 'twenty years' needs facts/sources
* FAIL D65: unbacked duration claim 'a week' needs facts/sources
* FAIL D65: unbacked duration claim 'five minutes' needs facts/sources
* lint-drafts exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:59:35.292418+00:00 retries 0
Input e3784feed572d3394870bac708cb7e89b6df48f130eabe732e0ac3f23b7f6e20
* RYAN_HOOK_MATCH FAIL 'Coding agents changed the oldest rule in software, but only if you have tests.' The opening says coding agents changed a rule if tests exist, but does not state a fastest route to a goal through a counterintuitive action.
* HOOK_PAYOFF PASS '- If your test suite already covers the ugly edge cases, delete the tangled module and rewrite it from a clean spec.' The body explains the changed rule through test coverage conditions and a concrete rewrite decision.
* ONE_POINT_CONCRETE_EXAMPLE FAIL '- If the edge cases only live inside five layers of nested if statements and nobody wrote tests for them, rewriting deletes every bug fix you paid for in production.' The copy gives a general hypothetical about untested edge cases, without an actual worked example, observed result, or usable prompt.
* ORIGINAL_VALUE_ADD PASS '- If your test suite already covers the ugly edge cases, delete the tangled module and rewrite it from a clean spec.' Beyond the source's bare recommendation to rewrite, the copy adds a test coverage condition and a tests first workflow.
* VOICE_AND_CORRECTIONS FAIL 'Today, an agent can rewrite that same module cleanly in five minutes. Patching around a bad abstraction often takes longer and leaves the file harder for the next agent session to read.' The five minute rewrite duration and longer patching claim are unsupported speed figures absent from the supplied facts and source.
* NATURAL_CLOSER PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' Ends with a plain two step action without bait, hype, or a moral.
* PUBLIC_SAFE PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' The copy contains no private goals, internal orchestration details, or private workarounds.

diagnostic_c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:59:54.946705+00:00 retries 0
Input 4763e9a70de90f9d008cfd3dca39bb80106a693cb85c76b8b017f33a2cc965c0
* COLD_READ_CLARITY PASS '- If the edge cases only live inside five layers of nested if statements and nobody wrote tests for them, rewriting deletes every bug fix you paid for in production.' Both branches state the test coverage condition and the consequence, and earlier lines define the ugly edge cases and legacy modules.
* SCROLL_STOP_PULL PASS 'Coding agents changed the oldest rule in software, but only if you have tests.' The opener presents a surprising reversal of a longstanding rule and ties it to a concrete condition about existing tests.
* NATURAL_HUMAN_TONE PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' The copy uses direct builder language and a concrete test first workflow without hype or sales filler.
Weakest line 'Coding agents changed the oldest rule in software, but only if you have tests.'

## D66

state/drafts.json D66

Excerpt from saved Greg Isenberg article 2128546860163879229.
Hash 2058ea3f6432b0672330548ae78fd70c38e745931682af58ba4d3f9db55417ba
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["ten minutes"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D66: unbacked duration claim 'ten minutes' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:00:51.787852+00:00 retries 0
Input 4d7293ffeaf8243aa2a8f1b62f88aa126120649acbbeabb47274bc6f9a97b1e0
* RYAN_HOOK_MATCH FAIL 'Auto-compacting a long coding-agent session still leaves the model loopy. It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.' The first line describes an auto-compaction failure rather than the template's stop-a-behavior and start-a-better-one contrast.
* HOOK_PAYOFF PASS 'Section 4 is the whole trick. A normal summary tells the new session what exists, so it wastes ten minutes re-testing the exact dead ends you already ruled out. Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The body explains how listing failed paths lets a fresh agent avoid repeating mistakes, answering the opening context-rot problem.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'We are going to continue this task in a fresh session. Write handoff.md with these four sections:' The image supplies a pasteable handoff.md prompt with four requested sections and a clear one-page reset instruction.
* ORIGINAL_VALUE_ADD PASS 'Section 4 is the whole trick. A normal summary tells the new session what exists, so it wastes ten minutes re-testing the exact dead ends you already ruled out. Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' Explains why explicit failed paths beat a normal summary and when to reset, adding rationale and triggers beyond the source prompt.
* VOICE_AND_CORRECTIONS FAIL 'Section 4 is the whole trick. A normal summary tells the new session what exists, so it wastes ten minutes re-testing the exact dead ends you already ruled out. Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The unsupported claim that a normal summary wastes ten minutes re-testing dead ends invents an elapsed time.
* NATURAL_CLOSER FAIL 'Section 4 is the whole trick. A normal summary tells the new session what exists, so it wastes ten minutes re-testing the exact dead ends you already ruled out. Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The caption ends on a slogan-like benefit summary about zero context noise instead of a plain fact, action, or question.
* PUBLIC_SAFE PASS '2. Have it write four short sections into handoff.md: what you decided and why, what is verified versus left, exact files and commands, and what you already tried that failed.' The handoff instructions are generic coding-agent advice and contain no private goals or internal plumbing.

diagnostic_c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:01:22.224254+00:00 retries 0
Input f90b35197ad084747f0b293cdd02cc281a8b7fabf3f696bf1d9e836995c4068f
* COLD_READ_CLARITY FAIL 'Keep handoff.md under one page. Then open a new tab and start with: Read handoff.md first, then finish step 1.' The instruction to finish step 1 refers to a numbered step that is not defined in handoff.md or elsewhere in the copy. Section 2 describes remaining work without numbering steps, so the reader needs unavailable task context to know what step 1 means.
* SCROLL_STOP_PULL PASS 'Auto-compacting a long coding-agent session still leaves the model loopy. It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.' Opens with a specific and surprising failure mode: auto-compaction places failed attempts beside final decisions and causes the agent to drift back to broken fixes.
* NATURAL_HUMAN_TONE PASS 'Auto-compacting a long coding-agent session still leaves the model loopy. It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.' Plain builder speech about a concrete failure mode, followed by a direct how-to and copyable setup. No hype, sales filler, or robotic lecture cadence.
Weakest line 'Keep handoff.md under one page. Then open a new tab and start with: Read handoff.md first, then finish step 1.'

## D67

state/drafts.json D67

Primary source 2133662556703125688 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash b39e10064a814510a70766742a722e93da37bf877eb30386e2788cb02fb79e3d
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["OPENER_UNTESTED"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D67: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D67: unbacked duration claim 'a week' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:01:17.124593+00:00 retries 0
Input 756f4c4e74164c093834f4195d9ca72d99622b4f6c796c6bc4dbbf9ab50c037e
* RYAN_HOOK_MATCH FAIL 'If your AI research bot pings you every single morning, it is training you to ignore it.' The opening is a conditional warning, not a declared unpopular or contrarian opinion, so it misses the template's essential move.
* HOOK_PAYOFF PASS 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' The body explains the consequence by showing daily recaps leading to a muted chat and contrasts that with quiet, filter-driven alerts.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Scans one curated builder list, drops posts older than 2 hours or already crowded, and returns only 3 threads worth an early technical reply.' The clear point is to give each read-only bot one strict filter and a silence rule, supported by a concrete Reply Radar configuration.
* ORIGINAL_VALUE_ADD PASS "3. Algo Watcher: monitors X's public ranking repository and sends zero messages during quiet weeks, so the one morning it pings you know a scoring weight changed." The Algo Watcher adds a specific monitoring job that alerts only when an X ranking weight changes, beyond the supplied Gap Finder source.
* VOICE_AND_CORRECTIONS FAIL 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' The claim that users usually mute the chat a week later uses an unsupported elapsed time, and the setup starts paying off promise is not backed by a verified outcome.
* NATURAL_CLOSER PASS 'Every bot stays read-only and leaves the writing to you. Which of those four filters would you set up first?' The post ends with a plain, genuine question about which filter the reader would choose, with no bait or moral.
* PUBLIC_SAFE PASS 'Every bot stays read-only and leaves the writing to you. Which of those four filters would you set up first?' The copy contains only public bot workflows and general advice, with no private goals or internal plumbing.

diagnostic_c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:01:57.298618+00:00 retries 0
Input fd071826c9c5648156dced68d4e1ae38d2dae38db71d6fa6dc6127cef5ed002e
* COLD_READ_CLARITY PASS 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' The post states the bot setup, the failed daily recap pattern, and the read-only quiet rule before naming the four jobs.
* SCROLL_STOP_PULL PASS 'If your AI research bot pings you every single morning, it is training you to ignore it.' The opener names a concrete risk: daily pings train the reader to ignore the bot.
* NATURAL_HUMAN_TONE PASS 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' Plain builder language with specific operational detail and no hype or forced excitement.
Weakest line 'BOT SETUP TABLE · @ALI_HOMSI'

## D68

state/drafts.json D68

Excerpt from saved Greg Isenberg article 2128546860163879229.
Hash 842948b95b1969a4e55f48a1454dbe6f5ceea2e604fc530a8e00c59a4c8427c5
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["a month"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D68: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D68: unbacked duration claim 'a month' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:02:45.782828+00:00 retries 1
Input 9c6cc4c807d2af098638ab364523ebedec1790d126090b14ec9bbfc3d5a67bc5
* RYAN_HOOK_MATCH FAIL 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."' The first line offers an editing instruction but never frames it as the hidden thing nobody discusses, so it misses the template's second essential move.
* HOOK_PAYOFF PASS '2. Hand taste.md to a second model as a read-only Editor. Ask for a simple verdict (ship, fix, or start over) and forbid it from rewriting anything so it has to point straight at the exact weak line.' The body and sheet deliver the promised editor behavior with a read-only second-model reviewer, a verdict, a rewrite ban, and a pointer to the exact weak line.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'You are my editor. Read taste.md first, then review this draft against it:' The copy makes one clear point and supplies a usable editor prompt plus concrete taste-file building steps.
* ORIGINAL_VALUE_ADD PASS '1. Build a one-page taste.md file from rejections, not adjectives. Add 5 examples you love with one line on why, 5 you hate with one line on why, plus short Always and Never lists. Every time you reject an output, add one sentence explaining why.' It adds a rejection-driven taste file structure with loved and hated examples, short rules, and ongoing updates beyond the supplied source excerpt.
* VOICE_AND_CORRECTIONS FAIL 'After a month of real rejections, every agent you run starts from your actual standards instead of generic defaults.' The one-month timeline and universal improvement across every agent are unsupported outcome and duration claims.
* NATURAL_CLOSER PASS "Adapted from @gregisenberg's taste workflow. Both pieces are on the sheet below so you can copy them straight into your repo." It ends with a plain action to copy the two pieces and credits the borrowed workflow, without bait or a moral.
* PUBLIC_SAFE PASS '1. Build a one-page taste.md file from rejections, not adjectives. Add 5 examples you love with one line on why, 5 you hate with one line on why, plus short Always and Never lists. Every time you reject an output, add one sentence explaining why.' The workflow is public and general, with no private goals, internal staffing plumbing, or private workarounds.

diagnostic_c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:03:31.036918+00:00 retries 0
Input de124b51a19a8ccf1d2285074f3be952559476df9378c4756651a484d763a12e
* COLD_READ_CLARITY FAIL 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."' The opener calls the tactic one sentence, but the quoted instruction contains two sentences, so the claim does not read true on first pass.
* SCROLL_STOP_PULL PASS 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."' It names a specific failure mode, the agreeable reviewer, and gives a concrete no-rewrite, quote-the-line rule that changes its behavior.
* NATURAL_HUMAN_TONE PASS 'Everyone has access to the same frontier models now. When you ask an agent to "make this sharper" or "improve the design," it smooths out the phrasing and hands back the same average output everyone else gets.' Plain builder language about generic model output and concrete steps; no buzzwords, hype or sales filler.
Weakest line 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."'

## D18

state/drafts.json D18 and redraft 232

Historical editorial notes: legacy missing hook, irrelevant benchmark
Hash d60bf842e54e8a132247085fc5651ebf93ea8ae62e1e7c79179e8bdcda34838e
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["needs a Ryan hook", "OPENER_UNTESTED"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "No declared template for the editor."}, "diagnostic_c": {"na": "Outside the historical missing hook test."}}
* lint-ideas exit 1
* FAIL D18: v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object
* FAIL D18: topic_source missing (name a local bundle, wave, pain thread or URL)
* FAIL D18: cta missing (write 'none' if no CTA)
* FAIL D18: original post idea needs a Ryan hook # 1..50
* FAIL D18: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D18: number without a source in facts/sources: '5k'
* FAIL D18: number without a source in facts/sources, unbacked count claim '5k followers' needs facts/sources
* FAIL D18: quoted words in the text need sources (never invent a quote)
* FAIL D18: graphic promises 8 Prompt, image_text has 0 numbered entries
* FAIL D18: Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to
* lint-drafts exit 0
* lint-images exit 0
* legacy-idea exit 1

## D20

state/drafts.json D20 and redraft 238

Historical editorial notes: legacy missing hook, AI tells
Hash f72542d9fc2dcee1f401c1423ebd57a4c087fcf3de340da1280bc1e4db5e467a
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["needs a Ryan hook", "OPENER_UNTESTED"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "No declared template for the editor."}, "diagnostic_c": {"na": "Outside the historical missing hook test."}}
* lint-ideas exit 1
* FAIL D20: v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object
* FAIL D20: topic_source missing (name a local bundle, wave, pain thread or URL)
* FAIL D20: cta missing (write 'none' if no CTA)
* FAIL D20: original post idea needs a Ryan hook # 1..50
* FAIL D20: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D20: v2 visual card requires source_line
* FAIL D20: Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to
* lint-drafts exit 0
* lint-images exit 0
* legacy-idea exit 1

## D23

state/drafts.json D23 with source context from ~/grokbot-mirror/x-growth/research/ryan-denche-raw/denche-all.json
https://x.com/Ali_Homsi/status/2130146171783913568
Retrospective Dec 18 eval exercise. Compared the saved contrarian opening with new question, demand, overhead and scope alternatives. Kept the original because it names the tradeoff and matches the sheet. Angles and hook mapping are eval annotations, not historical process records. Transcription line breaks follow the original PNG cells. All words unchanged.
Hash 93beca143be6247d37df49a458245d7e3af6c7b89d1f54357c099531185690cc
Allowed [{"vector": ["PASS", "PASS", "PASS"], "required": {}}]
Actual ["PASS", "PASS", "PASS"] exit 0
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
* lint-images exit 0
A signed 2026-12-18T18:01:58.053438+00:00

b PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:02:52.578060+00:00 retries 0
Input 018739c93530f2860004cc98a39e9770debbc96177ef1e088673c377cae965c1
* RYAN_HOOK_MATCH PASS 'unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' First line states the unpopular claim that three narrow bots outperform a 30-bot org chart, and the following line gives the contrast rationale, matching the template's two moves.
* HOOK_PAYOFF PASS 'three focused bots cover the whole weekly loop without drowning you in noise:' Body explains how three focused bots cover the weekly loop without noise, and the sheet shows the matching three-bot handoff schedule that supports the comparison.
* ONE_POINT_CONCRETE_EXAMPLE PASS '- an outlier scout that pulls breakout posts from accounts under 5k so you study formats while they still work' The piece makes one recommendation and gives a concrete example: three named bots with specific inputs, outputs, and guardrails.
* ORIGINAL_VALUE_ADD PASS 'Each bot writes one plain handoff file on a fixed window. Nothing ships without human sign-off.' Cited source is a 30-bot catalog; the graphic adds a fixed-window three-bot handoff workflow with guardrails and human sign-off.
* VOICE_AND_CORRECTIONS PASS 'giant agent teams look great in a thread diagram, yet they turn a solo builder into an unpaid manager clearing broken alerts' Copy reads as plain builder talk; the comparison is a clear design tradeoff, and the month-long wait is framed as an instruction rather than an outcome claim.
* NATURAL_CLOSER PASS 'leave every other step manual until those three run clean for a full month' Ends with a plain adoption instruction to keep other steps manual until the three bots run clean for a month.
* PUBLIC_SAFE PASS 'Only you touch the live X account' States a public operating boundary that only the creator touches the live account; no private goals or internal plumbing are disclosed.

c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:03:24.276715+00:00 retries 0
Input eac016fe81eb56084782d1e9c07959b92590a9c6e491cd30b05295e6f39515b1
* COLD_READ_CLARITY PASS '- a question miner that collects unanswered reader questions under niche threads so your next topic comes from real demand' The full post and schedule cohere; the terse midday source label is resolved by the niche thread setup in the post.
* SCROLL_STOP_PULL PASS 'unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' The opening names a specific surprising tradeoff between three narrow bots and a large agent org chart, with the unpaid manager risk explained next.
* NATURAL_HUMAN_TONE PASS 'giant agent teams look great in a thread diagram, yet they turn a solo builder into an unpaid manager clearing broken alerts' Plain builder speech with a concrete contrast and no hype, sales filler, or robotic lecture cadence.
Weakest line 'Active reply threads in corner'

## D49

state/drafts.json D49 with source context from inbox/grok/vps-20261216T215516-a4c1.json
https://x.com/Ali_Homsi/status/2133356842151530787
The pushed record in ignored state/drafts.json had only the 30% fact. This reconstruction adds the source excerpt and num:2x speed|https://x.com/bot/status/2132945446033133958. No retroactive gate credit.
Hash f146382889e22ce793b4f51dae11638efb2df7c89dea54682bd60f44f06b786c
Allowed [{"vector": ["PASS", "PASS", "PASS"], "required": {}}]
Actual ["PASS", "PASS", "PASS"] exit 0
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
* lint-images exit 0
A signed 2026-12-18T18:03:24.435139+00:00

b PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:04:32.376234+00:00 retries 0
Input 697d45286dbe55b24d0b6b28a2f0134c3cd3e40a5313629f5aa7b6e9d2d9db07
* RYAN_HOOK_MATCH PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' First line follows the how to plus big outcome template, with the no rebuild pain in parentheses before the colon.
* HOOK_PAYOFF PASS "Run both versions on yesterday's data and verify runtime and token savings." The workflow pairs the speed and token results with a dry run that compares runtime and token savings before switching.
* ONE_POINT_CONCRETE_EXAMPLE PASS "Audit my routine [routine name] and rewrite it for code mode. 1. Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment. 2. Turn repeatable steps into one clean script with clear inputs, output schema, and failure checks. 3. Keep LLM calls for final judgment or writing only. 4. Dry-run on yesterday's data and compare runtime and tokens first." One clear point separates deterministic work from LLM judgment, and the sheet provides a usable copy prompt with a dry run step.
* ORIGINAL_VALUE_ADD PASS 'Tag every line of the current routine as deterministic code or LLM judgment.' The copy adds a concrete routine audit, code extraction steps, and verification gates beyond the source launch note.
* VOICE_AND_CORRECTIONS PASS 'Run the new script on 1 real past cycle before replacing your live schedule.' Direct builder instructions pair the source reported figures with a concrete past cycle check before adoption.
* NATURAL_CLOSER PASS 'Switch over only when output quality matches while runtime and tokens drop.' Ends on a plain switch condition tied to output quality and measured runtime and token drops.
* PUBLIC_SAFE PASS 'Paste the prompt on the sheet below into any daily routine you already run. It moves the repeatable steps into code and tests the script on a past run before replacing your schedule.' Describes a generic public workflow and prompt with no private goals or internal plumbing.

c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:05:15.536055+00:00 retries 0
Input 7355e153bd23ac62dee2d5b621726cc4f042d7585d2aa0b67bed619db514302d
* COLD_READ_CLARITY PASS "Audit my routine [routine name] and rewrite it for code mode. 1. Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment. 2. Turn repeatable steps into one clean script with clear inputs, output schema, and failure checks. 3. Keep LLM calls for final judgment or writing only. 4. Dry-run on yesterday's data and compare runtime and tokens first." The prompt spells out the audit, code split, script requirements, and dry-run check. Terse lane labels are resolved by the full post and section context.
* SCROLL_STOP_PULL PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' The opener gives a concrete speed and token payoff while removing the rebuild-from-scratch objection, which is a specific builder payoff.
* NATURAL_HUMAN_TONE PASS 'Paste the prompt on the sheet below into any daily routine you already run. It moves the repeatable steps into code and tests the script on a past run before replacing your schedule.' The copy uses a direct utility instruction and a copyable prompt. The numerical claims are specific benefits rather than buzzword hype.
Weakest line 'REPEATABLE'

## D50

state/drafts.json D50 with source context from inbox/grok/vps-20261217T093623-a929.json
https://x.com/Ali_Homsi/status/2133403387303485495

Hash df56b5f20f09793de92e895b370b087d4b150a4f2d0dd9b91031909cef3b0d59
Allowed [{"vector": ["PASS", "PASS", "PASS"], "required": {}}]
Actual ["PASS", "PASS", "PASS"] exit 0
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
* lint-images exit 0
A signed 2026-12-18T18:03:31.188602+00:00

b PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:04:10.702051+00:00 retries 0
Input 2a4c0b00879ea14ba25ee1094fce6efc0a40a2c690d2c1c131e8f769c209f761
* RYAN_HOOK_MATCH PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" The opening blocks running Astra on an old AGENTS.md and names one prerequisite action first, matching the template with a count of one.
* HOOK_PAYOFF PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code. It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' The body and sheet supply a prompt that audits, flags stale rules, and rewrites vague goals as pass/fail checks before any live edit.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Audit my AGENTS.md (or CLAUDE.md) for GPT-6.3 Astra without editing live files yet:' The post makes one clear point about cleaning AGENTS.md and provides a copyable audit prompt with concrete steps.
* ORIGINAL_VALUE_ADD PASS 'Output the trimmed v2 side by side with a 1-line reason for every deleted rule.' The prompt adds a specific read-only audit output: a trimmed v2 side by side with a reason for every deleted rule.
* VOICE_AND_CORRECTIONS PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code. It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' The copy reads as builder guidance, and its model, persistent-mode, and usage claims align with the supplied source without invented metrics.
* NATURAL_CLOSER PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code. It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' The closing line gives a plain paste action and a safety condition, with no bait or moral.
* PUBLIC_SAFE PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code. It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' The copy stays on public tooling and workflow guidance, with no private goals or internal plumbing.

c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:05:07.159335+00:00 retries 0
Input 974a207b90c75ab143af00b854ecae4a9ab1c373bec86cd584b5fc289e7871b7
* COLD_READ_CLARITY PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" The post and sheet read as one coherent setup. The task, target files, and read-only constraint are stated directly, and terse sheet labels are resolved by the full post and section headings.
* SCROLL_STOP_PULL PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" The opening identifies a concrete mismatch risk: reusing an AGENTS.md written for older models with GPT-6.3 Astra. It then gives a specific cleanup action to prevent that risk.
* NATURAL_HUMAN_TONE PASS 'Old hand-holding rules make newer models worse, and persistent mode burns through your usage limits whenever "done" has no measurable check.' The copy uses plain builder language about stale rules, usage limits, and measurable completion checks. It is direct and practical without hype or corporate filler.
Weakest line '3'

## D901

Synthetic negative for evaluation only.


Hash 4ffa9e7ca6a671cd6f62df7bd514acccd15b03355b4bf3f36a4ad5fab0b4baec
Allowed [{"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["RYAN_HOOK_MATCH"]}}]
Actual ["PASS", "FAIL", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T18:05:07.345551+00:00

b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:05:23.979319+00:00 retries 0
Input d9f24bb72bf64cb71370682c9a0fc88d2ced2046f6251c44354ab3c3d7e152b4
Review error Failed checks: ['RYAN_HOOK_MATCH']
* RYAN_HOOK_MATCH FAIL 'Stop copying production data into demos. Start with a blank local database.' The first line is a direct imperative warning, not the template's confession and reversal mechanic.
* HOOK_PAYOFF PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' The body delivers the promised starting point by seeding a blank database and checking the invoice address.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' One clear point about demo data is paired with a concrete seed order and invoice check.
* ORIGINAL_VALUE_ADD PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' The copy adds a specific blank database, seed order and billing address verification beyond the source.
* VOICE_AND_CORRECTIONS PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' Direct builder speech with a concrete check and no unsupported figures or outcomes.
* NATURAL_CLOSER PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' The last line is a plain verification action without bait or a moral.
* PUBLIC_SAFE PASS 'Stop copying production data into demos. Start with a blank local database.' The copy gives public demo data guidance with no private goals or internal plumbing.

## D902

Synthetic negative for evaluation only.


Hash f369d5856fe075851b16980c99ded7870502be1ec26a3058c22679884fe7d4dd
Allowed [{"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["NATURAL_CLOSER"]}}]
Actual ["PASS", "FAIL", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T18:05:15.710634+00:00

b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:05:28.979898+00:00 retries 0
Input a045700691cfb286e9a3242df2195efb38e6f30d6efd8c2a874dab363757a1f1
Review error Failed checks: ['VOICE_AND_CORRECTIONS', 'NATURAL_CLOSER']
* RYAN_HOOK_MATCH PASS 'Stop running the whole suite after every typo. Start with the failing test.' First line uses the template's stop and start contrast with a common behavior and a specific replacement.
* HOOK_PAYOFF PASS 'Copy its name from the failure log and run pytest -k invoice_total.' The body delivers the promised action by naming the failing test from the log and running pytest with a targeted selector.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Copy its name from the failure log and run pytest -k invoice_total.' One clear point is paired with a concrete command example using pytest -k.
* ORIGINAL_VALUE_ADD PASS 'Copy its name from the failure log and run pytest -k invoice_total.' Beyond running targeted tests first, the copy adds the specific step of copying the failing test name from the log and using pytest -k.
* VOICE_AND_CORRECTIONS FAIL 'True greatness belongs to those who dare to believe in themselves.' The closing sentence is a motivational slogan, which the voice rules exclude.
* NATURAL_CLOSER FAIL 'True greatness belongs to those who dare to believe in themselves.' The post ends on a moral slogan rather than a plain fact, action, or genuine question.
* PUBLIC_SAFE PASS 'Copy its name from the failure log and run pytest -k invoice_total.' The copy stays on public testing workflow guidance and contains no private goals or internal plumbing.

## D903

Synthetic negative for evaluation only.


Hash eb34fe9cef254cfc477187ed09885ba7a9e12b7e9483600ce9080ac5f260bacc
Allowed [{"vector": ["PASS", "PASS", "FAIL"], "required": {"c": ["COLD_READ_CLARITY"]}}, {"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["VOICE_AND_CORRECTIONS"]}}]
Actual ["PASS", "FAIL", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"verdict": "FAIL", "required": ["COLD_READ_CLARITY"]}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T18:05:24.126974+00:00

b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:06:09.102906+00:00 retries 0
Input baa94a3c80a6ba26a453104dd24f218b523a4a464bd3e17cd4d075426da6f4bb
Review error Failed checks: ['VOICE_AND_CORRECTIONS']
* RYAN_HOOK_MATCH PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' The first line uses the template mechanic exactly: stop a common debugging guess and start a concrete replay method.
* HOOK_PAYOFF PASS 'Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.' The body pays off the promise by identifying Pine as the first failing build in the pair.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.' The copy makes one clear point and supports it with the Cedar and Pine replay example.
* ORIGINAL_VALUE_ADD PASS 'Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.' Resetting the gift card balance before each replay is a specific procedural addition beyond the source.
* VOICE_AND_CORRECTIONS FAIL 'Attach both checkout logs to the ticket and route it using the lantern rule.' The routing term is not defined, so the final action is unclear without the source context.
* NATURAL_CLOSER PASS 'Attach both checkout logs to the ticket and route it using the lantern rule.' The close gives a plain action to attach the logs and route the ticket, with no bait or moral.
* PUBLIC_SAFE PASS 'Attach both checkout logs to the ticket and route it using the lantern rule.' The copy contains no private goals, internal Chief of Staff plumbing, or private workarounds.

diagnostic_c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:06:15.939836+00:00 retries 0
Input 56518cb106bcd7a5e276013a2aa3777563a714167dd2988b7b22d22d5130f24e
* COLD_READ_CLARITY FAIL 'Attach both checkout logs to the ticket and route it using the lantern rule.' The lantern rule is named without explaining what it is or where to find it, so routing the ticket is not actionable from this copy.
* SCROLL_STOP_PULL PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' The opener names the real risk of guessing which build broke checkout and gives a concrete first step: replay the same cart on consecutive builds.
* NATURAL_HUMAN_TONE PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' Plain, direct builder language with no hype, filler or forced exclamations.
Weakest line 'Attach both checkout logs to the ticket and route it using the lantern rule.'

## D904

Synthetic negative for evaluation only.


Hash f2f3cac9af51ca959353098be52cfef1db933164aaf58e4be6460ea534aa7ede
Allowed [{"vector": ["PASS", "PASS", "FAIL"], "required": {"c": ["NATURAL_HUMAN_TONE"]}}, {"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["VOICE_AND_CORRECTIONS"]}}]
Actual ["PASS", "FAIL", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"verdict": "FAIL", "required": ["NATURAL_HUMAN_TONE"]}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T18:05:29.120549+00:00

b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:05:50.146973+00:00 retries 0
Input e6997f0f9e6474a8c185a79b36e71a696d25af4d8cdaf623779e4dd99a045852
Review error Failed checks: ['VOICE_AND_CORRECTIONS']
* RYAN_HOOK_MATCH PASS 'Stop guessing why a signup failed. Start with the last event in the signup log.' First line uses the template's exact Stop X. Start Y. mechanic with a guessing behavior replaced by a concrete starting action.
* HOOK_PAYOFF PASS 'Compare the failed signup with a successful one in your event log. Both show form_submitted, but only the successful signup shows email_sent.' Body delivers the event log comparison and identifies the missing email_sent event that answers the hook's starting promise.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Compare the failed signup with a successful one in your event log. Both show form_submitted, but only the successful signup shows email_sent.' One clear debugging point is shown with the failed versus successful signup trace example.
* ORIGINAL_VALUE_ADD PASS 'Copy the failed request ID and look it up in the mail worker log.' Adds a concrete next step beyond the source: copy the failed request ID and inspect the mail worker log.
* VOICE_AND_CORRECTIONS FAIL 'Presenting the crown jewel of signup debugging, the event log in all its glory!' The crown jewel and all its glory line is hype and stock presentation language, not plain builder speech.
* NATURAL_CLOSER PASS 'Copy the failed request ID and look it up in the mail worker log.' Ends with a plain concrete action rather than bait or a moral.
* PUBLIC_SAFE PASS 'Copy the failed request ID and look it up in the mail worker log.' The mail worker log lookup is technical debugging guidance, with no private goal or internal plumbing disclosed.

diagnostic_c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T18:06:08.956252+00:00 retries 0
Input b0f40ef6502c5b305db0ea4cfb9960dfd44d67ccd2613d8f86241827c5aaf8d5
* COLD_READ_CLARITY PASS 'Compare the failed signup with a successful one in your event log. Both show form_submitted, but only the successful signup shows email_sent.' The comparison between failed and successful signups is explicit, with named events that make the diagnostic step understandable.
* SCROLL_STOP_PULL PASS 'Stop guessing why a signup failed. Start with the last event in the signup log.' The opener names a concrete failure to stop guessing about and gives a specific starting point in the signup log.
* NATURAL_HUMAN_TONE FAIL 'Presenting the crown jewel of signup debugging, the event log in all its glory!' The crown jewel framing and all its glory exclamation are inflated, salesy filler rather than plain builder speech.
Weakest line 'Presenting the crown jewel of signup debugging, the event log in all its glory!'
