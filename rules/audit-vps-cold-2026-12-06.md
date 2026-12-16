# Audit: VPS Chief of Staff cold replies vs the Grok Bot cold setup (Dec 6, 2026, 11:15 PM Damascus)

Trigger: Ali's screenshot of a `grok:vps-cos` card on @itsbongoo. Nothing was posted. No deploy, no x-web restart.

## How a vps-cos cold card is produced
1. Ali (or the Grok Bot CoS) sends a turn to the T3 thread "Chief of Staff" (`mcp:dc50673a-...`, Gemini 4 Neon). Only then does anything run. Refresh and Load more on the dashboard still fire the Grok Bot webhook, not the VPS.
2. Search: `state/cold_hunt_helper.py search` over `cosctl.py x search` (burners, 3 reads per 10 minutes, 1 page). Gate 1 (under 3h since Ali's cut at 10:3x PM) and exclusions run in the helper. Gate 2 is judged by the CoS model.
3. Drafts: two parallel `pi` DeepSeek V4.1 Flash agents given RULES.md, reply-rules.md, learned-preferences.md, numbers-bank.md (files `state/cold-drafts-*.json`). No tone data, no Copy Humanizer pass.
4. Lint only: `lint-drafts.py`. Then `cold_hunt_helper.py push-cold` builds `grok.cold.v1` (bot `vps-cos`, shown as model `grok:vps-cos`) and submits through `grok_drop.py --forced`. The schema has no note field, so type and tone never reach the card; `topic` carries the source tag; no `ttl_h` (6h default), no `score` (50 default).

## Differences from the Grok Bot cold procedure
| area | Grok Bot | VPS CoS before the audit | after |
|---|---|---|---|
| trigger | webhook on Refresh / Load more, hourly routines | only when a turn is sent | unchanged (needs Ali's go for the code that would forward clicks) |
| sources | pool re-check, breakout List, watchlist (~20 handles per query, all pages), lanes | substitute `from:` searches, 1 page, no List, no pool, about 10% of the coverage | unchanged (budget) |
| existing replies | one conversation search per post, "tone-matched N" logged | not done: every card said `tone: not read` | mandatory, `cold_hunt_helper.py replies` (1 read per 5 posts); push-cold blocks `tone: not read` |
| exclusions | live dashboard export (bot ids, dismissed, posted, Ali's replied parents) plus learning pass on every Load more | static id snapshot (truncated), no learning pass | snapshot only; flagged "not checked against dismissals" |
| facts in drafts | numbers-bank only, Copy Humanizer polish (edited 28 of 34 on Dec 1) | model-written first-person claims, nothing checked | facts ids required, `fact-check-drafts.py` runs in push-cold |
| stale facts | n/a | numbers-bank Dec 1, mirror docs 1,276 | ali-facts.md, numbers-bank corrected |
| batch size and report | target 30 or 10, X usage and counts reported | pushed 30 of 30 | push fewer rather than unread |

## Evidence: the @itsbongoo card
- 12 replies were readable on the post (read once, 1 burner read): "what were your main distribution channels?", "Congrats man. What's your main channel of acquisition?", "What was the strategy you used to market the app...?", "how do you find app idea?", "Please tell". The old draft asked "which channel got you the first 1,000 installs though?" which repeats the top replies. That is the "never copy / never echo" rule broken because nothing was read.
- "tiktok slideshows were averaging 1-2k views a post for me pre-launch" is numbers-bank F19, Ali's real Nov 9 post, not invented, but it is 4 weeks old and pre-launch; "barely moved signups" is stronger than the bank's "not many waitlist signups".

## Unsupported or stale first-person claims in the 30-card batch (`state/cold-drafts-3h-2026-12-06.json`)
- cold-05 @Denche2005: "used it every day for a week across 8 accounts, and the useful output was the list of what each account keeps repeating" merges F30 and F05 and invents the output list; 8 accounts is stale.
- cold-10 @Ionkosm: "named mine after the job" not in the bank.
- cold-14 @anumness: `ct=tiktok-a` tracking detail and "a separate one for search ads" (internal, not public, partly invented); 1-2k pre-launch stale.
- cold-17 @emaann28: "same account, same week", "a contradiction in their post", "the clips were polished and did nothing" invented around F07/F08.
- cold-20 @julscales: "8 accounts" stale; "keeping the voice separate per account is the slow part" invented.
- cold-24 @itsbongoo: stale F19 plus "barely moved signups".
- cold-27 @kushbhuwalka: "two strong models for less than one $20 plan", "swapping mid task" invented around F29.
- cold-30 @MarkoKrulc: "ran the free tiers for a while" invented.
- cold-03, 23: facts true (F15, 37 days, 9 + 14 + 14) but uncited.
`fact-check-drafts.py` flags 13 of 30 on its first run.

## Dashboard state
The 30 cards from this batch are live. They carry `tone: not read` and the claims above. Replacing them needs Ali's go-ahead: re-read replies (6 reads), redraft, fact-check, then push-cold with replace. Not done.
