# Reply rules addendum (COS-83)

**Blank Redraft note (Ali, Dec 17 Damascus).** When Ali explicitly requests a redraft with no steering, an empty note or only whitespace, he disliked the draft and wants a completely different direction. Do not ask for guidance. Reread the source and thread. Keep the assigned subject, verified facts and required format. Choose a different central thought or conversational purpose. Compare the proposed point with the original and every rejected version. If the gist is the same, discard it, even with a new hook, tone, length or phrasing. Each repeat needs a fresh angle. Record only that this approach was rejected for this card. Do not infer a reason, a topic ban or a broader voice preference. Follow any explicit steer when supplied. This applies to posts, ideas, own and cold replies, including delegated briefs.

This file sits next to `../reply-bot/reply-rules.md` and `../reply-bot/learned-preferences.md`. It does not replace them.

## Manual reply voice check, Dec 13

Read “Ali's reply voice” in ../reply-bot/learned-preferences.md. Apply it to own and cold replies, including redrafts. Read parent, thread, up to two verified contributions with similar intent under ../RULES.md section 5, then the candidate. In pick_why cite only qualifying excerpts or explain the choice from the parent and explicit rules when none qualify. Never use an unchanged approval as a reference. Would Ali say this to that person, or did the writer assign homework, repeat the post, invent an experience, or tack on a lesson? If the line sounds like a standalone tip, rewrite it. If the last clause merely explains the point, delete it. Compare the whole batch for repeated moves. Check voice separately from the automated gate. A pass there alone did not catch the rejected Dec 13 batch.

## Monday reply quality check, Dec 17 Damascus

Ali wants the quality of Monday, Dec 14 back. Use his direct corrections and the verified contributions in `../reply-bot/learned-preferences.md`. Monday's generated drafts, published replies and their cited examples are ineligible as voice references unless independently verified under RULES.md section 5.

Before choosing an own or cold reply, including a redraft, do the following by hand.

1. Read the exchange as a conversation. What did this person do, report, ask or feel? If they are sharing someone else's benchmark or news, a question about running the test goes to the wrong person. If they are celebrating or taking a break, a tool recommendation can miss the whole point.
2. Pick the detail that gives Ali something to say. Look for an applicable direct steer or a verified contribution with the same intent. A shared keyword alone is a poor match. Leave the facts bank closed until the idea actually needs a personal fact. Never invent what the author runs, what went wrong or how they feel.
3. Give the five versions five different thoughts. Summarize each in a few words privately. If two would get the same answer or make the same point, replace one. Include a short version and two less obvious angles. Decide the winner after reading all five against the parent.
4. Read the winner aloud after the parent. Cut the second thought if it is only a lesson, a pitch or a question added to keep the conversation going. Would the same reply work unchanged under a dozen similar posts? If so, try a different idea. For cold replies, replace a weak candidate. For own replies, answer the person directly.
5. In private `pick_why` name the specific cue and why the chosen thought fits better than the nearest alternative. Include the relevant steer ID when used. Keep `send_worthy_for` separate. Check across waves for recurring anecdotes, questions and setup descriptions, including when reworded. Revisit repeats before delivery.

This is an editorial check in addition to the automated gates. A batch target never justifies a weak reply.

## Vague benefit or result claims (Ali, Dec 7, 2026)

Hard ban: never write a time, effort or growth benefit unless the same sentence has a real number backed by `../reply-bot/numbers-bank.md` or a cited source. Banned examples: "saves hours", "save hours", "half the morning", "way faster", "compounds way faster", "in minutes", "10x your", "doubles", "massively", "tons of", "a fraction of the time". "saves 2 hours a week" is allowed only when "2" is in the draft's `facts`. A claim with no number always fails.

Enforced by `lint-replies.py` (via `gate-replies.sh`), using `../writer/vague-claims.py`.

## Copy Humanizer pack and stiff openers (Ali, Dec 7, 2026)

Every cold reply must follow the Copy Humanizer rule pack already required for drafts: `../reply-bot/learned-preferences.md` and `../writer/slop-banlist.md` (and `../archive/post-rules-v2/voice-doc.md`). `gate-replies.sh` enforces the pack through `lint-drafts.py`, `fact-check-drafts.py` and `lint-replies.py`.

Stiff openers fail the gate and need a rewrite, not a format dodge. Banned constructions include "step 0 there is" and "there is putting/adding/keeping". Prefer "step 0: put those peer accounts in a private list...".



## Stanley reach hard rules (Ali, Dec 8, 2026)

Full pack: `../archive/post-rules-v2/stanley-reach-hard-rules.md` sections 2, 4, 5. Applies to cold replies and own replies.

1. **Send-worthy (HARD):** every reply draft must be useful enough that one friend would keep or share that thought. Prefer number / example / missing-step over empty agreement. Put a one-line `send_worthy_for:` note (who keeps this) in the draft `note` when batching.
2. **Popping threads (HARD):** prefer candidates that are already taking off (cold traction gate + watchlist / breakout). Align with half-of-time-on-popping for the account's attention.
3. **First-hour reply-all checklist (own posts, HARD  -  Ali executes):**
   - After publish, Ali stays online for the first hour (aim through 2h).
   - Draft a reply to **every early reply** for Ali to send (bots never send).
   - Aim first-2h like rate **>1.5%** (likes/views).
   - Suggest which early repliers to follow back / turn into mutuals (mutual reply weight is the ops goal).
   - Do not stack another top-level post during that first hour.
4. **People Radar stand-in:** when reply radar / dashboard lists recurring engagers, include follow/reply/DM suggestions for Ali. If tools are paused, Ali runs the §5 checklist in the hard-rules file manually.


## Stanley copywriting bible (Ali, Dec 8, 2026)

Full pack: `../archive/post-rules-v2/stanley-copywriting-bible.md`. Applies to cold replies and own replies; it wins copywriting conflicts except Ali's stricter bans (zero em dashes, no "I'd <verb>", no vague claims, no invented numbers).

1. **5 versions per reply (CB-10, HARD):** write 5 different versions, each built on a different angle or reply type, at least 2 unusual; pick the one that sounds most like Ali and say why. Record `versions_n: 5` and `pick_why` on the item (enforced by `lint-replies.py`).
2. **Only details Ali gave (CB-06):** never invent a story, number or quote; number/example replies use `facts` ids only; if a detail is missing, pick another type or ask Ali one question.
3. **Check the 12 AI tells (CB-15, T01 to T12):** "not X, it's Y", groups of three, same-length sentences, stock openers ("Here's the thing"), summary closers ("That's the game"), favorite AI words (delve, leverage, unlock), filler words (just, really, actually), choppy fragments ("Week 2. 31 views. Brutal."), runs of questions, em dashes, a lesson tacked on the end, big claims nobody can check. A reply that "could sit under any post" or opens with a stock line fails. Rewrite only the lines with a tell and say which tell each had (in `note`).
4. **Specifics (CB-23):** name one concrete thing from the target post, like the good cold email (a named place, a number, a real detail); never `[placeholder]` blanks (CB-21).
5. **End on a plain fact, no lesson tacked on (CB-08, T11).**
6. **Same fix twice** (two independent substantive contributions verified under section 5) goes into `../reply-bot/learned-preferences.md` (CB-09).
7. **Sameness (CB-14):** 3 or more drafts in a batch opening with the same 3 words fail.
