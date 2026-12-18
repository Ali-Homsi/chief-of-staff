# Idea-Card Rules (v2, Dec 15, 2026)

**Blank Redraft note (Ali, Dec 17 Damascus).** When Ali explicitly requests a redraft with no steering, an empty note or only whitespace, he disliked the draft and wants a completely different direction. Do not ask for guidance. Reread the source and thread. Keep the assigned subject, verified facts and required format. Choose a different central thought or conversational purpose. Compare the proposed point with the original and every rejected version. If the gist is the same, discard it, even with a new hook, tone, length or phrasing. Each repeat needs a fresh angle. Record only that this approach was rejected for this card. Do not infer a reason, a topic ban or a broader voice preference. Follow any explicit steer when supplied. This applies to posts, ideas, own and cold replies, including delegated briefs.

This file sits next to `../writer/ideation-playbook.md` and specifies the exact gate checks enforced by `rules/ideas/lint-ideas.py` before any idea card is pushed to the dashboard Ideas queue (`grok.ideas.v1`).

Zero em dashes or en dashes. Never write `"I'd <verb>"`, `"i would"`, or `"if I were you"`. Bots never write on X.

## 1. Hard Content & Anti-Slop Bans (Always Enforced)

1. **Zero em/en dashes and double hyphens:** Fail any draft or `why` line containing them.
2. **Banned frames & slop (`../reply-bot/lint-drafts.py`):** No `"I'd <verb>"`, `"i would"`, `"if I were you"`, or slop banlist phrases.
3. **No hashtags & no private goals:** Never expose private follower/revenue targets (`20k followers`, `$3k/mo`, `$10k/mo`, `$100K MRR`, Pura revenue/installs).
4. **No vague benefit claims (`../writer/vague-claims.py`):** Never write "saves hours", "half the morning", "way faster", "in minutes", "10x your", "doubles", "massively", "tons of" without a real sourced number in the same sentence.
5. **Real backed numbers only:** Numbers `> 10` (or small numbers attached to time/result units) must be backed by `facts`, `sources`, or a verified source post ID.
6. **No `http(s)://` URLs in public post text:** Links stay in `sources`, `why`, sheet footer, or self-reply suggestion only.
7. **Stanley 12 AI tells & stock openers (`../writer/copybible.py` `text_tells` + `batch_fails`):** Fail any of the 12 tells (`not X, it's Y`, adjective triads, 4+ same-length sentences, `here's the thing`, `that's the game`, favorite AI words, stacked filler, choppy fragments, 3+ questions in a row, tacked-on summary lesson, uncheckable big claims) and stock openers (`Most X...`, `Nobody remembers...`). No two cards in one batch may open with the same first 3 words.
8. **Anti-engagement-solicitation check (Tobia / X Creator Rewards rule):** Fail spammy payout-throttling CTAs such as `"bookmark this"`, `"repost to save"`, `"retweet if"`, `"like if you agree"`, `"drop a comment below"`, `"comment X below"`, or `"follow for more"`. Use clean natural closers, real experience questions, or `"none"`. (A concrete usage cue on an attached drop-in sheet, such as `"save the image and tag your Grok @Bot"`, is allowed.)
9. **Anti-gaming format lock (`../writer/anti-gaming.py`):** A card's format is locked from the idea or source (`text`, `thread`, `video`, `graphic`, `article`). Never downgrade a `graphic` card to `text` just to skip making the image. Promise-delivery check still holds (if the hook promises N steps or a prompt, the body or sheet must deliver them).
10. **Public-Shareable Filter (Ali Dec 16, 2026):** Only reference personal setups or facts Ali has already shared publicly in his posts or posted replies. Never publish internal Chief-of-Staff plumbing or workarounds (specifically: never post about using Grok Bot as a read-only X-data workaround / tier workaround, internal billing walls, public-account approval walls, or internal lint/gate scripts).
11. **Zero-Value Recap Kill Rule (Ali Dec 16, 2026):** Never re-explain or summarize another creator's post when the original already explained it clearly (especially X algorithm update breakdowns like `@ThePeterMick`'s). Every post or quote must add genuinely new value.
12. **Cold-Read Clarity & Complete Sentences (`../writer/ryan-greg-context.md`, Ali Dec 16, 2026):** Every sentence must make immediate sense to a reader seeing it cold. Zero unexplained insider shorthand (`"8-post-up invited check"`, `"cloud pipe"`), zero broken/incomplete sentences, zero reply-fragment spam (`..` clutter) in full posts, and zero forced cramming of `numbers-bank.md` facts where they do not fit naturally.
13. **Tutorials must be general and copyable:** Any tutorial post or sheet must give concrete steps or a pasteable prompt any reader can run unchanged, without mixing private workflow specifics into general advice.

