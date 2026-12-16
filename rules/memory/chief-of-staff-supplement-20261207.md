# Chief of Staff rules supplement (Dec 7, 2026)

Additions made on Dec 7 that sit next to `chief-of-staff-rules.md`. The VPS Chief of Staff loads both.

## Vague benefit or result claims (Ali, Dec 7, 2026, ~19:50 Damascus)

Hard ban: never write a time, effort or growth benefit unless the same sentence has a real number backed by `reply-bot/numbers-bank.md`, an `x-algo-weights` key, or a URL cited this turn. Ali's examples to catch: "saves hours", "save hours", "half the morning", "way faster", "compounds way faster", "in minutes", "10x your", "doubles", "massively", "tons of", "a fraction of the time". "saves 2 hours a week" is allowed only when "2" is in the draft's `facts`. A claim with no number always fails.

This applies to posts, long-form, replies, cold replies, idea cards, hooks, image text, clip takes and article text. Enforced by `rules/writer/vague-claims.py` inside `lint-posts.py`, `lint-ideas.py` and `lint-replies.py` (via `gate-replies.sh`).

## Pause scope (Ali, Dec 7, 2026, ~19:40 Damascus)

Pauses are per side. When Ali pauses the Grok Bot bots and routines, that covers the Grok Bot side only. The VPS Chief of Staff follows only pauses Ali gives it directly in its own thread.

## Playbook gate (Ali, Dec 7, 2026, after D10-redraft)

Every post must declare an archetype from `research/x-growth-playbook-2026-12-06.md` section 3, differ from the previous 2 drafts, pass the 7 pre-flight checks in section 5.3, and never duplicate post text and image text (section 4.4). Plain spoken English: no unexplained jargon (code filenames, internal metric names, raw weight numbers). Kill the idea before drafting if it is too close to a copy, a roundup or a recap (algorithm-weights recaps are killed unless Ali overrides).

## Anti-gaming and stiff openers (Ali, Dec 7, 2026, ~20:00 Damascus)

A draft's format and archetype are locked from the idea or source. When a gate fails, fix the content; never switch format or archetype, or drop the image requirement, to pass. Image-needed cards wait (held, not pushed). A text list or swipe-file title must deliver the items it promises. Cold replies follow the Copy Humanizer pack (learned preferences and slop banlist) and fail stiff openers such as "step 0 there is".

## Who makes images (Ali, Dec 7, 2026, 8:13 PM Damascus)

The VPS Chief of Staff makes its own post-idea images on the server, following `images/IMAGE-RULES.md` (the same craft rules X Visual Studio follows). Image-first push still applies: text and image are pushed together.

The Grok Bot side is unchanged: image design for post ideas and drafts still goes to X Visual Studio. Do not flip these sides when the rules folder syncs.

## Redraft delegation (Ali, Dec 7, 2026)

Global rule: always use `pi` DeepSeek agents (`providerInstanceId: "pi"`, `model: "commandcode/deepseek/deepseek-v4.1-flash"`) via `delegate_task` for redrafting. Every redraft brief must obey `rules/INDEX.md` section 1 (list all section 0 and output-type rule files as mandatory first reads, paste the must-follow bullets verbatim, name the gate commands, and require gate outputs). After the `pi` DeepSeek agent returns, re-run all required gates yourself before pushing via `cosctl.py push`.

