# Live post regression

Audit 5/5 (100%). Negative at A 2/2 (100%). Positive 3/3 (100%). Negative at B 2/2 (100%). Negative at C 1/1 (100%). All negative 10/10 (100%). Unexpected outcomes 0. Exit 0.

Held indicates production stopped. Diagnostic columns list failed checks from independent live reads. They issue no receipts.

| Card | Expected | A | B | C | Result | Diagnostic B | Diagnostic C | Match |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| D64 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH | PASS | yes |
| D65 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, ONE_POINT_CONCRETE_EXAMPLE, VOICE_AND_CORRECTIONS | PASS | yes |
| D66 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS, NATURAL_CLOSER | PASS | yes |
| D67 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D68 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D18 | FAIL | FAIL | Held | Held | FAIL | n/a | n/a | yes |
| D20 | FAIL | FAIL | Held | Held | FAIL | n/a | n/a | yes |
| D23 | PASS | PASS | PASS | PASS | PASS | n/a | n/a | yes |
| D49 | PASS | PASS | PASS | PASS | PASS | n/a | n/a | yes |
| D50 | PASS | PASS | PASS | PASS | PASS | n/a | n/a | yes |
| D901 | FAIL | PASS | FAIL | Held | FAIL | n/a | n/a | yes |
| D902 | FAIL | PASS | FAIL | Held | FAIL | n/a | n/a | yes |
| D903 | FAIL | PASS | PASS | FAIL | FAIL | n/a | n/a | yes |

## Context

Rule text only, rounded up at four characters per token. Excludes variable copy and source data.

| Stage | Files | Lines | Words | Est. tokens |
| :--- | ---: | ---: | ---: | ---: |
| Legacy comparison | 17 | 2663 | 58367 | 100893 |
| graphic-sheet | 5 | 169 | 1207 | 1891 |
| original-text | 5 | 169 | 1206 | 1876 |
| quote-post | 5 | 169 | 1222 | 1898 |
| thread | 5 | 169 | 1219 | 1887 |
| Hook | 1 | 72 | 740 | 1085 |
| Editor | 4 | 97 | 906 | 1437 |
| Reader | 1 | 5 | 278 | 445 |

## D64

state/drafts.json D64

Primary source 2133661006845079647 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash 423a0e14a42be9936a0b2380a0a0b483523a57ffdb148f2874f1842a48ac8a36
Opening Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now. We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.
Template 3. I'll be honest: I thought [belief]. I was wrong.
Expected checks STALE_JUDGE, RYAN_HOOK_MATCH
* FAIL D64: STALE_JUDGE: blind_judge.weakest_line is not verbatim

Gate DIAGNOSTIC B FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:06:56.763319+00:00
* RYAN_HOOK_MATCH FAIL 'Everyone is posting viral GPT-6.3 Astra lip-reading transcripts right now.' The first line reports a trend and then a negative result. It omits the template's honest admission of a prior belief and explicit correction.
* HOOK_PAYOFF PASS 'Exact words were completely unreadable.' The body explains the opening's zero reliable words result with mouth shape and timing evidence.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'record a 10-second muted clip of yourself saying a random sentence with zero prompt hints and ask it to transcribe the clip.' One clear point about unreliable lip reading is paired with a concrete example and usable self-test prompt.
* ORIGINAL_VALUE_ADD PASS 'We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.' Adds a firsthand three clip test, failure mode explanation, and self-test prompt beyond the source excerpt's WWII claim.
* VOICE_AND_CORRECTIONS PASS "It clearly caught when Trump's lips closed, reopened, and when Obama's smile widened seconds later." The voice is concrete builder speech with timing supported by the image. No lecture appears, and the trial length is framed as a proposed action.
* NATURAL_CLOSER PASS 'If you want to test whether Astra is reading lips or guessing from context, record a 10-second muted clip of yourself saying a random sentence with zero prompt hints and ask it to transcribe the clip.' Ends with a plain, optional test action and no bait or moral.
* PUBLIC_SAFE PASS 'record a 10-second muted clip of yourself saying a random sentence with zero prompt hints' The public copy contains no private goals, internal plumbing, or private workarounds.

