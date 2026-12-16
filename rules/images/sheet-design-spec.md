# Sheet Graphic Design Spec (Single Visual Standard)

Locked Dec 15, 2026 by Ali Homsi from the approved Lauren Tan skill-audit sheet (`notes/grokbot-skill-audit.html`, published at https://x.com/Ali_Homsi/status/2132798942110753258). Every prompt sheet, workflow blueprint, and visual guide generated on the VPS follows this exact visual system so Ali's feed looks unmistakable and consistent.

## 1. Canvas, Surface, and Typography Tokens

- **Outer frame:** `1060px` wide, `#FFFFFF` background, padding `24px 26px 22px 26px`, centered flex column.
- **Main sheet container (`.sheet`):** `100%` width (`1008px` inner), `#F4F3EF` warm-paper fill, `border-radius: 32px`, `1px solid #E5E3DC`, `box-shadow: 0 2px 14px rgba(0, 0, 0, 0.035)`.
- **Fonts:** `Inter` (weights 400, 500, 600, 700, 800) for titles and body copy; `JetBrains Mono` (weights 400, 500, 600, 700) for eyebrows, tags, step pills, metadata chips, and footer credits. Fallback stack: `-apple-system, BlinkMacSystemFont, sans-serif` and `monospace`.
- **Ink palette:**
  - Primary heading: `#111111`
  - Body strong: `#141414` / `#161616`
  - Body secondary: `#4C4A43` / `#524F48`
  - Muted subtitle / tags: `#96938B`, `#8E8B83`, `#7D7A72`
- **Accent palette (status dots, step highlights, official mascot tiles):**
  - Purple `#8454F0`
  - Pink `#F03C6C`
  - Rose `#E11D48`
  - Orange `#F87216`
  - Amber `#E9B308`
  - Green `#18C054` / `#18B868`
  - Teal `#24C0B4`
  - Blue `#3B82F6`
  - Dark anchor `#121212` / `#141414`

## 2. Structural Anatomy (Top to Bottom)

1. **Hero Band (`.hero-band`):**
   - Background: `radial-gradient(680px 270px at 36% 18%, rgba(255, 255, 255, 0.84) 0%, rgba(255, 255, 255, 0) 70%), linear-gradient(180deg, #ECEAE3 0%, #F4F3EF 100%)`, bottom border `1px solid #E5E3DC`.
   - **Top metadata row (`.top-meta`):** left uppercase mono eyebrow (`11px`, `letter-spacing: 0.14em`, `#8E8B83`, e.g. `PROMPT SHEET · WORKFLOW BLUEPRINT`), right 1 to 2 `.mini-chip` badges (`#FFFFFF` at 88% opacity, `1px solid #E2DFD7`, `border-radius: 9px`, `10px` mono).
   - **Flow / Architecture SVG Diagram (`.diagram-svg`, `max-width: 920px`):** crisp rounded nodes (`rx="22"`, white tile `#FFFFFF` with soft drop shadow), `#D5D2CA` 2px connectors, green check badges or dark status pills, and authentic flat Grok Bot mascots (distinct shapes + slanted pill eyes) ONLY when bots are the subject. Never use generic clip art or stock icons.
   - **Centered Hero Copy (`.hero-copy`):**
     - Title (`.hero-title`): `48px`, weight `800`, `-0.04em` tracking, `#111111`, short and scannable (3 to 6 words).
     - Subtitle (`.hero-sub`): `33px`, weight `700`, `-0.03em` tracking, `#96938B`, 3-part dot-separated summary (e.g., `4 steps · 3 blind arms · 1 scorecard`).
     - Credit line (`.hero-credit`, optional): `14.5px`, weight `500`, `#7D7A72` (e.g., `adapted from Lauren Tan · @poteto`).
     - Hero pills (`.hero-pills`): dark pill (`.pill-dark`, `#141414`, white text) + light mono pill (`.pill-light`, `#E8E6DF`, `#2B2A26`).

2. **Body Section (`.body-section`, `gap: 14px`):**
   - **Dark Anchor Card (`.card.dark`, `#121212`):** opening mission, core drop-in prompt, or primary rule. Contains `.step-pill` (`START HERE` or `COPY PROMPT`), `.card-label`, `.card-tag`, `.mission-text` (`15px`), and optional `.mission-note` separated by `1px solid #262626`.
   - **White Content Cards (`.card`, `#FFFFFF`, `border-radius: 18px`, `1px solid #E6E4DC`):** compose cleanly from these reusable layouts (pick the 2 to 3 that match the content, never cram):
     - `.two-col` side-by-side cards (`1.18fr 0.82fr` or `1fr 1fr`) with `.bucket-row` rows or `.clean-list` numbered checklists.
     - Full-width structured breakdown card with `.arms-row` (3-column equal cards) and/or `.ablation-grid` (2-column sub-boxes on `#F8F7F4`).
   - **Dashed Closing Card (`.card.dashed`, `#FAF9F6`, `1.5px dashed #CFCBC1`):** final output, scorecard, verification gate, or takeaway grid (`.step4-grid`, 3 equal white boxes).

3. **Sheet Footer & Watermark (Required on Every Sheet):**
   - **`.sheet-footer`:** `10px` `JetBrains Mono` uppercase `#939088`, left = blank by default (include `SOURCE: <verified source or URL>` ONLY when citing external stats/numbers on the sheet or explicitly crediting a primary source), right = `<SHEET TYPE> · @ALI_HOMSI`.
   - **`.handle-pill` (centered below `.sheet`):** dark `#111111` rounded pill (`border-radius: 999px`) with the small circular Grok Bot eye icon + `@Ali_Homsi` in `Inter` `13.5px` weight `600`.

## 3. Content & Anti-Slop Rules for Sheets

- **Image must earn its tap:** Use a sheet when the post gives a copyable prompt, workflow blueprint, decision matrix, or checklist worth saving. Never bolt on a decorative graphic for a 2-line opinion post.
- **No post/image duplication:** The post text is a concise pointer or framing hook; the full step-by-step instructions, prompts, or breakdown live on the sheet.
- **Zero em dashes or en dashes:** Use middots (`·`), colons, periods, or commas.
- **Plain, direct copy:** No hashtags, no private goals, no invented numbers, no vague benefit claims.
- **Minimum output resolution:** Rendered at `1060px` width (`2x` device scale factor -> `2120px` crisp PNG) via headless Chrome (`state/sheet_renderer.py`), well above the `600px` `lint-images.py` minimum.
- **Required draft metadata:** Every rendered sheet records `image_path`, full `image_text` (all visible words and digits on the sheet), concise `alt`, and `source_line` when digits appear.

## 4. Learned Visual Preferences (Auto-Updated From Ali's Edits)

Every time Ali requests a visual edit in chat or the dashboard (colors, typography, density, card layout, diagram style, pills, watermark), append a dated bullet below immediately so every future sheet follows it.

- 2026-12-15 (Baseline): Warm-paper `#F4F3EF` rounded 32px sheet on `#FFFFFF` outer frame, `#121212` dark anchor card for the core prompt/mission, crisp white modular step cards, dashed final scorecard card, subtle footer credit, and dark `@Ali_Homsi` handle pill at the bottom (`notes/grokbot-skill-audit.html`).
- 2026-12-15 (D42): When a sheet is a straight copyable guide or prompt blueprint, keep it purely actionable without forced personal stories or filler examples.
- 2026-12-16 (Ali Post-Quality Audit, HARD): Every sheet attached to a tutorial or workflow MUST be **100% general, concrete, and directly copyable** (a real pasteable prompt, runnable checklist, or clean blueprint anyone can reuse in their own project). Never render abstract summary sheets or leak Ali's private CoS specifics (like billing walls, public-account rules, or internal bridge hacks) inside a public sheet.
- 2026-12-16 (Consolidated Historical Visual Lessons from Dec 2026 dashboard redrafts): Keep every number/step count 100% identical between post text and sheet text (never say 6 formats in post and 10 in image); tie every visual angle directly to the post's real content (never vague filler); include flat Grok Bot mascots ONLY when Grok Bot is the actual topic.
- 2026-12-16 (Ali Footer Preference): Omit `SOURCE: <url>` from the sheet footer on standalone prompt/workflow sheets so the footer stays clean (`<SHEET TYPE> · @ALI_HOMSI` + `@Ali_Homsi` handle pill). Only print `SOURCE:` in the footer when citing external stats/benchmarks on the sheet or explicitly crediting a primary source.
