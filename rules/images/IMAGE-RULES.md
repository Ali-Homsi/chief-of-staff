# Image rules (single entry point)

Added Dec 7, 2026 after Ali decided the VPS Chief of Staff makes its own post-idea images on the server, following the same rules X Visual Studio follows. This file is the one entry point for every image, image brief, and article banner made for Ali. Detailed specs live in the files linked below; if two files disagree, the stricter rule wins, and Ali's standing mascot and how-cooked rules in this file win over older study phrasing.

## Which side does what (do not flip these)

These rules are synced both ways. The *craft* is the same on both sides. *Who makes the file* is not.

- **Grok Bot side (box):** Ali's image-routing rule is unchanged. Image design for post ideas and drafts goes to X Visual Studio (`bots/x-visual-studio/`). The Grok Bot Chief of Staff and other Grok Bot bots do not make the images. They write the brief, then wait for the image before any image-needed card is pushed.
- **VPS Chief of Staff:** makes its own post-idea images on the server, following this file. It does not call X Visual Studio or Grok Bot to make them. DeepSeek or other non-Grok Bot agents on the VPS may help render, as long as they load this file first. Image-first push still applies: text and image go to the dashboard together; an image-needed card is held, not pushed, until the file exists and `lint-images.py` passes.

Neither side posts. Ali approves every visual before it is used.

## Load before making or briefing an image

1. This file.
2. `sheet-design-spec.md` (**Single visual standard, Ali Dec 15, 2026:** locked warm-paper `#F4F3EF` sheet on `#FFFFFF`, `#121212` dark anchor card, crisp white step cards, dashed scorecard card, source credit footer, and dark `@Ali_Homsi` handle pill from `notes/grokbot-skill-audit.html`; append every visual edit Ali requests to `sheet-design-spec.md` section 4 immediately).
3. `../research/x-growth-playbook-2026-12-06.md` section 4 (lingering-time vessels, proof formats, and 4.4: never duplicate post text and image text).
4. `../research/ryan-denche-media-2026-12-06.md` and `../visuals/day1-v2/patterns.md`.
5. `../visuals/day1-v2/mascots.md` and `../visuals/day1-v2/mascot-sheet.png` (shape and color inventory). `../visuals/grok-bot-team-mascots.png` is an earlier team graphic, not the shape source.
6. `../visuals/day1-v2/briefs.md` and `../ideas/maxim-dense-chart-briefs-2026-11-30.md` when the format is a dense chart or how-cooked chart.
7. `../bots/x-visual-studio/setup.md` and `../bots/x-visual-studio/profile.md` (role, hard rules, approval).
8. `../writer/slop-banlist.md`, `../ali-facts.md`, `../reply-bot/numbers-bank.md` for any on-image words or digits.

## Standing craft rules

1. **Every Grok Bot post has an image.** Every image grows out of that post's own content and hook. No decorative or bolted-on art.
2. **Lingering time (playbook section 4).** The image earns a tap and 20-90 seconds of reading, or it proves the exact digits in the text. Prefer the five long-text vessels (dark Apple Notes 2-shot, 2-column white swipe file, dark IDE XML prompt card, horizontal roadmap with dense sub-cards, zoomable scatter/2x2) or the proof/system formats (raw native screenshot, red-boxed collage, mascot-wrapped real proof, 4x2 card grid, carousel or notification mockup).
3. **No post/image text overlap (playbook 4.4).** The image does not repeat the post text. Pointer posts put the payload in the image; proof posts show the same digits as the text, not a second essay.
4. **Real numbers only.** Every digit on the image is backed the same way as post text (`numbers-bank.md`, a verified algo-weights key, or a URL read this turn). Never invent, inflate, or redraw a screenshot as a fake chart of the same number. Compact numbers (430k, 1.2M). When numbers appear, the image has a source line naming the file and commit or the URL (for example `xai-org/x-algorithm param.rs, commit e19d150` or `https://x.com/...`).
5. **Voice on the image.** Short, plain, no em or en dashes, no hashtags, no private goals (20k followers, $3k/month, $10k/mo, $100K MRR, including the public bio line "Scaling my apps to $100K MRR" if it shows up in a crop: strip or flag it), no vague benefit claims, no claims Ali has not earned. Labels and bot names in the image must match the exact names used in the post text (for example `Outlier Scout`, `Question Miner`, `Draft Checker`, not generic `Bot 1/2/3`), while still avoiding prose duplication. Include `@Ali_Homsi` cleanly in the footer/corner of custom graphics. Alt text is required in the draft record.
6. **Mascot spec (Ali's standing rule).** Flat, saturated, rounded blob shapes, two dark slanted pill eyes, dark backgrounds, and they must match the real app mascots: distinct silhouettes (circle, squircle, wide rounded rect, irregular blob, plump oval, tall arch), varied colors, per-mascot patterns or accessories where the official set has them, never a row of the same circle in different colors. Mascots wrap or label a real artifact (proof, schedule, prompt). They are not decoration, and they appear only when bots are the subject. Shape and color inventory: `../visuals/day1-v2/mascots.md` and `mascot-sheet.png`. (That study notes official Denche close-ups often use white pills on colored bodies; Ali's standing rule is dark slanted pill eyes on a dark background, and that is what we follow unless he says otherwise.)
7. **Chart density.** Charts and maps are dense, with many labeled points, like @maximlevoshin's outliers (for example all 50 US states, not a handful of dots). See `../ideas/maxim-dense-chart-briefs-2026-11-30.md`.
8. **How-cooked charts (2D only).** Two named axes, about 48 points spread across four quadrants, a "Cooked" labeled arrow at the bottom, a short joke footer. Card text is only the single "how cooked is your ..." line. Object, brand, product, place, document, institution, and mortality subjects are banned. Already-used frames (career, attention span, dad, relationships) are not repeated. Record the 2D fields in the draft (`how_cooked`: axes, points, quadrants, cooked_arrow, joke_footer).
9. **Image-first push.** An image-needed card (graphic, chart, map, how-cooked, carousel, or any Grok Bot post) is not pushed until the image file exists, `lint-images.py` passes, and every digit on the image has passed the post gate as `image_text`. Text and image are pushed together.

## Gate

Before any image-needed card is pushed:

```
python3 rules/images/lint-images.py <draft.json>
```

It checks that the image file exists, its dimensions can be read, `image_text` or `alt` is present, a source line is present when numbers appear, and how-cooked drafts include the 2D spec fields.

## Role notes from X Visual Studio (apply to whoever makes the image)

From `bots/x-visual-studio/setup.md`: Ali approves every visual; nothing is posted by the maker; this is not a video-editor role; on-image text stays in Ali's voice; hand the finished path back to whoever asked.