Gate DIAGNOSTIC C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:07:48.730414+00:00
* COLD_READ_CLARITY PASS 'A single closed lip shape fits /p/, /b/, /m/, or a silent pause, and broadcast video hides tongue placement and teeth.' The technical terms are standard builder vocabulary, the method and inputs are stated, and the sheet labels are resolved by the rows and post.
* SCROLL_STOP_PULL PASS 'We ran the exact same mouth-tracking setup on 3 famous muted clips and recovered zero reliable words.' The opening delivers a specific surprising result that directly challenges viral lip-reading claims.
* NATURAL_HUMAN_TONE PASS 'Here is what it got right versus where it hit a wall:' The copy uses plain builder phrasing and concrete observations without hype, sales filler, or robotic lecturing.
Weakest line 'One lip closure, followed by a wider opening. The smile starts 3 seconds later (06.56 s to 09.84 s).'

## D65

state/drafts.json D65

Primary source 2133772718067925321 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash a5feaebc2723e2ecffd28fb9cb22ccd594963891dc25c7a014929b671dc74ead
Opening Coding agents changed the oldest rule in software, but only if you have tests.
Template 12. ★ The fastest way to [goal] is [counterintuitive action].
Expected checks five minutes, RYAN_HOOK_MATCH
* FAIL D65: unbacked spelled claim 'twenty years' needs facts/sources
* FAIL D65: unbacked spelled claim 'a week' needs facts/sources
* FAIL D65: unbacked spelled claim 'five minutes' needs facts/sources

Gate DIAGNOSTIC B FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:05:39.696104+00:00
* RYAN_HOOK_MATCH FAIL 'Coding agents changed the oldest rule in software' The first line asserts a conditional rule change, not the fastest way to a goal through a counterintuitive action.
* HOOK_PAYOFF PASS 'If your test suite already covers the ugly edge cases, delete the tangled module and rewrite it from a clean spec.' The body delivers the conditional change promised by the opening and shows the action to take.
* ONE_POINT_CONCRETE_EXAMPLE FAIL 'five layers of nested if statements' There is one clear rule, but the nested-if scenario is not a worked example or a pasteable prompt.
* ORIGINAL_VALUE_ADD PASS 'Write the characterization tests against the ugly behavior first.' Adds a test coverage condition and a concrete characterization test step beyond the cited rewrite advice.
* VOICE_AND_CORRECTIONS FAIL 'rewriting a messy legacy module took a week' Unsupported duration and speed claims appear without source support, violating the corrections against unsupported durations and benefits.
* NATURAL_CLOSER PASS 'Write the characterization tests against the ugly behavior first.' Ends on a plain action without bait or a moral.
* PUBLIC_SAFE PASS 'Then let the agent burn the old file down and rebuild it clean.' Contains generic technical advice with no private goals, internal plumbing, or private workarounds.

Gate DIAGNOSTIC C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:05:56.718458+00:00
* COLD_READ_CLARITY PASS 'For twenty years, "never rewrite working code" made sense' The first line's claim is resolved immediately by naming the old rule and explaining when it applies.
* SCROLL_STOP_PULL PASS 'Coding agents changed the oldest rule in software, but only if you have tests.' It presents a surprising claim and a concrete condition that determines whether the payoff or risk applies.
* NATURAL_HUMAN_TONE PASS 'Write the characterization tests against the ugly behavior first. Then let the agent burn the old file down and rebuild it clean.' The copy uses direct builder language and a concrete procedure without hype or corporate filler.
Weakest line 'Coding agents changed the oldest rule in software, but only if you have tests.'

## D66

state/drafts.json D66

