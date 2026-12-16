# Official Grok Bot mascot catalog (Day 1 v2)

Derived from local reference images only. No X reads, no WebSearch, no guessed designs. Colors are sampled from the files (JPEG plus glow darkens a flat fill; reported hex is the median saturated body pixel unless noted).

## Shared language

- Flat, saturated fills. No surface pattern or texture on the body in any local reference (solid color only).
- Two white rounded-pill eyes, parallel, slightly slanted clockwise about 8-16 degrees (the large black cover mascot slants closer to 18-22). Eyes sit in the upper-middle of the face, close together.
- On dark composites, a soft bloom in the body color sits behind the mascot. On light grounds (Denche #6, #20) there is no glow; eyes stay white (clear on d20).
- Accessories are simple white line icons parked on a corner (bars, clipboard, lightning, magnifier, speech, wifi, target-dollar, document).
- Silhouettes are distinct. This is the main difference from the Day 1 v1 images, which used the same circle or ellipse in different colors, and from Denche #6 / #11, which also use same-shape circles in a typographic roster. The high-engagement composites and the official cover pile are the shape source.

## Canonical 8 from Denche #21 (`ryan-denche-raw/img/d21_1.jpg`, "my setup", 1200x675)

These are the primary shapes and role colors.

| Role | Silhouette | Median body hex | Accessory | Notes |
|------|------------|-----------------|-----------|-------|
| Analytics Coach | Nearly circular plump blob (slightly wider than tall) | `#23C55E` | bar chart, top left | Most circular of the set |
| Post-Mortem | Rounded square / squircle | `#F87216` | clipboard, top left | Square silhouette, saturated orange |
| Hook Lab | Squircle, slight wobble | `#13B8A7` | lightning, bottom left | Teal |
| Researcher | Squircle | `#3B82F6` | magnifier, top left | Medium blue |
| Reply Radar | Circle | `#F43F5E` | speech bubble, top right | Watermelon / coral |
| News Radar | Circle (very slight oval) | `#07B6D5` | wifi, bottom right | Cyan |
| Sponsorship Hunter | Wide rounded rectangle (about 1.4x wider than tall) | `#6366F1` | target with dollar, bottom right | Periwinkle; the clearly non-circular body in this set |
| Invoice Chaser | Squircle | `#E9B308` | document, bottom right | Gold / amber |

## Variants (same language, different color-to-role mapping)

Denche does not lock one color to one role across posts. Catalog the variants; do not pretend they are one consistent skin.

From Denche #28 (`d28_1.jpg`, 1200x675):

- Hook Lab: lime squircle, slightly rotated, `#85CC16`, lightning on the right
- Reply Radar: royal-blue circle, `#2563EA`, speech on the left
- Post-Mortem: irregular pink blob, about `#F0405E`, magnifier on the top right (flood sample was noisy because of glow; color matches the #21 Reply Radar pink family)
- Invoice Chaser: yellow squircle, `#F5CC16`, document

From Denche #20 (`d20_1.jpg`, 1200x630):

- A plump green oval / wide circle, median `#2DB65E`, white slightly slanted pills, no accessory, peeking over a notification card. The card is labeled "Sponsorship Hunter Bot" even though #21 paints that role periwinkle. Another color-role swap.

From the official cover pile (`/workspace/x-growth/competitors/denche-setup.jpg`, 3200x1800):

Flat fills on a light card, white slanted pills, no accessories, mixed silhouettes stacked on the right:

- Black circle (large, front): `#111111`, larger and more slanted white eyes. Default / lead mascot.
- Green rounded square: `#18C054`
- Blue rounded tall blob (arch / plump rounded form): `#3078F0`
- Orange wide rounded rectangle: `#FC9C00`
- Teal / mint circle: `#24C0B4`
- Purple rounded square: `#8454F0`
- Pink rounded square / squircle: `#F03C6C`
- Yellow circle (smaller, back): `#F0CC0C`

## Other local references (not used as the shape source)

- Denche #6 schedule and #11 "30 Grok Bots" menu: small same-shape circles with two pill eyes, colors grouped by job (green / purple / blue / orange / cyan / pink). Useful for roster typography, not for silhouette variety.
- Individual prompt cards `competitors/denche-1-researcher.jpg` through `denche-8-post-mortem.jpg`: rounded-square icon in the header with two white vertical pills (Researcher header icon is mint rounded-square). Prompt typography reference, not a full body.
- `/workspace/x-growth/ideas/media/grok-bot-team-mascots.png`: Ali's earlier team graphic (purple hexagon Morning Briefer, blue triangle Reply Drafter, orange cloud Competitor Watch, green speech-bubble Copy Humanizer, black circle Chief of Staff). These shapes are not in the official Denche / cover set, so they are not used in the Day 1 v2 images.
- Day 1 v1 post images: generic same-shape colored blobs with dark eyes. Replaced.

## What was fixed versus Day 1 v1

- Shape: v1 used one ellipse / circle for every bot. v2 uses the official mix (circle, squircle, wide rounded rect, irregular blob, plump oval, rounded square, tall arch blob), taken from d21, d28, d20, and denche-setup.jpg.
- Color: v1 picked decorative palettes. v2 uses sampled official hex (tables above).
- Surface: v1 and the official set are both flat; no pattern was added because none appears in the references.
- Eyes: v1 used dark slanted pills. Official dark-ground and light-ground close-ups show white slanted pills. v2 follows the pixels, not the older study phrase "dark slanted pill eyes".
- Use: mascots appear only where they are part of the setup (the three clock bots on post 1, the 17-bot team and watcher on post 5). Posts 2, 3, 4 and 6 have no mascots.

## Sheet

`/workspace/x-growth/visuals/day1-v2/mascot-sheet.png` redraws the canonical 8, the cover-pile shapes, and the 17-bot roster used in post 5, as SVG / HTML (no AI image generation).
