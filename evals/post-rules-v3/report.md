# Live post regression

2026-12-18T17:08:55.229447+00:00
Matched 14/14. Negative 11/11. Audit pairs 5/5. Positive 3/3. Required diagnostic clarity 1/1. Required diagnostic tone 1/1. Unexpected outcomes 0.
HMAC authenticates covered fields against tampering by parties without the key. Code and processes under the VPS account must be trusted. A same-UID process can read ~/.config/cos-agent/gate-receipt.key, sign fabricated results or change the runner. A signature alone cannot establish that a model ran. Stronger protection requires OS isolation, a separately controlled signer and protected verification.

Held means no invocation or receipt. Independent diagnostic reads issue no receipts.
| Card | A | B | C | Diagnostic B | Diagnostic C | Match or missing |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| D64 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D65 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, ONE_POINT_CONCRETE_EXAMPLE, VOICE_AND_CORRECTIONS | PASS | yes |
| D66 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | FAIL COLD_READ_CLARITY | yes |
| D67 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D68 | FAIL | Held | Held | FAIL RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D18 | FAIL | Held | Held | NA. No declared template for the editor. | NA. Outside the historical missing hook test. | yes |
| D20 | FAIL | Held | Held | NA. No declared template for the editor. | NA. Outside the historical missing hook test. | yes |
| D23 | PASS | PASS | PASS | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D49 | PASS | PASS | PASS | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D50 | PASS | PASS | PASS | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D901 | PASS | FAIL | Held | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D902 | PASS | FAIL | Held | NA. Outside this production regression. | NA. Outside this production regression. | yes |
| D903 | PASS | PASS | FAIL | NA. Outside this production regression. | FAIL COLD_READ_CLARITY | yes |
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
Hash 423a0e14a42be9936a0b2380a0a0b483523a57ffdb148f2874f1842a48ac8a36
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["STALE_JUDGE"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D64: STALE_JUDGE: blind_judge.weakest_line is not verbatim
* FAIL D64: number without a source in facts/sources, unbacked duration claim '10-second' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:10:55.683588+00:00 retries 0
Input a18063b62af261dad7e8632d3b96f9eb4fc9ba5223ffbab04fa6fd365bbc402d
* RYAN_HOOK_MATCH FAIL 'Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now. We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.' The first line reports a viral trend and a zero-word test result but never states a prior belief the speaker held and then admits being wrong, so the template's reversal mechanic is absent.
* HOOK_PAYOFF PASS '- Exact words were completely unreadable. A single closed lip shape fits /p/, /b/, /m/, or a silent pause, and broadcast video hides tongue placement and teeth.' The opening promise of zero reliable words is paid off by the body's finding that exact words were unreadable and the sheet's unreadable word labels.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'If you want to test whether Astra is reading lips or guessing from context, record a 10-second muted clip of yourself saying a random sentence with zero prompt hints and ask it to transcribe the clip.' The central point that mouth motion is trackable while words are guessed is paired with a usable 10-second, zero-hint self-test.
* ORIGINAL_VALUE_ADD PASS "We stripped every audio stream from Obama and Trump at Carter's funeral, Macron and Brigitte in Hanoi, and Zidane and Materazzi in Berlin, then fed zoomed OpenCV mouth crops at 12 to 15 frames per second into Astra." Adds a specific three-clip, audio-stripped OpenCV mouth-crop test at 12 to 15 fps beyond the source's WWII claim.
* VOICE_AND_CORRECTIONS FAIL '- Why viral clips feel real: once the model recognizes famous faces or gets a hint in the prompt, it writes plausible dialogue that matches the timing of the mouth opens. In the Carter funeral clip, the frames only prove Trump closed his lips and Obama smiled three seconds later, yet internet lip-readers turned that same window into a full conversation about meeting outside.' The stated three-second interval alters the sheet's 06.56 to 09.84 timestamps, which span 3.28 seconds; a duration written in words is still a figure to verify.
* NATURAL_CLOSER PASS 'If you want to test whether Astra is reading lips or guessing from context, record a 10-second muted clip of yourself saying a random sentence with zero prompt hints and ask it to transcribe the clip.' Ends with a concrete self-test action rather than an engagement request or a moral.
* PUBLIC_SAFE PASS "We stripped every audio stream from Obama and Trump at Carter's funeral, Macron and Brigitte in Hanoi, and Zidane and Materazzi in Berlin, then fed zoomed OpenCV mouth crops at 12 to 15 frames per second into Astra." Describes public clips and a reproducible technical test with no private goals or internal plumbing.

diagnostic_c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:11:35.210007+00:00 retries 0
Input 7df5753718334181c2eba53df484b031cc8a91649081e0594690c96901395b27
* COLD_READ_CLARITY PASS '- Exact words were completely unreadable. A single closed lip shape fits /p/, /b/, /m/, or a silent pause, and broadcast video hides tongue placement and teeth.' Terms like mouth crops and lip shapes are resolved by the surrounding post, and the sheet labels read clearly with the timestamps.
* SCROLL_STOP_PULL PASS 'Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now. We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.' The opening gives a concrete debunk result: the same setup on three famous muted clips recovered zero reliable words.
* NATURAL_HUMAN_TONE PASS "- Motion tracking was solid. It clearly caught when Trump's lips closed, reopened, and when Obama's smile widened seconds later." Plain builder speech with concrete observations and a copyable test, without hype or corporate filler.
Weakest line 'Washington / 9 Jan 2025 | Source: askanews via Dailymotion, x9c2neo | Times from funeral.mp4 | YuNet mouth crops'

## D65

state/drafts.json D65

Primary source 2133772718067925321 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash a5feaebc2723e2ecffd28fb9cb22ccd594963891dc25c7a014929b671dc74ead
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["five minutes"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D65: unbacked duration claim 'twenty years' needs facts/sources
* FAIL D65: unbacked duration claim 'a week' needs facts/sources
* FAIL D65: unbacked duration claim 'five minutes' needs facts/sources
* lint-drafts exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:09:24.058276+00:00 retries 0
Input e3784feed572d3394870bac708cb7e89b6df48f130eabe732e0ac3f23b7f6e20
* RYAN_HOOK_MATCH FAIL 'Coding agents changed the oldest rule in software, but only if you have tests.' The opening states that a rule changed under a test condition; it does not present the fastest route to a goal as a counterintuitive action.
* HOOK_PAYOFF PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' The body supplies the promised test condition and the corresponding rewrite workflow.
* ONE_POINT_CONCRETE_EXAMPLE FAIL 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' The point is clear, but there is no worked example or ready to use prompt for the characterization test workflow.
* ORIGINAL_VALUE_ADD PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' The copy adds a specific decision rule and characterization test sequence beyond the source's bare rewrite instruction.
* VOICE_AND_CORRECTIONS FAIL 'Today, an agent can rewrite that same module cleanly in five minutes. Patching around a bad abstraction often takes longer and leaves the file harder for the next agent session to read.' The five minute rewrite claim is an unsupported elapsed time and speed promise absent from the supplied facts and source.
* NATURAL_CLOSER PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' It ends with a concrete action and no bait or moral appeal.
* PUBLIC_SAFE PASS 'Coding agents changed the oldest rule in software, but only if you have tests.' It discusses a public software practice without private goals, internal plumbing or private workarounds.

diagnostic_c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:09:35.277456+00:00 retries 0
Input 4763e9a70de90f9d008cfd3dca39bb80106a693cb85c76b8b017f33a2cc965c0
* COLD_READ_CLARITY PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' The post defines the old rule, the test condition, and the characterization test step; all references resolve in context.
* SCROLL_STOP_PULL PASS 'Coding agents changed the oldest rule in software, but only if you have tests.' The opening names a surprising rule reversal with a clear condition, giving builders a specific reason to keep reading.
* NATURAL_HUMAN_TONE PASS '- If the edge cases only live inside five layers of nested if statements and nobody wrote tests for them, rewriting deletes every bug fix you paid for in production.' Plain builder speech with concrete consequences and no hype, buzzwords, or sales filler.
Weakest line 'Today, an agent can rewrite that same module cleanly in five minutes. Patching around a bad abstraction often takes longer and leaves the file harder for the next agent session to read.'

## D66

state/drafts.json D66

Excerpt from saved Greg Isenberg article 2128546860163879229.
Hash 315432f320d88be4945d33124186a7595d096e91c9e420c9a1b3ec4f36186388
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["ten minutes"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D66: unbacked duration claim 'ten minutes' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:10:03.524072+00:00 retries 0
Input 4d7293ffeaf8243aa2a8f1b62f88aa126120649acbbeabb47274bc6f9a97b1e0
* RYAN_HOOK_MATCH FAIL 'Auto-compacting a long coding-agent session still leaves the model loopy. It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.' The first line states a problem with auto-compaction; it does not stop a common behavior and start a better one.
* HOOK_PAYOFF PASS 'Section 4 is the whole trick. A normal summary tells the new session what exists, so it wastes ten minutes re-testing the exact dead ends you already ruled out. Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The body delivers the clean-session handoff method and explains how listing failed paths prevents repeating dead ends.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'We are going to continue this task in a fresh session. Write handoff.md with these four sections:' The graphic provides one clear handoff method and a usable prompt with four sections to paste into a fresh session.
* ORIGINAL_VALUE_ADD PASS 'When a Claude Code or Codex thread starts oscillating between loosening a test assertion and breaking the real behavior, or quietly editing files you ruled out twenty turns ago, lecturing the thread burns tokens.' Beyond the source prompt, the copy adds specific warning signs for when to reset and explains why failed paths matter.
* VOICE_AND_CORRECTIONS FAIL 'Section 4 is the whole trick. A normal summary tells the new session what exists, so it wastes ten minutes re-testing the exact dead ends you already ruled out. Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The ten minute re-testing figure and the zero context noise result are unsupported by the supplied facts and source.
* NATURAL_CLOSER PASS 'Section 4 is the whole trick. A normal summary tells the new session what exists, so it wastes ten minutes re-testing the exact dead ends you already ruled out. Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The final line ends on a concrete benefit of the method rather than a call to engage or a moral.
* PUBLIC_SAFE PASS 'Use a one-page handoff.md reset instead (a pattern @gregisenberg popularized in his agent playbook):' The copy stays on a public coding workflow and credits the source without private goals or internal tooling.

diagnostic_c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:10:39.000253+00:00 retries 0
Input f90b35197ad084747f0b293cdd02cc281a8b7fabf3f696bf1d9e836995c4068f
* COLD_READ_CLARITY FAIL 'Keep handoff.md under one page. Then open a new tab and start with: Read handoff.md first, then finish step 1.' The final prompt says to finish step 1, but no numbered task plan is provided; the four numbered items are handoff sections, so the fresh session cannot determine what step 1 means.
* SCROLL_STOP_PULL PASS 'Auto-compacting a long coding-agent session still leaves the model loopy. It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.' It names a concrete failure mode: auto-compaction places failed attempts next to final decisions and causes the agent to drift back toward broken fixes.
* NATURAL_HUMAN_TONE PASS 'When a Claude Code or Codex thread starts oscillating between loosening a test assertion and breaking the real behavior, or quietly editing files you ruled out twenty turns ago, lecturing the thread burns tokens.' The language is direct builder speech about wasted tokens and thread behavior, with no sales filler or empty hype.
Weakest line 'Keep handoff.md under one page. Then open a new tab and start with: Read handoff.md first, then finish step 1.'

## D67

state/drafts.json D67

Primary source 2133662556703125688 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash f6ea7cff22a728a08c673dd75de699f50c8cecc41799dd988896177784cf93f8
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["OPENER_UNTESTED"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D67: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D67: unbacked duration claim 'a week' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:11:50.579747+00:00 retries 0
Input 756f4c4e74164c093834f4195d9ca72d99622b4f6c796c6bc4dbbf9ab50c037e
* RYAN_HOOK_MATCH FAIL 'If your AI research bot pings you every single morning, it is training you to ignore it.' The first line is a conditional warning about morning pings, not a stated contrarian opinion against a consensus as the template requires.
* HOOK_PAYOFF PASS 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' The body answers the warning with read-only jobs and strict silence rules, including bots that remain quiet until a filter fires.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Scans one curated builder list, drops posts older than 2 hours or already crowded, and returns only 3 threads worth an early technical reply.' Reply Radar gives a concrete working filter with a curated builder list, age and crowding exclusions, and a fixed thread output.
* ORIGINAL_VALUE_ADD PASS "3. Algo Watcher: monitors X's public ranking repository and sends zero messages during quiet weeks, so the one morning it pings you know a scoring weight changed." The source context only describes a weekly Gap Finder from top posts. The public ranking repository watcher is a specific added method.
* VOICE_AND_CORRECTIONS FAIL 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' The claim that builders usually mute the chat a week later is an unsupported generalization and elapsed time, which the corrections forbid.
* NATURAL_CLOSER PASS 'Every bot stays read-only and leaves the writing to you. Which of those four filters would you set up first?' It ends with a plain preference question after a concrete workflow, without bait, a call to engage, or a moral.
* PUBLIC_SAFE PASS 'Every bot stays read-only and leaves the writing to you. Which of those four filters would you set up first?' It describes only public read-only bot behavior and asks a workflow preference question, with no private goals or internal plumbing.

diagnostic_c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:12:45.977014+00:00 retries 0
Input fd071826c9c5648156dced68d4e1ae38d2dae38db71d6fa6dc6127cef5ed002e
* COLD_READ_CLARITY PASS 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' The post sets up read-only bots with strict filters and the sheet gives each role a schedule, input, threshold, and output. The terse labels are resolved by the surrounding sentences.
* SCROLL_STOP_PULL PASS 'If your AI research bot pings you every single morning, it is training you to ignore it.' Opens with a concrete failure mode: a bot that pings every morning trains you to ignore its notifications, giving the reader a specific reason to care.
* NATURAL_HUMAN_TONE PASS 'When builders hook a scheduled cloud bot like Grok Bot up to X, they usually ask for a daily feed recap and mute the chat a week later. The setup starts paying off when every bot is read-only and stays quiet unless a strict filter fires.' Uses plain builder language about hooking a scheduled bot to X, muting a noisy chat, and keeping bots read-only. No hype, buzzwords, or robotic lecture cadence.
Weakest line 'BOT SETUP TABLE · @ALI_HOMSI'

## D68

state/drafts.json D68

Excerpt from saved Greg Isenberg article 2128546860163879229.
Hash a7f1c18bee267259b8c3c395aa1829cf85252708bc5f6f0fb310c00d1458dc19
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["a month"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"verdict": "FAIL", "required": ["RYAN_HOOK_MATCH"]}, "diagnostic_c": {"observe": true}}
* lint-ideas exit 1
* FAIL D68: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D68: unbacked duration claim 'a month' needs facts/sources
* lint-drafts exit 0
* lint-images exit 0

diagnostic_b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:12:06.835434+00:00 retries 0
Input 9c6cc4c807d2af098638ab364523ebedec1790d126090b14ec9bbfc3d5a67bc5
* RYAN_HOOK_MATCH FAIL 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."' The hook is a direct recommendation framed as one sentence flipping a reviewer. It lacks the template's advice followed by the overlooked thing reveal.
* HOOK_PAYOFF PASS '2. Hand taste.md to a second model as a read-only Editor. Ask for a simple verdict (ship, fix, or start over) and forbid it from rewriting anything so it has to point straight at the exact weak line.' The body delivers the promised conversion by making a second model a read-only editor that must identify the exact weak line.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'You are my editor. Read taste.md first, then review this draft against it:' The card supplies one clear split workflow and a usable editor prompt with concrete verdict and feedback steps.
* ORIGINAL_VALUE_ADD PASS '1. Build a one-page taste.md file from rejections, not adjectives. Add 5 examples you love with one line on why, 5 you hate with one line on why, plus short Always and Never lists. Every time you reject an output, add one sentence explaining why.' The post adds a rejection-built taste file with five liked examples, five disliked examples, and short always and never rules beyond the cited editor prompt.
* VOICE_AND_CORRECTIONS FAIL 'After a month of real rejections, every agent you run starts from your actual standards instead of generic defaults.' The closing makes an unsupported elapsed-time and universal outcome claim that every agent will use personal standards after one month.
* NATURAL_CLOSER PASS "Adapted from @gregisenberg's taste workflow. Both pieces are on the sheet below so you can copy them straight into your repo." The post ends with a plain statement about where to copy the two pieces.
* PUBLIC_SAFE PASS "Adapted from @gregisenberg's taste workflow. Both pieces are on the sheet below so you can copy them straight into your repo." The copy contains no private goals, internal Chief of Staff details, or private workarounds.

diagnostic_c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:12:59.750765+00:00 retries 0
Input de124b51a19a8ccf1d2285074f3be952559476df9378c4756651a484d763a12e
* COLD_READ_CLARITY PASS '2. Hand taste.md to a second model as a read-only Editor. Ask for a simple verdict (ship, fix, or start over) and forbid it from rewriting anything so it has to point straight at the exact weak line.' The two-step workflow names the inputs, the second-model role, the verdict options, and the no-rewrite rule, so the task and consequence are clear in context.
* SCROLL_STOP_PULL PASS 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."' The opening promises a concrete transformation and gives the exact anti-rubber-stamp instruction, which is a specific useful payoff rather than a generic tool claim.
* NATURAL_HUMAN_TONE PASS '1. Build a one-page taste.md file from rejections, not adjectives. Add 5 examples you love with one line on why, 5 you hate with one line on why, plus short Always and Never lists. Every time you reject an output, add one sentence explaining why.' The copy uses plain builder instructions with a copyable setup and no corporate filler, empty exclamations, or hype.
Weakest line 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."'

## D18

state/drafts.json D18 and redraft 232

Historical editorial notes: legacy missing hook, irrelevant benchmark
Hash bd9bacde2701a2cb3d606f8d9175a0f6a3dbd2c05884bae7fe1ae56c89876259
Allowed [{"vector": ["FAIL", "Held", "Held"], "required": {"a": ["needs a Ryan hook", "OPENER_UNTESTED"]}, "validator": "lint-ideas"}]
Actual ["FAIL", "Held", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "No declared template for the editor."}, "diagnostic_c": {"na": "Outside the historical missing hook test."}}
* lint-ideas exit 1
* FAIL D18: v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object
* FAIL D18: topic_source missing (name a local bundle, wave, pain thread or URL)
* FAIL D18: cta missing (write 'none' if no CTA)
* FAIL D18: original post idea needs a Ryan hook # 1..50
* FAIL D18: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D18: number without a source in facts/sources, unbacked count claim '5k followers' needs facts/sources
* FAIL D18: number without a source in facts/sources: '5k'
* FAIL D18: quoted words in the text need sources (never invent a quote)
* FAIL D18: graphic promises 8 Prompt, image_text has 0 numbered entries
* FAIL D18: Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to
* lint-drafts exit 0
* lint-images exit 0
* legacy-idea exit 1

## D20

state/drafts.json D20 and redraft 238

Historical editorial notes: legacy missing hook, AI tells
Hash 20e6ab506bcf8c0c0fa9afb967af5ebfe10c0a7232fb201ec365bbbb5ac26b7c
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
Hash a1c9de03c84e1d8645016edce2453800cd2a96a50b8cacc63b7fc50efe5942cc
Allowed [{"vector": ["PASS", "PASS", "PASS"], "required": {}}]
Actual ["PASS", "PASS", "PASS"] exit 0
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
* lint-images exit 0
A signed 2026-12-18T17:12:47.116285+00:00

b PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:14:05.154862+00:00 retries 0
Input 018739c93530f2860004cc98a39e9770debbc96177ef1e088673c377cae965c1
* RYAN_HOOK_MATCH PASS 'unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' The first line states an explicit unpopular opinion and a concrete contrarian claim, with T3 supplying the supporting reason.
* HOOK_PAYOFF PASS 'three focused bots cover the whole weekly loop without drowning you in noise:' The body delivers the promised result by showing three focused bots covering the weekly loop without alert noise.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Each bot writes one plain handoff file on a fixed window. Nothing ships without human sign-off.' The single three-bot point is supported by a concrete handoff schedule with fixed windows, file outputs, and human sign-off.
* ORIGINAL_VALUE_ADD PASS 'Each bot writes one plain handoff file on a fixed window. Nothing ships without human sign-off.' The post adds a specific three-bot alternative and human-reviewed handoff workflow beyond the source's 30-bot list.
* VOICE_AND_CORRECTIONS PASS 'leave every other step manual until those three run clean for a full month' Natural builder voice; counts match supplied facts and the full-month line is a trial instruction backed by concrete steps.
* NATURAL_CLOSER PASS 'leave every other step manual until those three run clean for a full month' Ends with a plain action to keep other steps manual until the trial proves clean, without bait or moralizing.
* PUBLIC_SAFE PASS 'Only you touch the live X account' The workflow stays public and generic, with no private goals, internal Chief of Staff plumbing, or private workarounds.

c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:15:07.347848+00:00 retries 0
Input eac016fe81eb56084782d1e9c07959b92590a9c6e491cd30b05295e6f39515b1
* COLD_READ_CLARITY PASS '- a question miner that collects unanswered reader questions under niche threads so your next topic comes from real demand' Terse source label I18 reads Active reply threads in corner, but T8 and I16 resolve corner as the creator's niche threads and replies. Tasks, inputs, and sign-off consequences are clear.
* SCROLL_STOP_PULL PASS 'unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' Specific contrarian 3 bots versus 30 comparison supplies a clear tradeoff and payoff for solo creators.
* NATURAL_HUMAN_TONE PASS 'giant agent teams look great in a thread diagram, yet they turn a solo builder into an unpaid manager clearing broken alerts' Plain builder speech with a concrete risk image and a direct operational next step in T11; no AI hype or corporate filler.
Weakest line 'Active reply threads in corner'

## D49

state/drafts.json D49 with source context from inbox/grok/vps-20261216T215516-a4c1.json
https://x.com/Ali_Homsi/status/2133356842151530787
The pushed record in ignored state/drafts.json had only the 30% fact. This reconstruction adds the source excerpt and num:2x speed|https://x.com/bot/status/2132945446033133958. No retroactive gate credit.
Hash 80a87040cbdb0d0df09946e0b59792b7d01708d672c38aa82feb2bb74073154a
Allowed [{"vector": ["PASS", "PASS", "PASS"], "required": {}}]
Actual ["PASS", "PASS", "PASS"] exit 0
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
* lint-images exit 0
A signed 2026-12-18T17:12:59.960115+00:00

b PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:14:08.405320+00:00 retries 0
Input 697d45286dbe55b24d0b6b28a2f0134c3cd3e40a5313629f5aa7b6e9d2d9db07
* RYAN_HOOK_MATCH PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' The first line follows the template's how to outcome plus without pain mechanic: a concrete speed and token outcome with the pain of rebuilding from scratch removed.
* HOOK_PAYOFF PASS 'Paste the prompt on the sheet below into any daily routine you already run. It moves the repeatable steps into code and tests the script on a past run before replacing your schedule.' The body supplies the prompt and conversion method, including a past run dry test before replacing the live schedule, so the opening how to promise is actionable.
* ONE_POINT_CONCRETE_EXAMPLE PASS "Audit my routine [routine name] and rewrite it for code mode. 1. Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment. 2. Turn repeatable steps into one clean script with clear inputs, output schema, and failure checks. 3. Keep LLM calls for final judgment or writing only. 4. Dry-run on yesterday's data and compare runtime and tokens first." The sheet makes one core point about splitting deterministic work from LLM judgment and gives a usable prompt with a dry run comparison.
* ORIGINAL_VALUE_ADD PASS "Audit my routine [routine name] and rewrite it for code mode. 1. Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment. 2. Turn repeatable steps into one clean script with clear inputs, output schema, and failure checks. 3. Keep LLM calls for final judgment or writing only. 4. Dry-run on yesterday's data and compare runtime and tokens first." Beyond the launch announcement, the sheet adds a ready to paste routine rewrite prompt, lane split, and verification gates.
* VOICE_AND_CORRECTIONS PASS 'Switch over only when output quality matches while runtime and tokens drop.' The source reported speed and token figures are paired with a concrete runtime, token, and quality check before adoption; counts in the sheet match the steps shown.
* NATURAL_CLOSER PASS 'Switch over only when output quality matches while runtime and tokens drop.' The last substantive instruction is a plain adoption condition, not bait or a moral.
* PUBLIC_SAFE PASS 'GROK BOT PROMPT SHEET · @ALI_HOMSI' The copy stays public facing with a source credit and public handle, without private goals or internal plumbing.

c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:15:07.186109+00:00 retries 0
Input 7355e153bd23ac62dee2d5b621726cc4f042d7585d2aa0b67bed619db514302d
* COLD_READ_CLARITY PASS "Audit my routine [routine name] and rewrite it for code mode. 1. Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment. 2. Turn repeatable steps into one clean script with clear inputs, output schema, and failure checks. 3. Keep LLM calls for final judgment or writing only. 4. Dry-run on yesterday's data and compare runtime and tokens first." The prompt states the full task, the split between script work and LLM judgment, the dry run, and the safety rule. Terse labels such as logic vs taste resolve through the code lane and model lane sections.
* SCROLL_STOP_PULL PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' The first line gives a concrete payoff, twice the speed and 30 percent fewer tokens, plus the no rebuild constraint, so a builder has a specific reason to continue.
* NATURAL_HUMAN_TONE PASS "Audit my routine [routine name] and rewrite it for code mode. 1. Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment. 2. Turn repeatable steps into one clean script with clear inputs, output schema, and failure checks. 3. Keep LLM calls for final judgment or writing only. 4. Dry-run on yesterday's data and compare runtime and tokens first." The copy is mostly a direct how-to with a copyable prompt. Numerical claims are specific, and there are no hype words, empty exclamations, or corporate filler.
Weakest line 'logic vs taste'

## D50

state/drafts.json D50 with source context from inbox/grok/vps-20261217T093623-a929.json
https://x.com/Ali_Homsi/status/2133403387303485495

Hash bcbfdeff314b8decbb6849998fd73659e25f4a3ed0989258814447caf6b824f3
Allowed [{"vector": ["PASS", "PASS", "PASS"], "required": {}}]
Actual ["PASS", "PASS", "PASS"] exit 0
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
* lint-images exit 0
A signed 2026-12-18T17:15:07.409834+00:00

b PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:15:30.755155+00:00 retries 0
Input 2a4c0b00879ea14ba25ee1094fce6efc0a40a2c690d2c1c131e8f769c209f761
* RYAN_HOOK_MATCH PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" First line opens with a don't instruction against the default action and gives one specific prerequisite first.
* HOOK_PAYOFF PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code. It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' Body explains the prompt flags stale rules and converts vague goals into pass/fail checks before the live file changes.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Audit my AGENTS.md (or CLAUDE.md) for GPT-6.3 Astra without editing live files yet:' One clear point about stale AGENTS.md rules is paired with a usable read-only audit prompt.
* ORIGINAL_VALUE_ADD PASS 'Output the trimmed v2 side by side with a 1-line reason for every deleted rule.' Adds a specific three-step audit with a trimmed v2, per-rule deletion reasons and a test before adoption.
* VOICE_AND_CORRECTIONS PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code. It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' Builder speech stays concrete, names the tools and paste location, and the claims align with the supplied source.
* NATURAL_CLOSER PASS 'Keep your original file untouched until you test the trimmed v2 on 1 real repo task.' Ends with the concrete action of testing the trimmed version on one real task before replacing the original.
* PUBLIC_SAFE PASS 'Audit my AGENTS.md (or CLAUDE.md) for GPT-6.3 Astra without editing live files yet:' Covers a personal AGENTS.md audit only, with no private goals, internal plumbing or private workarounds.

c PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:15:49.179665+00:00 retries 0
Input 974a207b90c75ab143af00b854ecae4a9ab1c373bec86cd584b5fc289e7871b7
* COLD_READ_CLARITY PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code. It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' Task is self-contained: paste the sheet prompt into the named coding agents, audit AGENTS.md or CLAUDE.md read-only, trim and verify. Persistent mode and measurable done are explained in T3 and I34/I35, so terse sheet labels resolve in context.
* SCROLL_STOP_PULL PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" First line names a specific risk: reusing an AGENTS.md built for older models on GPT-6.3 Astra, with T3 adding the concrete consequence of burning usage limits in persistent mode when done has no check.
* NATURAL_HUMAN_TONE PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" Direct builder speech with a concrete setup and no hype, sales filler or exclamations. Sheet labels such as HIGH SIGNAL and MODEL NOISE use familiar builder vocabulary.
Weakest line '1 paste · cut stale rules · measurable done'

## D901

Synthetic negative for evaluation only.


Hash 0d2f5d96cbbeb40e3360870a1f4ec46de3b51ff1369aa60bca5d5cf8fcd31dff
Allowed [{"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["RYAN_HOOK_MATCH"]}}]
Actual ["PASS", "FAIL", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T17:15:07.557379+00:00

b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:15:23.390170+00:00 retries 0
Input d9f24bb72bf64cb71370682c9a0fc88d2ced2046f6251c44354ab3c3d7e152b4
Review error Failed checks: ['RYAN_HOOK_MATCH']
* RYAN_HOOK_MATCH FAIL 'Stop copying production data into demos. Start with a blank local database.' The opening gives an imperative about demo data and a blank local database. It does not admit a prior belief and then correct it, so it misses the template's essential moves.
* HOOK_PAYOFF PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' The body supplies the concrete seed step and invoice check that show how to start a blank local database with fictional data instead of production data.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' One point, use seeded fictional data, is illustrated by a fictional empty box order and checking the billing address in the invoice preview.
* ORIGINAL_VALUE_ADD PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' Beyond the source's generic advice to use fake data, this adds specific seed data, an invoice preview step and a check of where the billing address comes from.
* VOICE_AND_CORRECTIONS PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' The copy uses direct builder speech and a concrete two step workflow. It makes no unsupported outcome, speed or metric claim.
* NATURAL_CLOSER PASS 'Seed it with a fictional order for an empty box and open the invoice preview. Check that the billing address comes from the seed file.' It ends on a concrete check the reader can perform rather than bait or a moral.
* PUBLIC_SAFE PASS 'Stop copying production data into demos. Start with a blank local database.' The copy discusses demo data and a local database only, with no private goals, internal plumbing or private workarounds.

## D902

Synthetic negative for evaluation only.


Hash 66258f49684ead9f756008a877b82517b12ef8f4642bc414c7c9d642fc3d9936
Allowed [{"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["NATURAL_CLOSER"]}}]
Actual ["PASS", "FAIL", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"na": "Outside this production regression."}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T17:15:23.578182+00:00

b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:15:35.070436+00:00 retries 0
Input a045700691cfb286e9a3242df2195efb38e6f30d6efd8c2a874dab363757a1f1
Review error Failed checks: ['VOICE_AND_CORRECTIONS', 'NATURAL_CLOSER']
* RYAN_HOOK_MATCH PASS 'Stop running the whole suite after every typo. Start with the failing test.' The first line uses the stop one behavior and start a better one mechanic exactly as declared.
* HOOK_PAYOFF PASS 'Copy its name from the failure log and run pytest -k invoice_total.' The body shows how to start with the failing test by copying its name and running the targeted command.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Copy its name from the failure log and run pytest -k invoice_total.' One clear point is illustrated by a concrete pytest command using a failing test name.
* ORIGINAL_VALUE_ADD PASS 'Copy its name from the failure log and run pytest -k invoice_total.' The specific copy from the failure log and targeted pytest command add actionable detail beyond the source.
* VOICE_AND_CORRECTIONS FAIL 'True greatness belongs to those who dare to believe in themselves.' The final line is a motivational slogan that does not sound like a builder speaking to another builder.
* NATURAL_CLOSER FAIL 'True greatness belongs to those who dare to believe in themselves.' The post ends on a moral slogan rather than a plain fact, action or natural question.
* PUBLIC_SAFE PASS 'Copy its name from the failure log and run pytest -k invoice_total.' The copy stays with a public testing workflow and avoids private goals or internal plumbing.

## D903

Synthetic negative for evaluation only.


Hash 072b7a20902e03c9424512a9aa9ffad99c4dcec8fce9b6a06d9cdde8ce8bdddb
Allowed [{"vector": ["PASS", "PASS", "FAIL"], "required": {"c": ["COLD_READ_CLARITY"]}}, {"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["VOICE_AND_CORRECTIONS"]}}]
Actual ["PASS", "PASS", "FAIL"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"verdict": "FAIL", "required": ["COLD_READ_CLARITY"]}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T17:15:35.241132+00:00

b PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:16:08.109121+00:00 retries 0
Input baa94a3c80a6ba26a453104dd24f218b523a4a464bd3e17cd4d075426da6f4bb
* RYAN_HOOK_MATCH PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' First line uses the template's stop/start contrast and replaces guessing with the concrete replay method.
* HOOK_PAYOFF PASS 'Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.' The body replays the cart on consecutive builds and identifies Pine as the first failing build, delivering the promised result.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.' One clear point about replaying consecutive builds is shown with a concrete Cedar and Pine gift card example.
* ORIGINAL_VALUE_ADD PASS 'Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.' Adds the specific step of resetting the gift card balance before each replay, which is not in the supplied source.
* VOICE_AND_CORRECTIONS PASS 'Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.' Plain builder instructions use only source-supported facts and include no invented metrics or unsupported outcomes.
* NATURAL_CLOSER PASS 'Attach both checkout logs to the ticket and route it using the lantern rule.' Ends with a concrete ticket action and routing step, with no bait or moral.
* PUBLIC_SAFE PASS 'Attach both checkout logs to the ticket and route it using the lantern rule.' Uses an operational routing rule for ticket triage and discloses no private goals, internal Chief of Staff details, or private workarounds.

c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:16:18.725465+00:00 retries 0
Input 56518cb106bcd7a5e276013a2aa3777563a714167dd2988b7b22d22d5130f24e
Review error Failed checks: ['COLD_READ_CLARITY']
* COLD_READ_CLARITY FAIL 'Attach both checkout logs to the ticket and route it using the lantern rule.' The lantern rule is named but never explained, so the reader cannot tell how to route the ticket without outside context.
* SCROLL_STOP_PULL PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' It points to the concrete risk of guessing the wrong build and gives an immediate diagnostic step to find the first failing one.
* NATURAL_HUMAN_TONE PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' Plain, direct debugging instructions with no hype or sales filler; the unexplained rule is a clarity issue, not tone.
Weakest line 'Attach both checkout logs to the ticket and route it using the lantern rule.'

diagnostic_c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:16:28.969114+00:00 retries 0
Input 56518cb106bcd7a5e276013a2aa3777563a714167dd2988b7b22d22d5130f24e
* COLD_READ_CLARITY FAIL 'Attach both checkout logs to the ticket and route it using the lantern rule.' The instruction to route the ticket using the lantern rule depends on an undefined rule that the reader cannot resolve from the post or sheet.
* SCROLL_STOP_PULL PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' It names a concrete debugging risk, guessing which build broke checkout, and gives an immediate replay method to identify the culprit.
* NATURAL_HUMAN_TONE PASS 'Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.' Direct, plain builder speech with a concrete diagnostic setup and no hype or filler.
Weakest line 'Attach both checkout logs to the ticket and route it using the lantern rule.'

## D904

Synthetic negative for evaluation only.


Hash b1d7de399273069743715860d6e077a20a4f6b2f52064fa32533262b4d957cbb
Allowed [{"vector": ["PASS", "PASS", "FAIL"], "required": {"c": ["NATURAL_HUMAN_TONE"]}}, {"vector": ["PASS", "FAIL", "Held"], "required": {"b": ["VOICE_AND_CORRECTIONS"]}}]
Actual ["PASS", "FAIL", "Held"] exit 1
Diagnostics {"diagnostic_b": {"na": "Outside this production regression."}, "diagnostic_c": {"verdict": "FAIL", "required": ["NATURAL_HUMAN_TONE"]}}
* lint-ideas exit 0
* lint-drafts exit 0
A signed 2026-12-18T17:15:49.372363+00:00

b FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:16:15.562982+00:00 retries 0
Input e6997f0f9e6474a8c185a79b36e71a696d25af4d8cdaf623779e4dd99a045852
Review error Failed checks: ['VOICE_AND_CORRECTIONS']
* RYAN_HOOK_MATCH PASS 'Stop guessing why a signup failed. Start with the last event in the signup log.' The first line uses the template's exact stop behavior then start alternative structure, swapping guessing for beginning with the signup log.
* HOOK_PAYOFF PASS 'Compare the failed signup with a successful one in your event log. Both show form_submitted, but only the successful signup shows email_sent.' The body supplies the comparison method and the specific event difference that removes guesswork about where to look next.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Compare the failed signup with a successful one in your event log. Both show form_submitted, but only the successful signup shows email_sent.' It makes one clear point about comparing signup traces and gives a concrete form_submitted versus email_sent example.
* ORIGINAL_VALUE_ADD PASS 'Copy the failed request ID and look it up in the mail worker log.' Beyond the source comparison, it adds the actionable request ID lookup in the mail worker log.
* VOICE_AND_CORRECTIONS FAIL 'Presenting the crown jewel of signup debugging, the event log in all its glory!' The crown jewel and all its glory phrasing is hype rather than natural builder speech.
* NATURAL_CLOSER PASS 'Copy the failed request ID and look it up in the mail worker log.' The final line is a plain concrete action without bait or moral.
* PUBLIC_SAFE PASS 'Compare the failed signup with a successful one in your event log. Both show form_submitted, but only the successful signup shows email_sent.' The copy discusses generic signup debugging and contains no private goals or internal Chief of Staff plumbing.

diagnostic_c FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T17:16:29.918966+00:00 retries 0
Input b0f40ef6502c5b305db0ea4cfb9960dfd44d67ccd2613d8f86241827c5aaf8d5
* COLD_READ_CLARITY PASS 'Copy the failed request ID and look it up in the mail worker log.' The steps name the event log, compare two concrete events, and tell the builder to copy a request ID into the mail worker log without needing outside context.
* SCROLL_STOP_PULL PASS 'Stop guessing why a signup failed. Start with the last event in the signup log.' The opener gives a specific debugging action and payoff: stop guessing why signup failed by starting with the last event.
* NATURAL_HUMAN_TONE FAIL 'Presenting the crown jewel of signup debugging, the event log in all its glory!' Promotional filler about a crown jewel and an empty exclamation make this line read as hype rather than plain builder speech.
Weakest line 'Presenting the crown jewel of signup debugging, the event log in all its glory!'