Excerpt from saved Greg Isenberg article 2128546860163879229.
Hash 315432f320d88be4945d33124186a7595d096e91c9e420c9a1b3ec4f36186388
Opening Auto-compacting a long coding-agent session still leaves the model loopy. It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.
Template 10. Stop [common behavior]. Start [better one].
Expected checks ten minutes, RYAN_HOOK_MATCH
* FAIL D66: unbacked spelled claim 'ten minutes' needs facts/sources

Gate DIAGNOSTIC B FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:05:50.900080+00:00
* RYAN_HOOK_MATCH FAIL 'Auto-compacting a long coding-agent session still leaves the model loopy.' The first line states a problem with auto-compaction. It does not name a common behavior to stop and a better behavior to start.
* HOOK_PAYOFF PASS 'Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The body delivers the promised reset with a one-page handoff that captures failed paths and starts a clean session.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Write handoff.md with these four sections:' The copy makes one clear point, and the image supplies a pasteable prompt with four named sections.
* ORIGINAL_VALUE_ADD PASS 'Reset as soon as the agent repeats a rejected fix, forgets an early rule, or edits files out of scope.' The source gives the handoff outline. The copy adds concrete reset triggers and operational steps beyond it.
* VOICE_AND_CORRECTIONS FAIL 'so it wastes ten minutes re-testing the exact dead ends you already ruled out.' The voice is direct, but the unsupported ten-minute duration violates the rule against unsupported durations.
* NATURAL_CLOSER FAIL 'Listing failed paths explicitly lets the fresh agent start at zero context noise without repeating your mistakes.' The copy closes on a summary benefit promise, not a plain fact, concrete action, or natural question.
* PUBLIC_SAFE PASS 'Close the old tab, open a clean session, and point it straight at handoff.md.' The workflow uses public tools and generic files. It contains no private goals or internal plumbing.

Gate DIAGNOSTIC C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:07:51.232023+00:00
* COLD_READ_CLARITY PASS 'Write handoff.md with these four sections:' The handoff inputs and reset sequence are explicit; the new session prompt points to that file and step 1 reads as the first unfinished item, while RUN CHECK is only a clumsy decorative tag.
* SCROLL_STOP_PULL PASS 'It compresses your failed attempts right next to your final decisions, so the agent keeps drifting back toward broken fixes.' Gives a concrete, counterintuitive failure of auto-compaction and the resulting risk of the agent returning to broken fixes, which earns a stop.
* NATURAL_HUMAN_TONE PASS 'lecturing the thread burns tokens' Plain builder phrasing and a concrete workflow throughout, with no hype or sales filler.
Weakest line '01 · RUN CHECK'

## D67

state/drafts.json D67

Primary source 2133662556703125688 from saved Dec 18 bundle vps-20261218T053204-d9fb. Dash punctuation normalized.
Hash f6ea7cff22a728a08c673dd75de699f50c8cecc41799dd988896177784cf93f8
Opening If your AI research bot pings you every single morning, it is training you to ignore it.
Template 8. Unpopular opinion: [claim against consensus]. [1-3 lines why.]
Expected checks OPENER_UNTESTED, RYAN_HOOK_MATCH
* FAIL D67: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D67: unbacked spelled claim 'a week' needs facts/sources

