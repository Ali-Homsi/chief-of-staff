# Visual Format Library & Sheet Design Spec

Locked Dec 15, 2026 by Ali Homsi from the approved Lauren Tan skill-audit sheet (`notes/grokbot-skill-audit.html`, published at https://x.com/Ali_Homsi/status/2132798942110753258) and expanded Dec 16, 2026 into a **multi-format visual library** reverse-engineered from `@0xMorlex`, `@Denche2005`, and `@ryangrowthh` (extensible as we add more formats).

Every designed graphic shares **one cohesive visual DNA** (warm-paper `#F4F3EF`, `#121212` dark cards, `Inter` + `JetBrains Mono`, `@Ali_Homsi` dark pill) while switching **layout geometry** to match the post's topic, angle, and text payload.

## 1. Image Format Library & Topic-to-Format Decision Matrix (v1, Extensible)

**Core decision rule (universal across `@0xMorlex`, `@Denche2005`, `@ryangrowthh`):**
1. **Image density is inversely proportional to post-text payload.** When the post text already holds the steps or recipe, use a 1-second scroll-stopper banner instead of repeating the text on a dense poster. When the post text is 1 to 2 pointer lines, the image carries the full payload.
2. **Layout geometry matches the mental model of the topic.** Never force a single prompt or binary rule into a 4-section blueprint poster.

| Post Text / Topic / Angle | Format (`spec.format`) | Target Ratio | Renderer / Source | When to Use |
| :--- | :--- | :--- | :--- | :--- |
| **Sharp opinion, contrarian take, punchy QT** | `none` (Text-Only) | None | No image | Cleaner engagement and higher reply velocity on opinions and QTs. |
| **Post text already holds steps / recipe / news breakdown** | `concept_hero` (Concept Hero Banner) | `16:9` or `4:3` | `state/sheet_renderer.py` | 1-second scroll-stopper (eyebrow + big headline + 1-line summary + pill strip or simple flow). Zero text duplication. |
| **1 standalone copy-paste prompt** | `prompt_window` (Compact Prompt Window) | `4:5` or `1:1` | `state/sheet_renderer.py` | Clean dark editor window + 2 to 4 short "how to run" bullets. High bookmark pull without filler sections. |
| **1 copy-paste prompt + binary rule (Cut vs Keep, Bad vs Good)** | `prompt_split` (Prompt Window + 2-Col Split) | `4:5` or `1:1` | `state/sheet_renderer.py` | Dark copyable prompt window on top + crisp equal 2-column contrast table underneath. |
| **Editing rule, dos/don'ts, Trigger -> Example, checklist** | `checklist_table` (Checklist / Rule Table Card) | `4:5` or `1:1` | `state/sheet_renderer.py` | Crisp 2-column split or numbered rule -> example table readable in 3 seconds on mobile. |
| **Full multi-agent system, org chart, or deep multi-step playbook** | `blueprint` (Full Blueprint Sheet, default) | Tall `3:4` | `state/sheet_renderer.py` | Reserved strictly for genuinely dense multi-step systems so it stays high-signal and never feels repetitive. |
| **Daily / weekly workflow, cron cadence, posting schedule** | `schedule_grid` (Schedule / Cadence Grid) | `16:9` or `4:3` | `state/sheet_renderer.py` | 3 to 7 day/time-block columns + slim summary strip for time-based loops. |
| **10 to 30 commands, skills, prompts, or swipe resources** | `reference_index` (2-Col / 3-Col Directory) | `4:5` | `state/sheet_renderer.py` | 1 to 2 line post text; image IS the saveable directory (dark anchor tile + clean columns). |
| **Personal numbers, live proof, or dissecting a tweet / UI** | `screenshot` (Raw or Annotated Screenshot) | Native crop | Raw capture (+ red callouts for teardowns) | Untouched screenshot for personal numbers/proof (`22.5k` median reach); annotated callouts for teardowns. |
| **Big prompt pack or multi-part workflow (5+ items/steps)** | `cover_slide` + multi-slide pack | `4:5` | `state/sheet_renderer.py` | High-contrast editorial cover slide + 2 to 4 focused sheets so slide 1 stops the scroll cleanly. |

## 2. Shared Visual DNA (Canvas, Surface, and Typography Tokens)

- **Outer frame:** `1060px` wide, `#FFFFFF` background, padding `24px 26px 22px 26px`, centered flex column.
- **Main sheet container (`.sheet`):** `100%` width (`1008px` inner), `#F4F3EF` warm-paper fill, `border-radius: 32px`, `1px solid #E5E3DC`, `box-shadow: 0 2px 14px rgba(0, 0, 0, 0.035)`.
- **Fonts:** `Inter` (weights 400, 500, 600, 700, 800) for titles and body copy; `JetBrains Mono` (weights 400, 500, 600, 700) for eyebrows, tags, step pills, metadata chips, code/prompt headers, and footer credits. Fallback stack: `-apple-system, BlinkMacSystemFont, sans-serif` and `monospace`.
- **Ink palette:**
  - Primary heading: `#111111`
  - Body strong: `#141414` / `#161616`
  - Body secondary: `#4C4A43` / `#524F48`
  - Muted subtitle / tags: `#96938B`, `#8E8B83`, `#7D7A72`
- **Accent palette (status dots, split badges, step highlights, official mascot tiles):**
  - Purple `#8454F0`
  - Pink `#F03C6C`
  - Rose `#E11D48` (soft tint `#FEF2F2` / border `#FECACA` for `CUT` / `AVOID`)
  - Orange `#F87216`
  - Amber `#E9B308`
  - Green `#18C054` / `#16A34A` (soft tint `#F0FDF4` / border `#BBF7D0` for `KEEP` / `PASS`)
  - Teal `#24C0B4`
  - Blue `#3B82F6`
  - Dark anchor `#121212` / `#141414`

## 3. Structural Anatomy

### 3.1 Full Blueprint Sheet (`format: "blueprint"`, default)

1. **Hero Band (`.hero-band`):**
   - Background: `radial-gradient(680px 270px at 36% 18%, rgba(255, 255, 255, 0.84) 0%, rgba(255, 255, 255, 0) 70%), linear-gradient(180deg, #ECEAE3 0%, #F4F3EF 100%)`, bottom border `1px solid #E5E3DC`.
   - **Top metadata row (`.top-meta`):** left uppercase mono eyebrow (`11px`, `letter-spacing: 0.14em`, `#8E8B83`), right 1 to 2 `.mini-chip` badges (`#FFFFFF` at 88% opacity, `1px solid #E2DFD7`, `border-radius: 9px`, `10px` mono).
   - **Flow / Architecture SVG Diagram (`.diagram-svg`, `max-width: 920px`):** crisp rounded nodes (`rx="22"`, white tile `#FFFFFF` with soft drop shadow), `#D5D2CA` 2px connectors, and authentic flat Grok Bot mascots ONLY when bots are the subject. Never use generic clip art or stock icons.
   - **Centered Hero Copy (`.hero-copy`):** `.hero-title` (`48px`, weight `800`, 3 to 6 words), `.hero-sub` (`33px`, weight `700`, 3 dot-separated parts), optional `.hero-credit`, `.hero-pills` (`.pill-dark` + `.pill-light`).
2. **Body Section (`.body-section`, `gap: 14px`):**
   - **Dark Anchor Card (`.card.dark`, `#121212`):** opening mission, core drop-in prompt, or primary rule.
   - **White Content Cards (`.card`, `#FFFFFF`, `border-radius: 18px`, `1px solid #E6E4DC`):** compose 2 to 3 distinct blocks from `.two-col`, `.steps-grid`, `.arms-row`.
   - **Dashed Closing Card (`.card.dashed`, `#FAF9F6`, `1.5px dashed #CFCBC1`):** final output, scorecard, verification gate, or takeaway grid (`.step4-grid`).

### 3.2 Compact Formats (`prompt_split`, `prompt_window`, `concept_hero`, `checklist_table`, `schedule_grid`, `reference_index`, `cover_slide`)

- **Compact Header (`.compact-hero`):** replaces the tall diagram hero band on compact cards with a tight top metadata row + left-aligned `42px` title + `18px` subtitle + optional right-aligned dark action pill, keeping `4:5`, `1:1`, or `16:9` cards readable on X mobile without tapping.
- **Prompt Editor Window (`.prompt-window`):** `#121212` card with `#1B1B1D` mono top bar (3 subtle window dots + white pill + mono label + right tag), numbered or structured prompt lines (`15.5px`, generous line-height `1.58`), and optional bottom safety note.
- **Balanced Split Comparison (`.split-grid`):** equal `1fr 1fr` white cards with clear semantic contrast (e.g., rose `×` rows for `CUT` / `AVOID` vs green `✓` rows for `KEEP` / `DO`).

### 3.3 Sheet Footer & Watermark (Required on Every Designed Graphic)

- **`.sheet-footer`:** `10px` `JetBrains Mono` uppercase `#939088`, left = blank by default (include `SOURCE: <verified source or URL>` ONLY when citing external stats/numbers on the sheet or explicitly crediting a primary source), right = `<SHEET TYPE> · @ALI_HOMSI`.
- **`.handle-pill` (centered below `.sheet`):** dark `#111111` rounded pill (`border-radius: 999px`) with the small circular Grok Bot eye icon + `@Ali_Homsi` in `Inter` `13.5px` weight `600`.

## 4. Content & Anti-Slop Rules for Visuals

- 2026-12-30 Damascus, Post Lab v6 only. Keep the typography, palette and signature. Prefer a graph that shows the measured relationship clearly over another set of bars. Use paired dots for measured comparisons like D146, a line for ordered observations and a scatter plot for paired quantities across cases. Label units, sample and source. Vary the layout across the batch. Follow the [v6 graph choice](../writer/postlab-v6.md#choose-the-graph-from-the-evidence) and skip older edit history below.

- **Image must earn its tap:** Pick the format from Section 1's decision matrix BEFORE rendering. Never bolt on a decorative graphic for a 2-line opinion post, and never force a 1-prompt post into a tall 4-section blueprint.
- **No post/image duplication:** If the post text holds the steps, use `concept_hero`. If the image holds the prompt, checklist, or directory, keep the post text as a concise pointer or framing hook.
- **Zero em dashes or en dashes:** Use middots (`·`), colons, periods, or commas.
- **Plain, direct copy:** No hashtags, no private goals, no invented numbers, no vague benefit claims.
- **Minimum output resolution:** Rendered at `1060px` width (`2x` device scale factor -> `2120px` crisp PNG) via headless Chrome (`state/sheet_renderer.py`), well above the `600px` `lint-images.py` minimum.
- **Required draft metadata:** Every rendered graphic records `image_path`, full `image_text` (all visible words and digits on the graphic), concise `alt`, and `source_line` when digits appear.

## 5. Learned Visual Preferences (Auto-Updated From Ali's Edits)

- 2026-12-30 Damascus, Ali on D146. For v6 use the graph preference in section 4. Existing preferences in this section remain available to the other routes.

Every time Ali requests a visual edit in chat or the dashboard (colors, typography, density, card layout, diagram style, pills, watermark), append a dated bullet below immediately so every future graphic follows it.

- 2026-12-15 (Baseline): Warm-paper `#F4F3EF` rounded 32px sheet on `#FFFFFF` outer frame, `#121212` dark anchor card for the core prompt/mission, crisp white modular step cards, dashed final scorecard card, subtle footer credit, and dark `@Ali_Homsi` handle pill at the bottom (`notes/grokbot-skill-audit.html`).
- 2026-12-15 (D42): When a sheet is a straight copyable guide or prompt blueprint, keep it purely actionable without forced personal stories or filler examples.
- 2026-12-16 (Ali Post-Quality Audit, HARD): Every sheet attached to a tutorial or workflow MUST be **100% general, concrete, and directly copyable** (a real pasteable prompt, runnable checklist, or clean blueprint anyone can reuse in their own project). Never render abstract summary sheets or leak Ali's private CoS specifics (like billing walls, public-account rules, or internal bridge hacks) inside a public sheet.
- 2026-12-16 (Consolidated Historical Visual Lessons from Dec 2026 dashboard redrafts): Keep every number/step count 100% identical between post text and sheet text (never say 6 formats in post and 10 in image); tie every visual angle directly to the post's real content (never vague filler); include flat Grok Bot mascots ONLY when Grok Bot is the actual topic.
- 2026-12-16 (Ali Footer Preference): Omit `SOURCE: <url>` from the sheet footer on standalone prompt/workflow sheets so the footer stays clean (`<SHEET TYPE> · @ALI_HOMSI` + `@Ali_Homsi` handle pill). Only print `SOURCE:` in the footer when citing external stats/benchmarks on the sheet or explicitly crediting a primary source.
- 2026-12-16 (Ali Image Format Library, LOCKED & EXTENSIBLE): Do NOT default every post to the tall 4-section `blueprint` template. Pick from the locked Section 1 Format Library (`none`, `concept_hero`, `prompt_window`, `prompt_split`, `checklist_table`, `blueprint`, `schedule_grid`, `reference_index`, `screenshot`, `cover_slide`) based on post-text payload and topic geometry, keeping the shared `#F4F3EF` / `#121212` / `Inter` + `JetBrains Mono` / `@Ali_Homsi` visual DNA across all designed formats. Expand Section 1 as new winning formats emerge.
- 2026-12-29 (Ali, D130) Simplify research graphics for founders. Name the writer and reviewer in each comparison so readers can skip the paper’s abbreviations. Say which models the study tested and connect the finding to the action the reader can take. Keep separate labels on separate lines in the transcript.