## 2. Visual-First & Consistent Sheet Rules

- X rewards image posts. Use `format: "graphic"` (or attach an image) ONLY when a visual genuinely adds copyable value (a pasteable prompt sheet, runnable workflow blueprint, decision matrix, or verified receipt). Never attach an abstract summary card nobody can copy.
- Custom sheets MUST follow `../images/sheet-design-spec.md` (rendered via `state/sheet_renderer.py`, consistent `#F4F3EF` warm-paper sheet, `#121212` dark anchor card, clean white step cards, dashed scorecard card, source credit footer, and dark `@Ali_Homsi` handle pill).
- Image-first push: an image-needed card is held until the file exists, `../images/lint-images.py` exits 0, and `image_text` has no unbacked numbers or banned phrases. Post text and image must not repeat each other.

## 3. Blind Judge Gate (Redraft, Never Drop)

Every ready idea card MUST include a `blind_judge` object produced by a fresh, read-only Blind Judge pass on the raw draft text (with rationales stripped):

```json
"blind_judge": {
  "score": 18,
  "weakest_line": "exact quoted line from draft",
  "rounds": 1
}
```

- **Passing bar:** `blind_judge.score >= 17` (out of 20) and non-empty `weakest_line`.
- **If `< 17`:** `lint-ideas.py` fails the card. Do NOT drop a good idea on a Blind Judge fail; redraft it using the `weakest_line` critique and re-judge (up to 3 rounds).

## 4. Streamlined Honest Card Fields (No Stub Theater)

Replace bloated compliance-stub nesting on idea cards with concise, high-signal fields that actually improve writing quality:

- `text`: ready-to-post draft (1 to 2000 chars; threads separated by `---`)
- `format`: `text` | `thread` | `video` | `graphic` | `article`
- `why`: `<= 300` chars starting with `Repurpose of @handle <id>`, `Experiment from @handle <id>`, `Quote of @handle <id>`, `Repackage of @handle <id>`, `Wave from @handle <id>`, or `No source post`
- `topic_source`: named source (local bundle ID, Trend Catcher wave, follower pain thread, or URL)
- `point`: the one concrete thing the reader walks away with
- `audience`: exact reader (e.g., `<5k` builder using Grok Bot)
- `forward_test`: exact friend-kind a reader would DM this to (mandatory)
- `hook`: Ryan hook `#` (1 to 50, never #31) for original posts
- `angles_tested`: list of 3 to 5 distinct short angles considered (at least 2 unusual)
- `hooks_tested`: list of 5 to 10 candidate first lines tested (10 for pillar/article)
- `cta`: clean closer or `"none"`
- `blind_judge`: `{score >= 17, weakest_line, rounds}`
- `wave_caught`: boolean (optional, `true` when sourced from Trend Catcher; include `source_age_h`)
- `image_path` / `image_text` / `alt` / `source_line`: required when `format == "graphic"` or image attached
- `facts` / `sources`: required whenever digits or quotes appear

(Legacy `copy_bible` blocks remain accepted if present, so older drafts or `lint-posts.py` callers do not break, while v2 idea cards no longer require fake 5-version text stubs inside `lint-ideas.py`.)

## 5. Standing Auto-Push Approval (Option B, Ali Dec 15, 2026 Damascus)

- Scheduled daily morning runs (**08:30 Damascus**, 5 ready cards) and manual `"post ideas"` / `"more ideas"` requests automatically push every passing card (`lint-ideas.py` + `lint-drafts.py` + `lint-images.py` + Blind Judge `>= 17/20`) directly to the dashboard **Ideas** queue (`grok.ideas.v1`) via `cosctl.py push <D#>` (or batch push helper) without asking for a second confirmation.
- Respect any explicit `"hold"` or `"preview only"` instruction from Ali. Never post, reply, like, follow, or edit lists on X.