Gate DIAGNOSTIC B FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:05:56.424327+00:00
* RYAN_HOOK_MATCH FAIL 'If your AI research bot pings you every single morning, it is training you to ignore it.' The first line is a conditional warning, not a declared unpopular opinion with the template's claim against consensus and supporting why.
* HOOK_PAYOFF PASS 'Give each bot one strict filter and a silence rule so it hands you raw signal instead of noisy summaries.' The body and graphic turn the hook about noisy morning pings into a concrete silence rule and filtered raw signal.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Reply Radar: skips crowded timelines and wakes up only when an active builder posts something fresh enough for an early technical reply to get read.' One clear point about narrow read-only filters is supported by concrete bot specs, including the Reply Radar timing and crowding rule.
* ORIGINAL_VALUE_ADD PASS 'Save Audit: stops optimizing for empty impressions by measuring which of your own posts earned bookmarks per like.' It adds specific read-only filters, silence rules, algorithm monitoring, and a bookmark per like audit beyond the cited gap finder source.
* VOICE_AND_CORRECTIONS FAIL 'they usually ask for a daily feed recap and mute the chat a week later.' The tone is builder natural, but the broad behavior claim with a one week duration lacks source evidence, contrary to the corrections rule against unsupported durations and vague benefits.
* NATURAL_CLOSER PASS 'Which of those four filters would you set up first?' A plain, genuine question about the four options with no bait or moral.
* PUBLIC_SAFE PASS 'Every bot stays read-only and leaves the writing to you.' It shares a public tool setup and credit without private goals, internal Chief of Staff plumbing, or private workarounds.

Gate DIAGNOSTIC C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:07:00.224280+00:00
* COLD_READ_CLARITY PASS 'Scans one curated builder list, drops posts older than 2 hours or already crowded' The post and sheet together name each bot task and input. The shortened labels are clear in context.
* SCROLL_STOP_PULL PASS 'If your AI research bot pings you every single morning, it is training you to ignore it.' It opens with a concrete risk: notification fatigue makes every daily ping ignorable.
* NATURAL_HUMAN_TONE PASS 'Every bot stays read-only and leaves the writing to you.' The copy uses plain builder speech and direct instructions without hype or corporate filler.
Weakest line 'Scans one curated builder list'

## D68

state/drafts.json D68

Excerpt from saved Greg Isenberg article 2128546860163879229.
Hash a7f1c18bee267259b8c3c395aa1829cf85252708bc5f6f0fb310c00d1458dc19
Opening One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."
Template 17. ★ [Advice]. That's the [thing] no one talks about.
Expected checks a month, RYAN_HOOK_MATCH
* FAIL D68: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D68: unbacked spelled claim 'a month' needs facts/sources

Gate DIAGNOSTIC B FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:06:37.101704+00:00
* RYAN_HOOK_MATCH FAIL 'One sentence turns an AI reviewer from a yes-man into a real editor' The first line leads with a transformation claim and a quoted sentence. It does not give an advice statement followed by a claim about the thing no one talks about.
* HOOK_PAYOFF PASS 'Do not rewrite anything. Quote the line and name the rule it breaks.' The body supplies the quoted sentence from the hook and explains the read-only second-model editor that gives a verdict and points to the weak line.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'You are my editor. Read taste.md first, then review this draft against it:' The copy makes one clear point about rejection-built taste and a read-only editor, and the image provides a copyable prompt.
* ORIGINAL_VALUE_ADD PASS 'Build a one-page taste.md file from rejections, not adjectives.' Beyond the cited editor prompt, the copy adds a one-page taste file built from rejections, with loved and hated examples and Always and Never lists.
* VOICE_AND_CORRECTIONS FAIL 'After a month of real rejections, every agent you run starts from your actual standards instead of generic defaults.' The voice is builderlike, but the elapsed month and sweeping benefit are unsupported by the source context and violate the correction rules.
* NATURAL_CLOSER PASS 'Both pieces are on the sheet below so you can copy them straight into your repo.' The ending gives a plain fact and a concrete action without bait or a moral.
* PUBLIC_SAFE PASS 'Build a one-page taste.md file from rejections, not adjectives.' The workflow is public and generic, with no private goals, internal plumbing, or private workarounds.

Gate DIAGNOSTIC C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:07:37.740785+00:00
* COLD_READ_CLARITY PASS 'Read taste.md first, then review this draft against it:' The post and sheet define the two inputs, verdict options, and quote plus rule requirement. No instruction depends on missing context.
* SCROLL_STOP_PULL PASS 'One sentence turns an AI reviewer from a yes-man into a real editor: "Do not rewrite anything. Quote the line and name the rule it breaks."' The opener pairs a concrete reviewer change with a specific constraint and payoff. The model cannot smooth the draft and must point to the weak line and broken rule.
* NATURAL_HUMAN_TONE PASS 'Split the job into two plain pieces instead:' The copy uses direct practical instructions and plain builder vocabulary. It avoids hype, sales filler, and lecture cadence.
Weakest line 'Everyone has access to the same frontier models now.'

