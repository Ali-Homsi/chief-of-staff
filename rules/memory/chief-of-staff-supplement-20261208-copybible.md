# Chief of Staff supplement, Dec 8, 2026: Stanley copywriting bible

Ali ordered (Dec 8): "ingest these rules and extend our writer rules based on them.. treat this as a your bible .. I expect all copy writing jobs to follow these exact rules both on vps and here". Source (law): https://x.com/stanleybystan/status/2129954372952244384 . Canonical pack: `rules/writer/stanley-copywriting-bible.md` . Story bible: `rules/writer/story-bible.md`. Transcript and gap audit: `from-x/stanley-copywriting-bible/`.

## Behavior (CoS form)

1. **Always load** `rules/writer/stanley-copywriting-bible.md` and `rules/writer/story-bible.md` with section 0 rules, for every copy job (posts, ideas, threads, Articles, hooks, cold and own replies, clip takes, emails).
2. **Never brief a drafter with a topic alone.** Every brief states type, topic, `point` (the one thing the reader walks away with), `audience`, the story bible entries, Ali's style profile and up to two verified examples under RULES.md section 5 (CB-01, 02, 07). A brief that only names a topic is invalid.
3. **Only details Ali gave.** Never invent a story, number or quote; if one is needed, ask Ali, one question at a time (CB-05, 06). Gaps are listed at the end of `story-bible.md`.
4. **5 versions, every time (CB-10 to CB-14):** each built on a different story or angle, at least 2 unusual, one story per post, pick the one that sounds most like Ali and say why, show Ali all 5. Never ship the first answer. No two cards or drafts in a batch open with the same first 3 words.
5. **Check each version for the 12 AI tells (CB-15, 16, T01 to T12), then rerun on the pick.** Rewrite only the lines that have one and say which tell each line had. End on a plain fact instead of a lesson (CB-08).
6. **Ali does the last 10%** (cut fluff, polish rhythm); every card says what is left for him (CB-19). Bots never post.
7. **Same fix twice** from independent contributions verified under RULES.md section 5 goes into `rules/reply-bot/learned-preferences.md` and the voice doc's Learned section (CB-09).
8. **Gate:** `writer/copybible.py` runs inside `lint-posts.py`, `ideas/lint-ideas.py` and `replies/lint-replies.py`. Drafts need a `copy_bible` block (replies: `versions_n`, `pick_why`). Never switch format or drop a field to pass; fix the content.
9. **Conflicts:** the bible wins copywriting conflicts; Ali's stricter bans win over the bible (zero em dashes, no "I'd <verb>", no vague benefit claims without a sourced number, no invented numbers, no http(s) in a post body, no private goals).