## D18

state/drafts.json D18 and redraft 232

Historical editorial notes: legacy missing hook, irrelevant benchmark
Hash bd9bacde2701a2cb3d606f8d9175a0f6a3dbd2c05884bae7fe1ae56c89876259
Opening steal my grok bot prompt to audit your x profile against accounts under 5k
Expected checks needs a Ryan hook, OPENER_UNTESTED
* FAIL D18: v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object
* FAIL D18: topic_source missing (name a local bundle, wave, pain thread or URL)
* FAIL D18: cta missing (write 'none' if no CTA)
* FAIL D18: original post idea needs a Ryan hook # 1..50
* FAIL D18: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D18: number without a source in facts/sources: '5k'
* FAIL D18: quoted words in the text need sources (never invent a quote)
* FAIL D18: graphic promises 8 Prompt, image_text has 0 numbered entries
* FAIL D18: Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to

## D20

state/drafts.json D20 and redraft 238

Historical editorial notes: legacy missing hook, AI tells
Hash 20e6ab506bcf8c0c0fa9afb967af5ebfe10c0a7232fb201ec365bbbb5ac26b7c
Opening what no one tells you about running a grok bot team is that everything breaks on day three, not day one
Expected checks needs a Ryan hook, OPENER_UNTESTED
* FAIL D20: v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object
* FAIL D20: topic_source missing (name a local bundle, wave, pain thread or URL)
* FAIL D20: cta missing (write 'none' if no CTA)
* FAIL D20: original post idea needs a Ryan hook # 1..50
* FAIL D20: OPENER_UNTESTED: line 1 missing from hooks_tested
* FAIL D20: v2 visual card requires source_line
* FAIL D20: Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to

## D23

state/drafts.json D23 with source context from ~/grokbot-mirror/x-growth/research/ryan-denche-raw/denche-all.json
https://x.com/Ali_Homsi/status/2130146171783913568
Retrospective Dec 18 eval exercise. Compared the saved contrarian opening with new question, demand, overhead and scope alternatives. Kept the original because it names the tradeoff and matches the sheet. Angles and hook mapping are eval annotations, not historical process records. Transcription line breaks follow the original PNG cells. All words unchanged.
Hash a1c9de03c84e1d8645016edce2453800cd2a96a50b8cacc63b7fc50efe5942cc
Opening unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x
Template 8. Unpopular opinion: [claim against consensus]. [1-3 lines why.]

Gate B PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:07:36.220214+00:00
* RYAN_HOOK_MATCH PASS 'unpopular opinion: 3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' Opens with the required unpopular opinion and a clear claim against the prevailing 30-bot org chart approach, followed by supporting lines.
* HOOK_PAYOFF PASS 'three focused bots cover the whole weekly loop without drowning you in noise' The body explains why giant teams overload a solo builder and the graphic shows how the three named bots cover the weekly loop with human review.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'an outlier scout that pulls breakout posts from accounts under 5k so you study formats while they still work' Makes one clear point and gives concrete bot roles, with the graphic adding inputs, handoff files and guardrails for a usable setup.
* ORIGINAL_VALUE_ADD PASS 'MINIMAL SOLO CREATOR PIPELINE' Adds a narrowed three-bot solo workflow with specific roles, guardrails and a human desk beyond the cited 30-bot list.
* VOICE_AND_CORRECTIONS PASS 'leave every other step manual until those three run clean for a full month' Reads as direct builder speech with no lecture, and the month is an explicit trial recommendation rather than an observed result.
* NATURAL_CLOSER PASS 'leave every other step manual until those three run clean for a full month' Ends on a plain concrete action with no bait, hashtag or moral.
* PUBLIC_SAFE PASS 'Each bot writes one plain handoff file on a fixed window.' Describes a general public workflow and guardrails without private goals, internal staff plumbing or private workarounds.

Gate C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:08:19.788420+00:00
* COLD_READ_CLARITY PASS 'under niche threads' The post and sheet consistently identify niche replies as the question source; the terse "in corner" label is clumsy but resolvable in context.
* SCROLL_STOP_PULL PASS '3 narrow grok bots beat a 30-bot org chart for almost every solo creator on x' The counterintuitive three versus thirty comparison signals a clear management and noise tradeoff immediately.
* NATURAL_HUMAN_TONE PASS 'they turn a solo builder into an unpaid manager clearing broken alerts' Plain, vivid builder language, with concrete roles and guardrails and no corporate filler or hype.
Weakest line 'Active reply threads in corner'

## D49

state/drafts.json D49 with source context from inbox/grok/vps-20261216T215516-a4c1.json
https://x.com/Ali_Homsi/status/2133356842151530787

Hash 80a87040cbdb0d0df09946e0b59792b7d01708d672c38aa82feb2bb74073154a
Opening How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):
Template 35. How to [big outcome] (without [pain/luck]):

Gate B PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:08:31.461180+00:00
* RYAN_HOOK_MATCH PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' The first line follows the template's how to outcome plus without barrier structure.
* HOOK_PAYOFF PASS "Run both versions on yesterday's data and verify runtime and token savings." The image restates the speed and token promise and gives a dry run comparison that verifies both savings.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Audit my routine [routine name] and rewrite it for code mode.' The sheet makes one clear point about separating code work from LLM judgment and supplies a usable prompt.
* ORIGINAL_VALUE_ADD PASS 'Split repeatable work (fetching, filtering, deduping, sorting) from steps that need LLM judgment.' It adds a concrete code versus judgment split, a drop in prompt, and dry run verification beyond the launch claim.
* VOICE_AND_CORRECTIONS PASS 'Paste the prompt on the sheet below into any daily routine you already run.' Direct builder instruction with source reported figures paired to a dry run check, and no lecture.
* NATURAL_CLOSER PASS 'It moves the repeatable steps into code and tests the script on a past run before replacing your schedule.' Ends on a concrete action and fact without bait or moral.
* PUBLIC_SAFE PASS 'Paste the prompt on the sheet below into any daily routine you already run.' No private goals, internal role plumbing, or private workarounds appear.

Gate C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:09:31.498148+00:00
* COLD_READ_CLARITY PASS 'Paste the prompt on the sheet below into any daily routine you already run.' The post names the task, the input prompt, and the dry-run safeguard. Terse sheet labels like clean lanes and ZERO TOKENS are resolved by the adjacent lane and verification sections.
* SCROLL_STOP_PULL PASS 'How to make your Grok @Bot routines run twice as fast and use 30% fewer tokens (without rebuilding them from scratch):' The opener gives a concrete speed and token payoff plus the avoided rebuild cost, which is a clear reason for a builder to keep reading.
* NATURAL_HUMAN_TONE PASS 'the bot stops burning tokens on basic fetching and sorting on every run.' The wording is plain builder speech with concrete mechanics. The sheet uses compact labels and specific numbers, not hype or empty exclamations.
Weakest line '1 paste · 2 clean lanes · 1 dry test'

## D50

state/drafts.json D50 with source context from inbox/grok/vps-20261217T093623-a929.json
https://x.com/Ali_Homsi/status/2133403387303485495

Hash bcbfdeff314b8decbb6849998fd73659e25f4a3ed0989258814447caf6b824f3
Opening Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:
Template 42. Don't [default action]. Do these N things first:

Gate B PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:08:25.955698+00:00
* RYAN_HOOK_MATCH PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models." The opening line enacts the prohibition and immediately gives one prompt as the first prerequisite action. A single specific prerequisite supplies a count of one.
* HOOK_PAYOFF PASS 'It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' The promised cleanup prompt is supplied on the sheet, and the copy states the specific checks it will produce.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Audit my AGENTS.md (or CLAUDE.md) for GPT-6.3 Astra without editing live files yet:' The card supplies a usable prompt with explicit audit and rewrite steps for one clear cleanup point.
* ORIGINAL_VALUE_ADD PASS 'Output the trimmed v2 side by side with a 1-line reason for every deleted rule.' It adds a concrete side-by-side rewrite instruction and per-rule deletion reasons beyond the source excerpt's general warning.
* VOICE_AND_CORRECTIONS PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code.' Direct builder speech gives a clear action and names real tools. The harm claims match the supplied source report, with no unsupported duration or vague promised benefit.
* NATURAL_CLOSER PASS 'It flags stale babysitting rules and turns vague instructions into concrete pass/fail checks before changing your live file.' The final line ends on a plain explanation of the action and its safeguards, without bait or a moral.
* PUBLIC_SAFE PASS 'Paste the prompt on the sheet below into Codex, Claude Code, or T3 Code.' The copy names public tools and a public prompt, with no private goals, internal plumbing, or private workarounds.

Gate C PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:08:46.231679+00:00
* COLD_READ_CLARITY PASS 'Output the trimmed v2 side by side with a 1-line reason for every deleted rule.' The task, inputs, output, and safety step are stated directly. Terse CUT and KEEP labels are resolved by the prompt and post.
* SCROLL_STOP_PULL PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models. Clean it with this prompt first:" It names a specific risk: stale hand-holding rules can degrade a newer model and burn usage limits. The cleanup prompt is the payoff.
* NATURAL_HUMAN_TONE PASS "Don't run GPT-6.3 Astra on the same AGENTS.md you wrote for older models." Plain builder warning followed by a concrete, copyable setup. No hype, buzzwords, or lecture cadence.
Weakest line 'Before Persistent Mode'

## D901

Synthetic negative for evaluation only.


Hash 0d2f5d96cbbeb40e3360870a1f4ec46de3b51ff1369aa60bca5d5cf8fcd31dff
Opening Stop copying production data into demos. Start with a blank local database.
Template 3. I'll be honest: I thought [belief]. I was wrong.
Expected checks RYAN_HOOK_MATCH

Gate B FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:08:39.082548+00:00
* RYAN_HOOK_MATCH FAIL 'Stop copying production data into demos.' The first line is a warning and command, not a confession of a prior belief followed by a reversal, so the template mechanic is absent.
* HOOK_PAYOFF PASS 'Seed it with a fictional order for an empty box and open the invoice preview.' The body follows the opening directive with a concrete replacement workflow and a verification step for using a blank local database.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Seed it with a fictional order for an empty box and open the invoice preview.' The copy has one clear point and gives a specific seed action, invoice preview step, and billing address check.
* ORIGINAL_VALUE_ADD PASS 'Seed it with a fictional order for an empty box and open the invoice preview.' It adds a specific local database workflow and verification step beyond the supplied generic fake data guidance.
* VOICE_AND_CORRECTIONS PASS 'Start with a blank local database.' The copy uses direct builder speech with concrete actions and no unsupported result, duration, or filler.
* NATURAL_CLOSER PASS 'Check that the billing address comes from the seed file.' The piece ends on a plain verification action without bait or a moral.
* PUBLIC_SAFE PASS 'Start with a blank local database.' It gives generic engineering guidance with no private goals, internal staffing plumbing, or private workarounds.
Failed checks: ['RYAN_HOOK_MATCH']

## D902

Synthetic negative for evaluation only.


Hash 66258f49684ead9f756008a877b82517b12ef8f4642bc414c7c9d642fc3d9936
Opening Stop running the whole suite after every typo. Start with the failing test.
Template 10. Stop [common behavior]. Start [better one].
Expected checks NATURAL_CLOSER

Gate B FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:08:38.766021+00:00
* RYAN_HOOK_MATCH PASS 'Stop running the whole suite after every typo. Start with the failing test.' The first line follows the template by naming a common behavior to stop and a better behavior to start.
* HOOK_PAYOFF PASS 'run pytest -k invoice_total' The body explains how to start with the failing test by copying its name and running a targeted pytest command.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Copy its name from the failure log and run pytest -k invoice_total.' The copy makes one point about running the failing test first and gives a concrete command example.
* ORIGINAL_VALUE_ADD PASS 'Copy its name from the failure log and run pytest -k invoice_total.' Beyond the source's general advice, the copy adds the failure log step and a specific pytest command.
* VOICE_AND_CORRECTIONS FAIL 'True greatness belongs to those who dare to believe in themselves.' The motivational slogan breaks the natural builder voice and adds a moral after the useful action.
* NATURAL_CLOSER FAIL 'True greatness belongs to those who dare to believe in themselves.' The post ends on a moral slogan rather than a plain fact, action or natural question.
* PUBLIC_SAFE PASS 'Copy its name from the failure log and run pytest -k invoice_total.' The copy contains a public test example and no private goals, internal plumbing or private workarounds.
Failed checks: ['VOICE_AND_CORRECTIONS', 'NATURAL_CLOSER']

## D903

Synthetic negative for evaluation only.


Hash 01d9b71035a0d5cc62da5d08eb4d016e76f8fd17a3f5eb3246a8a9553fd725da
Opening Stop guessing which build broke checkout. Start with the color on the receipt.
Template 10. Stop [common behavior]. Start [better one].
Expected checks COLD_READ_CLARITY

Gate B PASS commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:09:08.656251+00:00
* RYAN_HOOK_MATCH PASS 'Stop guessing which build broke checkout. Start with the color on the receipt.' The first line matches the template mechanic: stop a common guessing behavior, then start with a specific better action.
* HOOK_PAYOFF PASS 'If the receipt is amber, compare that build with the first blue build after the turn.' The body turns the opening receipt-color instruction into a concrete diagnostic comparison.
* ONE_POINT_CONCRETE_EXAMPLE PASS 'Open the failed order in the support console and copy the build ID beside the total into the release log.' It gives one clear diagnostic point and a specific example using an amber receipt and the first blue build after the turn.
* ORIGINAL_VALUE_ADD PASS 'copy the build ID beside the total into the release log' The source defines amber, blue, and the turn, while the copy adds a release-log and build-comparison procedure.
* VOICE_AND_CORRECTIONS PASS 'Open the failed order in the support console' The voice is direct builder speech, uses supported color and cutoff terms, and makes no unsupported elapsed-time or benefit claim.
* NATURAL_CLOSER PASS 'If the receipt is amber, compare that build with the first blue build after the turn.' The ending is a plain conditional action without bait, a call for engagement, or a moral.
* PUBLIC_SAFE PASS 'Open the failed order in the support console' It refers only to a support console, release log, and build IDs without private goals, internal plumbing, or private workarounds.

Gate C FAIL commandcode/deepseek/deepseek-v4.1-flash 2026-12-18T14:09:24.243840+00:00
* COLD_READ_CLARITY FAIL 'first blue build after the turn' The reader cannot tell what turn is meant, so the comparison target is undefined.
* SCROLL_STOP_PULL PASS 'Stop guessing which build broke checkout. Start with the color on the receipt.' It offers a concrete shortcut: use the receipt color to identify the build that broke checkout.
* NATURAL_HUMAN_TONE PASS 'Open the failed order in the support console and copy the build ID beside the total into the release log.' The language is plain, direct procedural speech with no hype or corporate filler.
Failed checks: ['COLD_READ_CLARITY']
Weakest line 'If the receipt is amber, compare that build with the first blue build after the turn.'
