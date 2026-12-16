# Dense chart redesign briefs

Prepared Monday, Nov 30, 2026, about 10:45 PM Asia/Damascus (UTC+3), for Ali Homsi. These briefs are for X Visual Studio. They densify the live dashboard charts so they match @MaximLevoshin's packed typologies chart, not our current sparse grids.

Do not redesign or replace images for the cooked-object cards listed in section 3. Those should be dismissed, not densified.

## 1. Example density

Ali's example: https://x.com/MaximLevoshin/status/2127406923691790601

That URL is a quote, posted 5:18 PM Asia/Damascus (`2026-11-30T14:18:30.000Z`), text "TIL wife's drive engagement better then cars". The quote itself had about 967 views and 2 bookmarks at retrieval, so it is not the outlier. The chart is on the quoted original, [How cooked is your wife](https://x.com/MaximLevoshin/status/2127255399451550107), 7:16 AM Asia/Damascus, now about 1.70M views, 2.9k bookmarks, 2.5k likes.

Saved copy: `/workspace/x-growth/competitors/maxim-dense-example.jpg` (JPEG, 1600x1400, from `https://pbs.twimg.com/media/HYWHgmQWMAAw9OZ.jpg`). Use this file as the density and style reference.

What the example actually contains:

- Type: 2-axis meme typologies chart, not a bar, line, or map.
- Canvas: white background, about 1600x1400.
- Title: bold black, two lines, top left: "How cooked is your wife?"
- Handle: @maximlevoshin, small, top right. Our versions stay @Ali_Homsi.
- Axes: thin black cross through the middle, arrowheads on all four ends. Up and down labels in black: "Wife is happy" / "Wife is unimpressed". Left label in green: "Chill". Right label in red: "Chaotic".
- Corner labels, faint gray: Chill and she's happy; Chaotic but she's happy; Chill and unimpressed; Chaotic and cooked.
- Bottom-right quadrant has a light gray dotted fill. The other three quadrants stay white.
- Data: about 95 to 100 emoji + short-label items, packed tightly across all 4 quadrants, small type, items allowed near the axes, slight overlap OK. Mix of short types ("Bookclub wife") and quoted phrases ("'I'll fix it this weekend' (3 years ago)").
- Footer, small gray, bottom left: "Based on vibes and shared calendars. Not marriage advice."

Our live charts use the same frame but only 15 to 32 items, with large empty gaps. Idea 1 (husband) visually has 28 items. Idea 23 (move in Europe) visually has about 29. That is the gap to close. Aim for about 80 to 100 labeled items on typologies charts, and about 60 to 72 on city, money, and similar charts (names need to stay readable). Do not stop at 25 to 50 if the canvas can hold more without turning into mush.

## 2. Style bible for every redesign

- Keep the same title, axes, corner labels, and footer as the live card. Same angle. Do not reframe into a new joke.
- White background, 1600x1400, same family as the example and the current maxim-N.png files.
- Bold black title, two lines if needed, top left. @Ali_Homsi top right.
- Thin black cross, arrow labels, left axis label green, right axis label red, up/down black.
- Faint gray corner labels. Light dotted fill only in the bottom-right quadrant.
- Every item is a small emoji plus a short label. Pack them. Vary position so it does not look like 4 neat 2x4 grids.
- No fake statistics, no source logos, no 'n = ' annotations, no watermarks besides @Ali_Homsi.
- Placement is opinion and vibes, unless the brief says otherwise. Do not add numbers the original idea did not claim.
- If a brief is flagged 'according to grok', keep those three words in the title only if the label set is actually Grok-generated. If not, drop them. This is still unresolved for Ali. Keep the rest of the title.
- Output file name: `maxim-dense-{N}.png` for idea N. One chart per idea.
- Local current files, for comparison: `/workspace/x-growth/ideas/media/maxim-{N}.png`.

## 3. Cooked-object cards to dismiss, not redesign

Ali: the how cooked is your "object" options are bad, don't go for those. These 18 live cards are that frame, plus close variants (membership, brand, place, document, institution). Person, life-stage, event, and "where / how smart people" charts stay and get densified.

Card IDs below are computed as 616 + idea number, from the sequential imports (idea 1 = card 617, idea 61 = card 677). Confirm in the dashboard before any dismiss click.

| Idea | Card | Text | Kind |
| --- | --- | --- | --- |
| 61 | 677 | how cooked are your sneakers | possession |
| 62 | 678 | how cooked is your handbag | possession |
| 63 | 679 | how cooked is your fragrance | possession |
| 64 | 680 | how cooked are your sunglasses | possession |
| 65 | 681 | how cooked is your laptop | possession |
| 66 | 682 | how cooked are your headphones | possession |
| 67 | 683 | how cooked is your coffee setup | possession |
| 68 | 684 | how cooked is your suitcase | possession |
| 69 | 685 | how cooked is your stroller | possession |
| 70 | 686 | how cooked is your bike | possession |
| 71 | 687 | how cooked is your credit card | possession |
| 72 | 688 | how cooked is your gym | close variant: place/membership |
| 73 | 689 | how cooked is your airline | close variant: brand |
| 74 | 690 | how cooked is your US state | close variant: place |
| 75 | 691 | how cooked is your European country | close variant: place |
| 76 | 692 | how cooked is your Asian country | close variant: place |
| 77 | 693 | how cooked is your passport | close variant: document/status |
| 78 | 694 | how cooked is your university | close variant: institution |

**Dismiss tooling (do not run this pass):**

- `grok.ideas.v1` has no dismiss field. Unknown fields are ignored and not stored, so a drop cannot mark a card dismissed.
- The drop SSH command can only import a JSON file. The export SSH command is read-only. Neither dismisses a card. Any other remote command on those keys is refused.
- The dashboard already dismisses ideas in the Post ideas tab: one card via `setIdeaStatus`, or bulk via `setIdeasStatusBulk` (the bulk bar allows up to 10 at a time). Status becomes `dismissed`. Reason slugs: `meh`, `topic`, `repeat`, `voice`, `facts`, `weak`, `other`, plus an optional note (1 to 300 characters). Undo back to `new` is supported.
- `replaces_idea_id` on a later ideas drop rewrites an open card in place and logs a redraft. That is the path for these densified images, not for dismissing the object cards.
- Ali can dismiss the 18 cards in the dashboard (two bulk passes of 10 and 8, reason `topic` or `weak`, note e.g. "cooked-object frame, skip"). Do not SSH a dismiss, and do not issue a drop for it.

## 4. Chart inventory (62 to densify)

Excluded: ideas 61-78 (object / close variants) and all text-only lists (41-60, 101-120). Remaining charted ideas: 1-40 and 79-100.

| Idea | Card | Current points | Target points | Current file / hash | Title |
| --- | --- | --- | --- | --- | --- |
| 1 | 617 | 28 | 88 (typologies) | `maxim-1.png` / `17b69a12fe373bf371088ffece45365e.png` | how cooked is your husband |
| 2 | 618 | 25 | 80 (typologies) | `maxim-2.png` / `e3421a9d5f1230948c357aee9177fc7e.png` | how cooked is your boyfriend |
| 3 | 619 | 24 | 77 (typologies) | `maxim-3.png` / `fa40cee87ec3bed54e0c555d4e37b685.png` | how cooked is your girlfriend |
| 4 | 620 | 22 | 76 (typologies) | `maxim-4.png` / `ea59a48aff5779bf6c4e856fc1a788f0.png` | how cooked is your mother-in-law |
| 5 | 621 | 24 | 81 (typologies) | `maxim-5.png` / `dc7e7e7330ac8365cfa61dcf43360f0a.png` | how cooked is your dad |
| 6 | 622 | 24 | 80 (typologies) | `maxim-6.png` / `37e3868000ab260e0ec25fc02678d5b3.png` | how cooked is your mom |
| 7 | 623 | 22 | 77 (typologies) | `maxim-7.png` / `977f1308b7c754256472d9d76c67ca68.png` | how cooked is your best friend |
| 8 | 624 | 22 | 78 (typologies) | `maxim-8.png` / `19e3bfa9d10e5f00cddf664ad186f86b.png` | how cooked is your boss |
| 9 | 625 | 20 | 78 (typologies) | `maxim-9.png` / `96baf42d06dc238de75f009e4629b287.png` | how cooked is your coworker |
| 10 | 626 | 20 | 78 (typologies) | `maxim-10.png` / `2863ad07d4a63e899984681ad3e77363.png` | how cooked is your roommate |
| 11 | 627 | 20 | 78 (typologies) | `maxim-11.png` / `3839531a6935dc3e2ce8a50459b42b29.png` | how cooked is your neighbor |
| 12 | 628 | 21 | 77 (typologies) | `maxim-12.png` / `55906d8b8cf789c41851cb03759b39fe.png` | how cooked is your group chat |
| 13 | 629 | 22 | 78 (typologies) | `maxim-13.png` / `319314b1bfdc01753c5689a7c18f0e8b.png` | how cooked is your wedding |
| 14 | 630 | 21 | 79 (typologies) | `maxim-14.png` / `c69c80d22f409a3440b4624c69279ccd.png` | how cooked is your kid's birthday party |
| 15 | 631 | 27 | 76 (typologies) | `maxim-15.png` / `9bdf35f400d7dccdf091cd4e1d85d367.png` | how cooked is your life around 30 according to grok, women edition |
| 16 | 632 | 24 | 78 (typologies) | `maxim-16.png` / `880a6dd4981e95d32dc92654656da703.png` | how cooked is your life around 25, men edition |
| 17 | 633 | 26 | 77 (typologies) | `maxim-17.png` / `2389df1a946ba80c72b4e9a54ed3ba13.png` | how cooked is your life around 35 according to grok, men edition |
| 18 | 634 | 25 | 77 (typologies) | `maxim-18.png` / `6de4fe92b525e93f5317a5d20f4c17de.png` | how cooked is your life after 50 according to grok, men edition |
| 19 | 635 | 24 | 78 (typologies) | `maxim-19.png` / `fbc9eb2acd0a6b800f5dce7d6f8fd72f.png` | how cooked is your life after 50, women edition |
| 20 | 636 | 23 | 76 (typologies) | `maxim-20.png` / `595598a2c030f3a8982d809e7844e4ee.png` | how cooked is your life around 20, women edition |
| 21 | 637 | 23 | 77 (typologies) | `maxim-21.png` / `451bf05baf5d078d3640d16961159fdb.png` | how cooked is your life after 40 according to grok, dad edition |
| 22 | 638 | 23 | 74 (typologies) | `maxim-22.png` / `ae5094847ef5a7e95eb4d467eda50ae4.png` | how cooked is your life around 30, mom edition |
| 23 | 639 | 32 | 72 (places/money/list-chart) | `maxim-23.png` / `c9c9d2706f5c634af141dcaf3dc3a47d.png` | where smart people move in Europe |
| 24 | 640 | 21 | 71 (places/money/list-chart) | `maxim-24.png` / `a11fbeb6bcbb875db6d1c1e9c9e79406.png` | where smart people move in Canada |
| 25 | 641 | 23 | 72 (places/money/list-chart) | `maxim-25.png` / `b62eea9026773fe2de92673cf31bfbe8.png` | where smart people move in Germany |
| 26 | 642 | 23 | 72 (places/money/list-chart) | `maxim-26.png` / `626cc4c53853c288b858ebbcd3e9ad8a.png` | where smart people retire in Europe |
| 27 | 643 | 23 | 72 (places/money/list-chart) | `maxim-27.png` / `e8531721ffd603acd82e77de0335584a.png` | where smart people retire abroad |
| 28 | 644 | 24 | 71 (places/money/list-chart) | `maxim-28.png` / `d08570bf2545af3ec86ba49c44e605d8.png` | where smart people raise their kids in Europe |
| 29 | 645 | 24 | 70 (places/money/list-chart) | `maxim-29.png` / `e49fbf3f7ff03144287353f5c6a32c24.png` | where smart people raise their kids in the world |
| 30 | 646 | 22 | 70 (places/money/list-chart) | `maxim-30.png` / `31284f0a17cd1c98aec507c63ac3d465.png` | where smart people date women in Europe |
| 31 | 647 | 22 | 72 (places/money/list-chart) | `maxim-31.png` / `5291232900087d4161bf5853a826f44b.png` | where smart people date men in the US |
| 32 | 648 | 21 | 70 (places/money/list-chart) | `maxim-32.png` / `e5774c878618cd45c1d969fcbce86c9c.png` | where smart people move in the UK |
| 33 | 649 | 17 | 69 (places/money/list-chart) | `maxim-33.png` / `a3f97076a6d245740395783c7afee684.png` | where smart people move in Australia |
| 34 | 650 | 20 | 72 (places/money/list-chart) | `maxim-34.png` / `b3dabf8d09cd17cd9526a37f10666250.png` | where smart people spend christmas |
| 35 | 651 | 24 | 72 (places/money/list-chart) | `maxim-35.png` / `12300834bca3b392436b13059f4d53a7.png` | where smart people put their money in 2027 |
| 36 | 652 | 20 | 72 (places/money/list-chart) | `maxim-36.png` / `47ab56ce6109041ac64bdf452ac72c6a.png` | where smart people put their money in Europe |
| 37 | 653 | 22 | 71 (places/money/list-chart) | `maxim-37.png` / `db1edbafe9152e7ca3724cc16b4a511e.png` | where smart people earn their first $100k (according to grok) |
| 38 | 654 | 20 | 71 (places/money/list-chart) | `maxim-38.png` / `611a7b943272beca90f1e3802aed7b20.png` | where smart people earn their first $1M in Europe (according to grok) |
| 39 | 655 | 20 | 71 (places/money/list-chart) | `maxim-39.png` / `d35f66d705a141216cdd5e50881f9813.png` | where smart people spend their first $1M |
| 40 | 656 | 20 | 68 (places/money/list-chart) | `maxim-40.png` / `6cd51ea266dc4981a5c17e7898eaac53.png` | how smart people earn their first $1000 online (according to grok) |
| 79 | 695 | 19 | 77 (typologies) | `maxim-79.png` / `9d7321d9d7a512a96b4a7a811debd7b4.png` | how cooked is your sister |
| 80 | 696 | 18 | 78 (typologies) | `maxim-80.png` / `00dd622ff567e83e7ef5fb0382b0d996.png` | how cooked is your brother |
| 81 | 697 | 17 | 76 (typologies) | `maxim-81.png` / `48b2cc96bad2bd516bdb9bb6276bb306.png` | how cooked is your father-in-law |
| 82 | 698 | 17 | 77 (typologies) | `maxim-82.png` / `aa5148ea8373a19fbfafe48f89c65fcd.png` | how cooked is your grandma |
| 83 | 699 | 17 | 78 (typologies) | `maxim-83.png` / `76b0e1986244e1bcf43236d4f2e4b4a7.png` | how cooked is your ex |
| 84 | 700 | 16 | 77 (typologies) | `maxim-84.png` / `5fcd573e35391398eb56b30d5ea39da7.png` | how cooked is your landlord |
| 85 | 701 | 22 | 77 (typologies) | `maxim-85.png` / `4df6923bb8a167abb9d8ae496b99eb5d.png` | how cooked is your life around 35, women edition |
| 86 | 702 | 20 | 76 (typologies) | `maxim-86.png` / `0971b8118ea361b848bb3ad00e65aa3a.png` | how cooked is your life around 25, women edition |
| 87 | 703 | 20 | 77 (typologies) | `maxim-87.png` / `89b0246aa8b12c69199a392016125a93.png` | how cooked is your life around 60 according to grok, men edition |
| 88 | 704 | 19 | 78 (typologies) | `maxim-88.png` / `155ab15af888af3f4e915b32ac3d47df.png` | how cooked is your life around 60, women edition |
| 89 | 705 | 18 | 74 (typologies) | `maxim-89.png` / `9de40bf1bbb7a7f07fb9198b9f7776dd.png` | how cooked is your life as a new dad (according to grok) |
| 90 | 706 | 17 | 72 (typologies) | `maxim-90.png` / `c65e215ca277a4ee1b84ea721bc9d0b1.png` | how cooked is your life as a new mom |
| 91 | 707 | 21 | 71 (places/money/list-chart) | `maxim-91.png` / `3cf434ac8b2e1570e27606141eb01923.png` | where smart people move in Asia |
| 92 | 708 | 18 | 70 (places/money/list-chart) | `maxim-92.png` / `f28d6e78d9e6784994c6ef0db5ae71e7.png` | where smart people move in Latin America |
| 93 | 709 | 16 | 70 (places/money/list-chart) | `maxim-93.png` / `4bb931f079c2495411268098f6b8a609.png` | where smart people move in Spain |
| 94 | 710 | 17 | 71 (places/money/list-chart) | `maxim-94.png` / `5191216fd3ccdd46eb8ee02917bf0c6f.png` | where smart people move in Italy |
| 95 | 711 | 16 | 68 (places/money/list-chart) | `maxim-95.png` / `750c57122499ce5bfdf9e8592111914b.png` | where smart people move in France |
| 96 | 712 | 15 | 67 (places/money/list-chart) | `maxim-96.png` / `dc2a82a5366440e7418264aab918a82f.png` | where smart people move in the Nordics |
| 97 | 713 | 18 | 71 (places/money/list-chart) | `maxim-97.png` / `ee69adb8d27b5c06137e351845b73028.png` | where smart people retire in Asia |
| 98 | 714 | 20 | 71 (places/money/list-chart) | `maxim-98.png` / `d6388f5849b21f3f3fef4b239dbcb563.png` | where smart people raise their kids in the suburbs |
| 99 | 715 | 18 | 70 (places/money/list-chart) | `maxim-99.png` / `828430f949ab558509544c62eb666e6a.png` | where smart people go on their honeymoon |
| 100 | 716 | 20 | 70 (places/money/list-chart) | `maxim-100.png` / `cd9939c3b9e2e54cd27d8e35596cf1f0.png` | where smart people study abroad |

Flagged 'according to grok' placeholders (keep the three words only if Grok really generated the labels): ideas 15, 17, 18, 21, 37, 38, 40, 87, 89.

## 5. One brief per chart

### Idea 1 · card 617 · how cooked is your husband

- Current chart: `/workspace/x-growth/ideas/media/maxim-1.png`. Uploaded hash: `17b69a12fe373bf371088ffece45365e.png`.
- Current point count: 28 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 88. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your husband
- Axes (unchanged): up Husband is happy; down Husband is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and one group chat. Not marriage advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 23 items**

Grill dad husband; Golf husband; Air fryer husband; Costco husband; Dad joke husband; Board game husband; Fishing husband; Cooks on sundays husband; Lawn husband; Hardware-store husband; Sourdough husband; Book husband; Puzzle husband; Bird-feeder husband; Early-coffee husband; Podcast-in-the-garage husband; Weather-app husband; Dog-walk husband; Slow-cooker husband; Sunday-paper husband; Thermostat-is-fine husband; DIY-on-youtube husband; Backyard-tomatoes husband

**top right (Chaotic but happy) · 22 items**

Fantasy football husband; Home gym husband; Marathon husband; Smoker BBQ husband; Coffee nerd husband; Plans the trip husband; Startup husband; Crossfit husband; Van-life husband; Pilot-lessons husband; Boat husband; Crypto-and-a-smile husband; Soccer-coach husband; Scout-leader husband; Surfer husband; Ski-every-weekend husband; Pickleball husband; Triathlon husband; Hot-sauce husband; New-hobby-every-month husband; Coaches three teams husband; Always-hosting husband

**bottom left (Chill and unimpressed) · 22 items**

'I'll fix it this weekend' husband; Spreadsheet husband; Garage husband; Thermostat police husband; Podcast husband; 'Just 5 more minutes' husband; Quiet-in-the-den husband; History-channel husband; One-eyebrow husband; 'I told you so' husband; Crossword husband; Early-to-bed husband; PhD husband; Dry-humor husband; 'I'm fine' husband; Editor husband; Architect husband; Minimalist husband; 'I have a book' husband; Forgot-the-anniversary husband; Doomscrolling husband; 'Does everything' husband

**bottom right (Chaotic and cooked) · 21 items**

Crypto husband; Smart home husband; 'Where are my keys' husband; Sim racing husband; Reddit husband; Sleeps through the baby husband; Fixes nothing husband; 'Honey, I quit. It's a startup' husband; Bought a boat without asking; Group-chat admin husband; 'We're hosting' husband; Home-reno, year 6 husband; Always-on-slack husband; '17 activities' husband; Founder working at 2 AM; Perfectionist husband; Thermostat war; Fantasy-league-commissioner husband; New-truck-we-can't-afford husband; Third-dog surprise husband; PTA but make it worse husband

---

### Idea 2 · card 618 · how cooked is your boyfriend

- Current chart: `/workspace/x-growth/ideas/media/maxim-2.png`. Uploaded hash: `e3421a9d5f1230948c357aee9177fc7e.png`.
- Current point count: 25 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 80. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your boyfriend
- Axes (unchanged): up Girlfriend is happy; down Girlfriend is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and screenshots. Not relationship advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Golden retriever boyfriend; Philosophy major; Band guy; Home-cook boyfriend; Board-game boyfriend; Bookstore boyfriend; Plant boyfriend; Film-photography boyfriend; Vinyl boyfriend; Picnic boyfriend; Crossword boyfriend; Dog-park boyfriend; Farmers-market boyfriend; Thrift-store boyfriend; Yoga boyfriend; Coffee-shop boyfriend; 'I made you a playlist' boyfriend; Hiker boyfriend; Museum boyfriend; Letter-writer boyfriend

**top right (Chaotic but happy) · 21 items**

Gym bro; Finance bro; Startup founder boyfriend; Run club boyfriend; DJ boyfriend; Travel boyfriend; Pilot boyfriend; Crypto-but-chill boyfriend; Climbing-gym boyfriend; Festival boyfriend; Motorcycle boyfriend; Chef boyfriend; Med-school boyfriend; Pro-athlete boyfriend; Content-creator boyfriend; Van-life boyfriend; Always-has-a-plan boyfriend; Surfer boyfriend; Ski boyfriend; Networker boyfriend; Six-group-chats boyfriend

**bottom left (Chill and unimpressed) · 20 items**

Situationship; 'I need space' boyfriend; Dry-text boyfriend; One-word-replies boyfriend; 'My phone died' boyfriend; Always-watching-a-series boyfriend; Gaming-until-3am boyfriend; 'I'm not ready' boyfriend; Forgot-the-date boyfriend; Ex-still-in-recents boyfriend; Avoidant boyfriend; 'Let's play it by ear' boyfriend; Late-canceller boyfriend; Leaves-on-read boyfriend; 'I'm bad at gifts' boyfriend; Never-met-the-friends boyfriend; 'I don't do labels' boyfriend; Takes-3-days-to-text boyfriend; 'Work is crazy' boyfriend; Podcast-bro who never asks back

**bottom right (Chaotic and cooked) · 19 items**

Talks-about-the-exit boyfriend; 'I invested in my friend' boyfriend; Group-chat-with-exes boyfriend; Books-a-trip-for-two-then-invites-friends; Always-on-stories boyfriend; 'We're basically married' after 3 weeks; 'I quit, it's a startup' boyfriend; Borrowed-your-card boyfriend; Jealous-of-your-group-chat boyfriend; Conspiracy-podcast boyfriend; Day-trader boyfriend; 'Let's move in' after a month; Crypto-all-in boyfriend; Never-off-his-phone boyfriend; 'My ex was crazy' boyfriend; Double-life boyfriend; Love-bombs-then-disappears; Brings-the-whole-team-to-dinner; Fights-in-the-Uber boyfriend

---

### Idea 3 · card 619 · how cooked is your girlfriend

- Current chart: `/workspace/x-growth/ideas/media/maxim-3.png`. Uploaded hash: `fa40cee87ec3bed54e0c555d4e37b685.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your girlfriend
- Axes (unchanged): up Boyfriend is happy; down Boyfriend is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and screenshots. Not relationship advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Book club girlfriend; Plant mom; Picnic girlfriend; Farmers-market girlfriend; Home-cook girlfriend; Thrift girlfriend; Crossword girlfriend; Pottery girlfriend; Yoga girlfriend; Soft-life girlfriend; Library girlfriend; Sourdough girlfriend; Knit girlfriend; Museum girlfriend; Dog-mom girlfriend; Garden girlfriend; 'I made soup' girlfriend; Letter girlfriend; Film-camera girlfriend; Sunday-morning girlfriend

**top right (Chaotic but happy) · 21 items**

Pilates girlfriend; Matcha girlfriend; Run club girlfriend; Travel girlfriend; Skincare girlfriend; Startup girlfriend; DJ girlfriend; Ski girlfriend; Festival girlfriend; Content-creator girlfriend; Law-school girlfriend; Med-school girlfriend; Always-hosting girlfriend; Van-life girlfriend; Wedding-guest-every-weekend girlfriend; Climbing girlfriend; Surf girlfriend; Group-trip planner girlfriend; Pinterest girlfriend; CEO intern girlfriend; Worldschooling-later girlfriend

**bottom left (Chill and unimpressed) · 19 items**

Astrology girlfriend; 'I'm fine' girlfriend; Dry-humor girlfriend; One-eyebrow girlfriend; 'I told you so' girlfriend; Doomscrolling girlfriend; True-crime girlfriend; 'Does everything' girlfriend; Early-to-bed girlfriend; Leaves-you-on-read girlfriend; 'We need to talk' texter; Avoidant girlfriend; Forgot-your-birthday girlfriend; 'I'm busy this month' girlfriend; Re-watches-the-same-show girlfriend; Minimalist girlfriend; 'I have a book' girlfriend; Therapy-speak but calm girlfriend; Takes-a-week-to-reply girlfriend

**bottom right (Chaotic and cooked) · 17 items**

Sephora girlfriend; Lululemon girlfriend; Instagram influencer girlfriend; Group-chat admin girlfriend; 'We're hosting' girlfriend; '17 activities' girlfriend; Bought a dog without asking; Always-on-stories girlfriend; 'Honey, I quit' girlfriend; Perfectionist girlfriend; Tradwife-influencer girlfriend; Reality-TV girlfriend; PTA-in-training girlfriend; Home-reno, year 2 girlfriend; Triple-text-then-silent girlfriend; Jealous-of-your-sister girlfriend; Plans-the-wedding-in-month-two

---

### Idea 4 · card 620 · how cooked is your mother-in-law

- Current chart: `/workspace/x-growth/ideas/media/maxim-4.png`. Uploaded hash: `ea59a48aff5779bf6c4e856fc1a788f0.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 76. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your mother-in-law
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and holiday dinners. Not family advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 19 items**

Casserole MIL; Gift card MIL; Cruise MIL; Knitting MIL; Church MIL; Garden MIL; Book-club MIL; Sends-recipes MIL; Quiet-in-the-corner MIL; Brings-dessert MIL; Photo-album MIL; Early-to-bed MIL; Handwritten-card MIL; Seamstress MIL; Babysits-and-leaves MIL; Crossword MIL; Bird-watching MIL; Library MIL; Sourdough MIL

**top right (Chaotic but happy) · 18 items**

Spoils the grandkids MIL; Cruise-every-month MIL; Always-hosting MIL; Travel-MIL; Pickleball MIL; Facebook-famous MIL; Church-committee MIL; Real-estate MIL; Startup-advice MIL; Group-trip planner MIL; 'Let me call my friend' MIL; Country-club MIL; Spa-weekend MIL; Always-on-a-cruise MIL; Grandkids-every-weekend MIL; Charity-gala MIL; Second-home MIL; Pilates MIL

**bottom left (Chill and unimpressed) · 20 items**

Facebook MIL; 'Just dropping by' MIL; Rearranges your kitchen MIL; 'In my day' MIL; Unsolicited-advice MIL; Comments-on-the-house MIL; 'You look tired' MIL; Forwards-chain-emails MIL; 'When are the kids coming' MIL; Silent-judgment MIL; Compares-you-to-the-other-side MIL; 'I'm only asking' MIL; Leaves-a-note MIL; Rearranges-the-fridge MIL; 'We don't do it that way' MIL; Hangs-up-and-calls-back MIL; Corrects-your-cooking MIL; Brings-her-own-food MIL; 'I saw it on Facebook' MIL; Sits-in-the-car-for-20-minutes MIL

**bottom right (Chaotic and cooked) · 19 items**

Parenting opinions MIL; Moves-in-for-a-month MIL; Takes-over-Christmas MIL; Posts-the-kids-without-asking; Group-chat-admin for the whole family; 'We're hosting, I decided' MIL; Critiques-the-school MIL; Name-picked-for-baby-#2 MIL; Shows-up-unannounced-with-a-van MIL; Rewrites-your-guest-list MIL; 'I told your husband first' MIL; Vacation-with-you-every-year MIL; Fights-with-your-mom-at-dinner; Hires-a-photographer-for-Tuesday MIL; 'The kids prefer my house' MIL; Surprise-puppy-for-the-kids; Plans-a-wedding-for-a-toddler; Lives-in-your-group-chat MIL; Emergency-every-Sunday MIL

---

### Idea 5 · card 621 · how cooked is your dad

- Current chart: `/workspace/x-growth/ideas/media/maxim-5.png`. Uploaded hash: `dc7e7e7330ac8365cfa61dcf43360f0a.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 81. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your dad
- Axes (unchanged): up Dad is happy; down Dad is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and family dinners. Not parenting advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 22 items**

Thermostat dad; Grill dad; Lawn dad; Dad joke dad; Hardware store dad; Weather channel dad; History channel dad; Fishing dad; Golf dad; Crossword dad; Garage dad; Sunday-paper dad; Bird-feeder dad; Coffee-at-5am dad; Slow-cooker dad; Tool-wall dad; Puzzle dad; Dog-walk dad; Radio-in-the-shed dad; Early-to-bed dad; Map-in-the-glovebox dad; Sourdough-now dad

**top right (Chaotic but happy) · 21 items**

Marathon dad; Coach-of-three-teams dad; Boat dad; Pilot dad; Startup dad; Crossfit dad; Fantasy-football-commissioner dad; Always-hosting dad; Ski dad; Scout-leader dad; Home-gym dad; Triathlon dad; Van-life dad; Pickleball dad; New-hobby-every-month dad; Travel-soccer dad; Second-career dad; 'We're going to Japan' dad; Smoker-BBQ dad; Crypto-and-a-smile dad; Plans-every-vacation dad

**bottom left (Chill and unimpressed) · 19 items**

'I'll fix it this weekend' dad; 'Just 5 more minutes' dad; One-eyebrow dad; 'I told you so' dad; 'I'm fine' dad; Doomscrolling dad; 'In my day' dad; Silent-in-the-recliner dad; News-radio dad; Forgot-the-birthday dad; 'Ask your mother' dad; Naps-at-kickoff dad; 'The thermostat is fine' dad; Leaves-the-room-during-feelings dad; Corrects-your-story dad; Forwards-you-an-article dad; 'That's not how you park' dad; Compares-mileage dad; Early-to-bed-angry dad

**bottom right (Chaotic and cooked) · 19 items**

'Where are my keys' dad; Sleeps through the baby dad; Fixes nothing dad; 'Honey, I bought a boat' dad; Home-reno, year 6 dad; New-truck-we-can't-afford dad; Always-on-email dad; 'We're hosting' dad; Thermostat war; Founder working at 2 AM; Crypto-all-in dad; Third-dog surprise dad; 'I quit, it's a startup' dad; Group-chat-but-only-sends-articles dad; Buys-land-in-another-state dad; 17-activities-for-the-kids dad; Fights-the-HOA dad; Surprise-motorcycle dad; Lives-in-the-group-chat dad

---

### Idea 6 · card 622 · how cooked is your mom

- Current chart: `/workspace/x-growth/ideas/media/maxim-6.png`. Uploaded hash: `37e3868000ab260e0ec25fc02678d5b3.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 80. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your mom
- Axes (unchanged): up Mom is happy; down Mom is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and family dinners. Not parenting advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 22 items**

Book club mom; Garden mom; Sourdough mom; Knit mom; Church mom; Library mom; Picnic mom; Farmers-market mom; Crossword mom; Soft-life mom; Plant mom; Sunday-morning mom; Casserole mom; Handwritten-card mom; Bird-feeder mom; Pottery mom; Yoga-at-home mom; Soup-on-the-stove mom; Photo-album mom; Walks-the-dog-at-6 mom; Quiet-hobby mom; Early-coffee mom

**top right (Chaotic but happy) · 21 items**

Wine mom; Soccer mom; PTA mom; Pilates mom; Group chat mom; Travel mom; Always-hosting mom; Startup mom; Coach mom; '17 activities' mom; Content-creator mom; Real-estate mom; Pickleball mom; Van-life mom; Worldschooling mom; Mom-of-4 and a business; Festival mom; Ski mom; Pinterest mom; CEO mom; 'We're going to Italy' mom

**bottom left (Chill and unimpressed) · 19 items**

Essential oils mom; Facebook mom; 'I'm fine' mom; True-crime mom; Doomscrolling mom; 'I told you so' mom; One-eyebrow mom; 'In my day' mom; Forwards-the-article mom; Silent-judgment mom; 'You look tired' mom; Astrology mom; 'Does everything' mom; Early-to-bed mom; Leaves-a-voicemail mom; 'I'm only asking' mom; Compares-you-to-a-cousin mom; Rewatches-the-same-show mom; Minimalist mom

**bottom right (Chaotic and cooked) · 18 items**

'We're hosting' mom; Group-chat admin mom; Instagram influencer mom; HOA president mom; PTA president mom; Home-reno, year 6 mom; 'Honey, I quit. It's a startup' mom; Bought a dog without asking; Lululemon mom; Sephora mom; Always-on-stories mom; Perfectionist mom; Tradwife-influencer mom; Reality-TV mom; Third-activity-of-the-day mom; Posts-the-kids-every-hour mom; Family-newsletter mom; Emergency-every-Sunday mom

---

### Idea 7 · card 623 · how cooked is your best friend

- Current chart: `/workspace/x-growth/ideas/media/maxim-7.png`. Uploaded hash: `977f1308b7c754256472d9d76c67ca68.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your best friend
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and group chats. Not friendship advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 19 items**

Bookstore friend; Hiking friend; Home-cook friend; Board-game friend; Puzzle friend; Picnic friend; Film-photography friend; Vinyl friend; Coffee-shop friend; Letter-writer friend; Dog-park friend; Farmers-market friend; Crossword friend; Museum friend; Sourdough friend; Quiet-hobby friend; Plant friend; Library friend; Sunday-call friend

**top right (Chaotic but happy) · 19 items**

Travel friend; Festival friend; Run-club friend; Startup friend; Always-hosting friend; Group-trip planner friend; DJ friend; Ski friend; Climbing friend; Content-creator friend; Wedding-every-weekend friend; Van-life friend; New-hobby-every-month friend; Networker friend; Six-group-chats friend; Coach friend; 'We're doing a retreat' friend; Always-has-a-plan friend; Moves-cities-for-fun friend

**bottom left (Chill and unimpressed) · 20 items**

'We should hang soon' friend; Replies-in-three-weeks friend; 'My phone died' friend; One-word-texts friend; Always-busy friend; 'Let's play it by ear' friend; Leaves-on-read friend; Forgot-your-birthday friend; Only-texts-when-they-need-something; Dry-humor friend; Doomscrolling friend; 'I'm fine' friend; Cancels-the-day-of friend; 'Work is crazy' friend; Sends-a-meme-and-vanishes friend; Nostalgia-only friend; Moved-and-never-calls friend; 'I'm bad at planning' friend; Quiet-in-the-group friend; Avoidant friend

**bottom right (Chaotic and cooked) · 19 items**

Group-chat admin friend; Always-on-stories friend; Drama-forwarder friend; Plans-a-trip-then-adds-12-people; Fights-in-the-group-chat friend; 'We're basically family' after a month; Borrowed-money friend; Jealous-of-your-other-friends; Love-bombs-then-disappears; Emergency-every-Friday friend; Posts-the-dinner-before-you-sit-down; 'I quit, come with me' friend; Triple-texts-the-whole-table friend; Invites-an-ex-to-your-party; Takes-over-the-itinerary friend; Lives-in-your-notes-app friend; Starts-a-new-group-chat-about-you; Always-hosting-and-exhausted friend; 'Reply all' friend

---

### Idea 8 · card 624 · how cooked is your boss

- Current chart: `/workspace/x-growth/ideas/media/maxim-8.png`. Uploaded hash: `19e3bfa9d10e5f00cddf664ad186f86b.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your boss
- Axes (unchanged): up Team is happy; down Team is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and calendar invites. Not career advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Quiet-excellence boss; Lets-you-leave-at-5 boss; Sends-praise-in-writing boss; Calendar-is-sacred boss; No-weekend-email boss; Clear-priorities boss; Takes-the-blame boss; Books-lunch-for-the-team boss; Knows-your-kid's-name boss; Gives-credit-in-the-room boss; One-meeting-a-day boss; Trusts-you-to-ship boss; Pays-for-training boss; Early-but-calm boss; Documented-everything boss; Protects-the-team boss; No-surprise-deadlines boss; Promotes-from-inside boss; Reads-the-doc boss; Goes-home-to-their-kids boss

**top right (Chaotic but happy) · 19 items**

Startup boss; Always-on-a-plane boss; Keynote boss; Networker boss; Raises-a-round-every-year boss; Vision-deck boss; Podcast-guest boss; Hiring-spree boss; New-strategy-every-quarter boss; All-hands-every-week boss; 'We're a family' boss; AI-first boss; Moves-the-office-to-Austin boss; Always-hiring-her-friends boss; Conference-circuit boss; Personal-brand boss; 'Let's 10x this' boss; Open-office-evangelist boss; Sleeps-4-hours boss

**bottom left (Chill and unimpressed) · 20 items**

Calendar-tetris boss; 'Quick question' at 6:55 boss; Meetings-about-meetings boss; Forwards-without-context boss; 'Let's circle back' boss; Rewrites-your-doc boss; 'I'll know it when I see it' boss; Silent-in-slack boss; Only-gives-feedback-in-public boss; Moves-the-goalposts boss; 'Can you jump on a call' boss; Never-reads-the-doc boss; 'Per my last email' boss; Takes-three-days-to-reply boss; Nitpicks-the-font boss; 'That's not a priority anymore' boss; CC's-the-whole-chain boss; 'We tried that in 2019' boss; Leaves-you-on-read-in-slack boss; Status-update-culture boss

**bottom right (Chaotic and cooked) · 19 items**

Sunday-night-slack boss; 'I quit, it's a new company, come' boss; Fires-in-a-group-call boss; Pivots-during-your-vacation boss; 'We're a family' then-lays-off boss; Steals-the-credit boss; Yells-in-the-open-office boss; Changes-OKRs-on-Friday boss; Makes-you-defend-the-budget-live boss; Surprise-reorg boss; 'Work hard play hard' boss; Texts-at-1am boss; Puts-you-on-a-PIP-by-email boss; Public-callout boss; Always-on-CC boss; Buys-a-company-you-have-to-merge-with; Moves-you-to-a-new-team-overnight; Crisis-every-Monday boss; Live-rewrites-your-career boss

---

### Idea 9 · card 625 · how cooked is your coworker

- Current chart: `/workspace/x-growth/ideas/media/maxim-9.png`. Uploaded hash: `96baf42d06dc238de75f009e4629b287.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your coworker
- Axes (unchanged): up Team is happy; down Team is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and Slack threads. Not career advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Quiet-excellence coworker; Brings-donuts coworker; Documents-everything coworker; Calendar-is-sacred coworker; No-weekend-slack coworker; Covers-your-vacation coworker; Gives-credit coworker; Knows-how-the-printer-works coworker; Eats-lunch-outside coworker; Actual-mentor coworker; Reads-the-doc coworker; One-meeting-person coworker; Leaves-at-5 coworker; Makes-the-spreadsheet-nice coworker; Plant-on-the-desk coworker; Remembers-your-birthday coworker; Fixes-the-wifi coworker; Quiet-in-the-standup coworker; Sends-the-recap coworker; Brings-extra-pens coworker

**top right (Chaotic but happy) · 19 items**

Startup-in-the-building coworker; Always-on-a-call coworker; Personal-brand coworker; Networker coworker; Conference-every-month coworker; Hustle-coworker; Podcast-guest coworker; Hiring-their-friends coworker; New-tool-every-week coworker; AI-first coworker; Slides-person coworker; After-work-drinks planner coworker; Always-hosting coworker; Side-project coworker; Influencer-at-lunch coworker; Job-hopper-with-a-smile coworker; 'Let's grab coffee' coworker; Open-office-evangelist coworker; Keynote-rehearsal coworker

**bottom left (Chill and unimpressed) · 20 items**

'Quick question' coworker; Forwards-without-context coworker; Meetings-about-meetings coworker; 'Let's circle back' coworker; Rewrites-your-doc coworker; Never-reads-the-doc coworker; 'Per my last email' coworker; Takes-three-days-to-reply coworker; Nitpicks-the-font coworker; CC's-the-whole-chain coworker; Status-update-only coworker; Eats-your-lunch coworker; Hot-desks-into-your-spot coworker; 'We tried that' coworker; Silent-in-slack coworker; Only-talks-in-meetings coworker; Leaves-you-on-read coworker; Calendar-tetris coworker; 'That's not my job' coworker; Speaks-last-and-repeats-you coworker

**bottom right (Chaotic and cooked) · 19 items**

Sunday-night-slack coworker; Steals-the-credit coworker; Public-callout coworker; Gossip-forwarder coworker; Crisis-every-Monday coworker; Puts-you-on-the-spot coworker; Always-on-CC coworker; Jobs-you-in-the-all-hands coworker; 'We're a family' then-applies-elsewhere coworker; Leaks-the-roadmap coworker; Takes-your-idea-to-the-exec coworker; Drama-in-the-group-chat coworker; Live-rewrites-the-plan coworker; Books-a-meeting-over-your-focus-time; Reply-all-warrior coworker; Screenshots-your-slack coworker; Pushes-the-deadline-to-Friday-5pm; Surprise-reorg-cheerleader coworker; Makes-you-defend-it-live coworker

---

### Idea 10 · card 626 · how cooked is your roommate

- Current chart: `/workspace/x-growth/ideas/media/maxim-10.png`. Uploaded hash: `2863ad07d4a63e899984681ad3e77363.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your roommate
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and shared fridges. Not housing advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Quiet-dishes roommate; Pays-on-time roommate; Buys-the-good-soap roommate; Labels-nothing-because-they-share roommate; Plants-in-the-window roommate; Cooks-and-leaves-you-a-plate roommate; Calendar-on-the-fridge roommate; Takes-the-trash-without-asking roommate; Quiet-hobbies roommate; Library-voice roommate; Board-game roommate; Sourdough roommate; Cat-care roommate; Fixes-the-wifi roommate; Sunday-cleanup roommate; Farmers-market roommate; Knows-the-mailman roommate; Extra-toilet-paper roommate; Leaves-a-note-not-a-paragraph roommate; Early-but-quiet roommate

**top right (Chaotic but happy) · 19 items**

Always-hosting roommate; Party-every-Friday roommate; DJ roommate; Startup roommate; Travel roommate; Always-has-people-over roommate; Content-creator roommate; Gym-at-6am roommate; New-hobby-every-month roommate; Van-life-planning roommate; Six-group-chats roommate; Networker roommate; After-party roommate; 'We're doing a house dinner' roommate; Plant-wall roommate; Film-the-apartment roommate; Air-bnb's-their-room roommate; Always-on-a-trip roommate; Host-of-the-group-chat roommate

**bottom left (Chill and unimpressed) · 20 items**

Dishes-in-the-sink roommate; 'I'll do it later' roommate; Leaves-hair-in-the-drain roommate; Quiet-but-never-cleans roommate; Eats-your-yogurt roommate; 'I thought it was communal' roommate; Never-buys-toilet-paper roommate; Takes-3-days-to-pay-venmo roommate; Passive-aggressive-notes roommate; Thermostat-wars roommate; 'I'm fine' roommate; Avoids-the-house-meeting roommate; Laundry-in-the-machine-overnight roommate; Forgot-it's-their-week roommate; Doomscrolling-on-the-couch roommate; Leaves-lights-on roommate; Never-takes-the-trash roommate; One-word-replies-in-the-house-chat roommate; Borrowed-your-jacket roommate; 'We should talk about chores' then-doesn't

**bottom right (Chaotic and cooked) · 19 items**

Surprise-party-on-a-Tuesday roommate; Moves-a-partner-in-without-asking; Third-dog surprise roommate; Always-on-stories, of your kitchen; Fights-in-the-hallway roommate; Host-a-shoot-in-the-living-room roommate; Steals-the-deposit-energy roommate; Unannounced-guests-for-a-week; Changes-the-wifi-password roommate; Throws-out-your-food roommate; 'We're hosting, I decided' roommate; Band-practice-at-home roommate; Fire-alarm-from-a-vape roommate; Lives-in-the-group-chat roommate; Crisis-every-Sunday roommate; Air-mattress-in-the-hallway roommate; Starts-a-business-in-the-kitchen; Overnight-guest-who-never-leaves; Breaks-the-lease-clause roommate

---

### Idea 11 · card 627 · how cooked is your neighbor

- Current chart: `/workspace/x-growth/ideas/media/maxim-11.png`. Uploaded hash: `3839531a6935dc3e2ce8a50459b42b29.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your neighbor
- Axes (unchanged): up Street is happy; down Street is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and doorbell cameras. Not real estate advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Waves-from-the-driveway neighbor; Brings-cookies neighbor; Takes-in-your-packages neighbor; Waters-the-plants neighbor; Quiet-lawn neighbor; Knows-your-dog's-name neighbor; Shovels-your-sidewalk neighbor; Library-voice neighbor; Garden-tips neighbor; Lends-the-ladder neighbor; Watch-the-house neighbor; Bird-feeder neighbor; Sourdough-swap neighbor; Early-but-quiet neighbor; Fixes-the-fence-together neighbor; Holiday-card neighbor; Kids-play-nicely neighbor; Shares-the-tools neighbor; Sits-on-the-porch neighbor; No-drama neighbor

**top right (Chaotic but happy) · 19 items**

Always-hosting neighbor; Block-party neighbor; Home-gym-garage neighbor; New-deck-every-year neighbor; HOA-volunteer neighbor; Kids-and-a-trampoline neighbor; Boat-in-the-driveway neighbor; Holiday-lights-in-October neighbor; Content-creator neighbor; Always-renovating neighbor; Pickup-truck-collection neighbor; Community-group-chat admin neighbor; 'We're doing a potluck' neighbor; Pickleball-in-the-street neighbor; Surprise-puppy neighbor; Van-life-next-door neighbor; Startup-in-the-garage neighbor; Fire-pit-every-weekend neighbor; Three-sports-in-the-yard neighbor

**bottom left (Chill and unimpressed) · 20 items**

Passive-aggressive-notes neighbor; 'You parked on the line' neighbor; Leaf-blower-at-7am neighbor; Looks-through-the-curtains neighbor; Complains-to-the-HOA neighbor; Never-waves-back neighbor; Trash-cans-left-out neighbor; Dog-barks-all-day neighbor; 'In this neighborhood we...' neighbor; Forwards-the-Nextdoor-post neighbor; Silent-judgment neighbor; Measures-the-fence neighbor; Security-cameras-on-your-driveway neighbor; 'I'm only asking' neighbor; Takes-your-parking-spot neighbor; Leaves-a-note-on-the-windshield neighbor; Compares-lawn-height neighbor; Reports-the-wrong-house neighbor; One-eyebrow neighbor; 'We don't do it that way' neighbor

**bottom right (Chaotic and cooked) · 19 items**

HOA president neighbor; 'We're hosting, the whole block' neighbor; Fireworks-on-a-Tuesday neighbor; Surprise-construction-at-6am neighbor; Party-until-2am neighbor; Drones-over-your-yard neighbor; Fights-in-the-driveway neighbor; Third-dog-and-a-goat neighbor; Live-band-in-the-backyard neighbor; Posts-you-in-the-group-chat neighbor; Lawsuit-energy neighbor; Unpermitted-second-story neighbor; Parking-war neighbor; Kids-on-your-roof neighbor; Crisis-every-weekend neighbor; Floodlight-into-your-bedroom neighbor; Stores-a-boat-on-the-lawn neighbor; Runs-a-business-out-of-the-garage neighbor; Moves-in-12-relatives neighbor

---

### Idea 12 · card 628 · how cooked is your group chat

- Current chart: `/workspace/x-growth/ideas/media/maxim-12.png`. Uploaded hash: `55906d8b8cf789c41851cb03759b39fe.png`.
- Current point count: 21 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your group chat
- Axes (unchanged): up Group is happy; down Group is unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and unread badges. Not friendship advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 19 items**

Quiet-planning chat; Dinner-photos-only chat; Book-club chat; Hike-planning chat; Baby-sit-swap chat; Recipe-swap chat; 'Running 10 minutes late' chat; Calendar-and-nothing-else chat; Memes-once-a-day chat; Supportive-one-liners chat; Pays-you-back-fast chat; Shared-notes chat; Puzzle-results chat; Dog-photos chat; Local-tips chat; No-politics chat; Sunday-check-in chat; Splits-the-bill-cleanly chat; Leaves-the-thread-clean chat

**top right (Chaotic but happy) · 19 items**

Always-on chat; Trip-planner chat; 60-unread chat; Voice-notes-at-midnight chat; Wedding-committee chat; Fantasy-league chat; New-member-every-week chat; Meme-war chat; Reacts-to-everything chat; Polls-for-everything chat; 'We're hosting' chat; Inside-jokes-at-full-speed chat; Live-commentary chat; Birthday-thread-that-never-ends chat; Six-chats-deep chat; Weekend-planner chat; Always-adding-cousins chat; Startup-idea chat; 'Reply with a photo' chat

**bottom left (Chill and unimpressed) · 20 items**

Dead-chat; 'We should hang soon' chat; 3-unread-for-3-weeks chat; Only-alive-when-someone-needs-money chat; Left-on-read chat; Someone-muted-you-and-you-know chat; 'I'll check with everyone' then-silence chat; Forgot-your-birthday chat; Only-the-admin-talks chat; Politics-creep chat; 'This could have been a poll' chat; One-person-monologue chat; Corrects-your-grammar chat; Forwards-chain-messages chat; Silent-after-a-fight chat; You-were-added-and-never-spoke chat; 'Let's make a new chat' every-month chat; Spoilers chat; Wrong-chat-energy chat; Leaving-and-coming-back chat

**bottom right (Chaotic and cooked) · 19 items**

Group-chat admin from hell; Drama-forwarder chat; Screenshots-leave-the-chat; Fights-after-midnight chat; Adds-your-ex chat; Crisis-every-Friday chat; Reply-all-but-it's-a-chat; Someone-is-always-mad chat; Plotting-a-trip-you-weren't-invited-to chat; Leaks-to-another-chat chat; Public-callout chat; 'We're a family' then-someone-gets-kicked chat; Unsolicited-advice pile-on chat; 3am-voice-note-war chat; The-chat-that-ended-the-friendship; Wedding-stress-spillover chat; Someone-posted-the-wrong-photo chat; Thread-of-70-unread-and-rising chat; 'Don't tell them I said this' chat

---

### Idea 13 · card 629 · how cooked is your wedding

- Current chart: `/workspace/x-growth/ideas/media/maxim-13.png`. Uploaded hash: `319314b1bfdc01753c5689a7c18f0e8b.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your wedding
- Axes (unchanged): up Guests are happy; down Guests are unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and RSVP cards. Not wedding advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Courthouse wedding; Backyard wedding; Picnic wedding; Family-dinner wedding; Weekday-morning wedding; Just-parents wedding; Library wedding; Garden wedding; City-hall-and-lunch wedding; Hike wedding; Bookstore wedding; Home-cooked wedding; Handwritten-vows wedding; No-party-just-us wedding; Small-restaurant wedding; Morning-only wedding; Potluck wedding; Living-room wedding; Friends-as-witnesses wedding; No-dress-code wedding

**top right (Chaotic but happy) · 19 items**

Destination wedding; Villa-in-Italy wedding; 200-person wedding; Weekend-long wedding; Always-a-photographer wedding; Content-creator wedding; Fireworks wedding; Second-celebration-at-home wedding; Live-band wedding; Sparklers-and-a-drone wedding; Welcome-party-plus-brunch wedding; Custom-everything wedding; Seating-chart-as-a-book wedding; Flash-mob wedding; Weekend-in-three-venues wedding; Designer-dress wedding; Fireworks-and-a-boat wedding; After-party-after-the-after-party wedding; Family-from-four-countries wedding

**bottom left (Chill and unimpressed) · 19 items**

'We're eloping' then-a-list-of-80 wedding; Family-politics wedding; Seating-chart-wars wedding; 'Just a small thing' that needs a spreadsheet wedding; Plus-ones-debate wedding; Dietary-restrictions-as-a-novel wedding; 'Do we have to invite them' wedding; Silent-judgment-from-the-aisle wedding; In-laws-rewriting-the-vows wedding; Forgot-the-license wedding; Weather-backup-is-a-tent-full-of-aunts wedding; Registry-fights wedding; Kids-running-the-aisle wedding; 'I told you so' from a parent wedding; One-family-didn't-come wedding; Late-officiant wedding; Mic-doesn't-work wedding; Aunt-gives-a-speech wedding; Cake-is-late wedding

**bottom right (Chaotic and cooked) · 20 items**

'We're hosting, I decided' wedding; Live-streamed-to-2,000 wedding; Surprise-performers wedding; Ex-is-in-the-wedding-party wedding; Speech-that-goes-too-far wedding; Fight-on-the-dance-floor wedding; Uninvited-plus-ones wedding; Drunk-toast wedding; Vendor-no-show wedding; Fire-alarm wedding; In-laws-take-over-the-playlist wedding; Content-day-that-outruns-the-marriage wedding; Bridezilla-energy wedding; Groom-on-a-call-during-cocktail-hour wedding; Seating-chart-rewritten-at-the-door wedding; Someone-posts-the-fight wedding; Rain-and-no-plan wedding; Budget-explodes-in-week-two wedding; Guest-gives-a-presentation wedding; The-wedding-that-becomes-a-group-chat-forever wedding

---

### Idea 14 · card 630 · how cooked is your kid's birthday party

- Current chart: `/workspace/x-growth/ideas/media/maxim-14.png`. Uploaded hash: `c69c80d22f409a3440b4624c69279ccd.png`.
- Current point count: 21 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 79. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your kid
- Axes (unchanged): up Kids are happy; down Kids are unimpressed; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and sugar. Not parenting advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Park birthday; Picnic birthday; Home-cake birthday; Library-storytime birthday; One-friend-and-a-board-game birthday; Backyard-sprinkler birthday; Bakery-cupcakes birthday; Zoo-morning birthday; Movie-at-home birthday; Bike-ride birthday; Grandparents-only birthday; Potluck birthday; Handmade-piñata birthday; Pajama-party birthday; Museum-morning birthday; Playground-and-done birthday; No-gifts-just-books birthday; Soup-and-a-candle birthday; Quiet-afternoon birthday; Walk-to-the-ice-cream-shop birthday

**top right (Chaotic but happy) · 19 items**

Theme-park birthday; Bouncy-castle birthday; Magician-plus-a-pony birthday; Sleepover-for-16 birthday; Content-creator birthday; Two-parties-one-weekend birthday; Character-in-a-costume birthday; Escape-room birthday; Laser-tag-plus-a-chef birthday; Hotel-pool birthday; Always-a-photographer birthday; Custom-merch birthday; Fireworks birthday; Whole-class-invited birthday; Weekend-away birthday; Live-band-for-8-year-olds birthday; Drone-video birthday; After-party-at-the-house birthday; 17-activities birthday

**bottom left (Chill and unimpressed) · 20 items**

'Just a few kids' that becomes 30 birthday; Allergy-list-as-a-novel birthday; Someone's-parent-stays-and-critiques birthday; Gift-table-politics birthday; Kid-cries-at-the-cake birthday; Theme-nobody-likes birthday; Rain-and-no-plan birthday; Forgotten-goody-bags birthday; One-kid-left-out birthday; Schedule-slip birthday; 'I told you the park was enough' birthday; Sugar-crash-at-hour-two birthday; Parents-on-their-phones birthday; Fight-over-the-piñata birthday; Someone-eats-the-cake-early birthday; Lost-kid-for-four-minutes birthday; Pinata-breaks-too-early birthday; That-one-parent-who-stays-too-long birthday; Kids-in-the-house-with-shoes-on birthday; You-clean-until-midnight birthday

**bottom right (Chaotic and cooked) · 20 items**

'We're hosting, I decided' birthday; Live-streamed-party birthday; Surprise-animal birthday; Inflatable-that-hits-the-power-line birthday; Two-themes-at-once birthday; Vendor-no-show birthday; Food-poisoning-rumor birthday; Parent-fight-in-the-driveway birthday; Uninvited-siblings-times-twelve birthday; Content-day-that-outruns-the-kid birthday; Budget-explodes birthday; The-party-that-ends-a-friendship birthday; HOA-gets-called birthday; Fire-alarm birthday; Somebody-posts-the-crying birthday; Overnight-that-never-ends birthday; Clown-who-won't-leave birthday; 17-treat-bags-and-a-meltdown birthday; You-booked-two-venues-by-mistake birthday; Group-chat-explodes-before-the-cake birthday

---

### Idea 15 · card 631 · how cooked is your life around 30 according to grok, women edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-15.png`. Uploaded hash: `9bdf35f400d7dccdf091cd4e1d85d367.png`.
- Current point count: 27 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 76. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 30 according to grok, women edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Book-club at 30; Plant-apartment; Sourdough phase; Soft-life era; Farmers-market Saturdays; Yoga-at-home; One-bedroom-and-a-cat; Library card still active; Home-cooked Sundays; Crossword-and-tea; Pottery class; Hiker group of 4; Film camera; Thrifted wardrobe; Early bedtime on purpose; Letter writing; Garden balcony; Quiet relationship; Dog park circuit; Sunday reset

**top right (Wrecked but fun) · 18 items**

Pilates membership; Startup job; Travel every quarter; Always-hosting dinners; Content-creator side; Pinterest wedding board; Run club; Group trip planner; Law-firm hours; Med-residency; New-hobby-every-month; Van-life fantasy becoming a plan; Ski weekends; Always on a plane; Networker; Six group chats; City hop; 'We're doing a retreat'

**bottom left (Fit but dull) · 20 items**

'I'm fine' at 30; Doomscrolling the ex; Astrology era; 'We should hang soon'; Situationship on year two; Career plateau; 'I'll start the savings later'; Forgot their own birthday energy; Avoidant dating; True-crime at 1am; One-word texts; 'Work is crazy' as a personality; Comparing Instagram to real life; 'I told you so' from a parent; Still in the group chat they muted; Rewatches the same show; 'I'm not ready'; Rental they outgrew; Student loans leftover; Sunday scaries

**bottom right (Falling apart and cooked) · 18 items**

'We're hosting, I decided'; Instagram influencer era; 'Honey, I quit. It's a startup'; 17 activities on the calendar; Wedding-every-weekend burnout; House-reno they can't afford; Bought a dog without asking; Always-on-stories; Perfectionist spiral; Sephora haul as a hobby; Crisis every Sunday; Lives in the group chat; Public callout in the friends chat; Love-bombs then disappears; Home-reno, year 2; Third-job energy; The year everything happens at once; Family-newsletter they regret starting

---

### Idea 16 · card 632 · how cooked is your life around 25, men edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-16.png`. Uploaded hash: `880a6dd4981e95d32dc92654656da703.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 25, men edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Home-cook era; Board-game nights; Bookstore Saturdays; Hiker group; Vinyl collection; Film camera; One-bedroom-and-a-plant; Crossword-and-coffee; Pickup basketball, calm; Library card; Sunday reset; Dog-park circuit; Thrifted jackets; Early bedtime on purpose; Letter to a friend; Quiet relationship; Garage project; Sourdough attempt; Farmers market; Coffee-shop laptop, actually working

**top right (Wrecked but fun) · 19 items**

Gym bro peak; Startup job; Finance first job; Run club; Travel every quarter; Always-hosting; DJ weekends; Fantasy league commissioner; Networker; Six group chats; Content-creator side; Van-life plan; Ski weekends; New-hobby-every-month; Motorcycle; Always on a plane; Founder in the group; 'We're doing a retreat'; City hop

**bottom left (Fit but dull) · 20 items**

Situationship; 'I need space'; One-word texts; 'My phone died'; Gaming until 3am; 'I'm not ready'; Doomscrolling; Career confusion; Student loans; 'Work is crazy'; Forgot the date; Avoidant; Leaves on read; 'Let's play it by ear'; Still at home some months; Comparing to friends' jobs; Rewatches the same show; 'I'll start investing later'; Sunday scaries; Dry humor only

**bottom right (Falling apart and cooked) · 19 items**

Crypto all-in; 'I quit, it's a startup'; Bought a thing they can't afford; Always-on-stories; Group-chat admin from hell; Love-bombs then disappears; Crisis every Sunday; Public callout; Borrowed money; New truck energy; Lives in the group chat; Third-job grind; Day-trader era; Fights in the Uber; Double life; The year everything happens at once; Moves cities twice; 'We're basically married' after 3 weeks; Party-every-Friday burnout

---

### Idea 17 · card 633 · how cooked is your life around 35 according to grok, men edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-17.png`. Uploaded hash: `2389df1a946ba80c72b4e9a54ed3ba13.png`.
- Current point count: 26 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 35 according to grok, men edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Grill dad era; Lawn and a quiet Saturday; Board-game nights; Home-cook Sundays; Hardware-store trips; Early coffee; Dog walk circuit; Bookstore; Crossword; Sourdough now; Garage project; Fishing weekend; One reliable friend group; Sunday paper; Bird feeder; Map in the glovebox; Kids' bedtime, on time; Slow cooker; Radio in the shed; Letter on a birthday

**top right (Wrecked but fun) · 19 items**

Marathon training; Coach of two teams; Startup or second act; Always-hosting; Fantasy league commissioner; Travel with kids; Home gym; Ski weekends; Boat talk becoming a boat; Networker; New-hobby-every-month; Van-life still on the list; Pickleball; Content-creator dad; Always on a plane for work; 'We're doing a retreat'; City hop for a job; Plans every vacation; Triathlon

**bottom left (Fit but dull) · 19 items**

'I'll fix it this weekend'; 'Just 5 more minutes'; One-eyebrow; 'I told you so'; Doomscrolling after kids sleep; 'Ask their mother'; Career plateau; 'The thermostat is fine'; Forgot an anniversary; Silent in the den; Student loans leftover; Comparing to friends' houses; Sunday scaries; 'I'm fine'; Leaves the room during feelings; Forwards an article; Naps at kickoff; 'Work is crazy' as a personality; Avoidant at home

**bottom right (Falling apart and cooked) · 19 items**

Crypto all-in; 'Honey, I quit. It's a startup'; Bought a boat without asking; Home-reno, year 6; New truck they can't afford; Always-on-slack; 'We're hosting'; Thermostat war; Founder working at 2 AM; 17 activities for the kids; Third-dog surprise; Crisis every Sunday; Lives in the work chat; Public callout at work; The year everything happens at once; Moves cities for a job and regrets it; Fights the HOA; Surprise motorcycle; Family-newsletter they regret

---

### Idea 18 · card 634 · how cooked is your life after 50 according to grok, men edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-18.png`. Uploaded hash: `6de4fe92b525e93f5317a5d20f4c17de.png`.
- Current point count: 25 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life after 50 according to grok, men edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Grill and a quiet yard; Fishing at dawn; Hardware-store mornings; Crossword and coffee; Grandkids on Sundays; Garden tomatoes; Bird feeder; Early bedtime; Radio in the shed; Sunday paper still exists; Tool wall; Slow cooker; Dog walk; Letter writing; One reliable friend; Church or a long walk; Puzzle table; Map in the glovebox; Sourdough now; History documentaries, on purpose

**top right (Wrecked but fun) · 19 items**

Second career; Always-hosting; Travel every quarter; Boat they finally bought; Golf three times a week; Coach or mentor; Pickleball league; Ski still; Van-life retirement plan; Networker still; New-hobby-every-month; Second home; 'We're doing a reunion'; Grandkids every weekend; Content-creator granddad; Always on a plane; Charity board; Country club; Plans every family trip

**bottom left (Fit but dull) · 19 items**

'In my day'; 'I'll fix it this weekend'; One-eyebrow; 'I told you so'; Doomscrolling the news; Forwards an article; 'The thermostat is fine'; Silent in the recliner; 'Ask your mother'; Naps at kickoff; Compares mileage; Leaves the room during feelings; 'You look tired' to adult kids; Forgot a birthday; News radio all day; 'That's not how you park'; Corrects the story; Avoidant at holidays; 'I'm fine'

**bottom right (Falling apart and cooked) · 19 items**

Takes over Christmas; Bought a boat and invited himself; Home-reno, year 9; 'We're hosting, I decided'; Moves in for a month; Crisis every Sunday; Lives in the family chat; Public callout at dinner; Fights about the will; Surprise motorcycle; New truck energy; 'I quit, it's a startup' at 52; The holiday that ends a relationship; Plans everyone's career at dinner; Shows up unannounced; Lawsuit energy; Third dog surprise; Family-newsletter they regret; Always-on-email in retirement

---

### Idea 19 · card 635 · how cooked is your life after 50, women edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-19.png`. Uploaded hash: `fbc9eb2acd0a6b800f5dce7d6f8fd72f.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life after 50, women edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Book club; Garden; Knit and a quiet house; Sourdough; Library mornings; Handwritten cards; Crossword; Bird watching; Early coffee; Photo albums; Church or a long walk; Soup on the stove; Grandkids on Sundays; Walks the dog at 6; Pottery; Soft-life era, earned; Sunday reset; Letter writing; Plant room; Picnic with one friend

**top right (Wrecked but fun) · 19 items**

Travel every quarter; Always-hosting; Pilates; Group trip planner; Second career; Content-creator grandma; Pickleball; 'We're going to Italy'; Spa weekends; Charity gala; New-hobby-every-month; Second home; Grandkids every weekend; Networker still; Always on a plane; Family newsletter, well done; Church committee; Real-estate license; 'We're doing a reunion'

**bottom left (Fit but dull) · 20 items**

Facebook era; 'In my day'; Forwards chain emails; 'You look thin'; 'I'm only asking'; Silent judgment; 'When are you giving me more grandkids'; Comments on the house; 'We don't do it that way'; Corrects the cooking; Hangs up and calls back; 'I saw it on Facebook'; 'You look tired'; Doomscrolling; One-eyebrow; 'I told you so'; Brings her own food; 'Just dropping by' energy; Compares cousins; 'I'm fine'

**bottom right (Falling apart and cooked) · 19 items**

Takes over Christmas; 'We're hosting, I decided'; Moves in for a month; Posts the kids without asking; Group-chat admin for the whole family; Rewrites the guest list; Shows up unannounced with a van; Fights with the other grandma; 'The kids prefer my house'; Crisis every Sunday; Lives in the family chat; Public callout; Vacation with you every year, required; Emergency every holiday; The holiday that ends a relationship; Guilt trip as a love language; Plans a wedding for a toddler; Name picked for a baby not announced; Family-newsletter they regret

---

### Idea 20 · card 636 · how cooked is your life around 20, women edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-20.png`. Uploaded hash: `595598a2c030f3a8982d809e7844e4ee.png`.
- Current point count: 23 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 76. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 20, women edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Library card; Bookstore job or hours; Plant in a dorm window; Journal; Film camera; Thrifted wardrobe; Home-cooked care package; Crossword with a roommate; Hiker group; Letter writing; Sunday reset; Quiet relationship; Farmers market when they can; Yoga video; One reliable friend; Picnic; Sourdough attempt; Museum free day; Early bedtime when possible; Coffee-shop homework, actually working

**top right (Wrecked but fun) · 17 items**

Study abroad; Internship sprint; Travel with friends; Always-hosting in a tiny apartment; Run club; Content-creator start; Festival summers; Sorority or society calendar; Six group chats; New-hobby-every-month; Always on a train; City hop; Internship in another city; 'We're doing a retreat'; Pilates with the group; Startup internship; Pinterest life board

**bottom left (Fit but dull) · 20 items**

Situationship; 'I need space' from a 21-year-old; One-word texts; 'My phone died'; Doomscrolling; 'I'm not ready'; Leaves on read; 'Let's play it by ear'; Comparing Instagram; Sunday scaries; Avoidant dating; Rewatches the same show; 'Work is crazy' about a class; Forgot their own paper; Still figuring rent; Student loan dread; 'We should hang soon'; Astrology era; 'I'm fine'; Homesick and hiding it

**bottom right (Falling apart and cooked) · 19 items**

Always-on-stories; Love-bombs then disappears; Crisis every Sunday; Lives in the group chat; Public callout; Party-every-Friday burnout; Borrowed money; The year everything happens at once; Moves rooms twice; 'We're basically engaged' after 3 weeks; Group-chat admin from hell; Drama forwarder; Fights in the Uber; Double life between friend groups; Triple texts then silent; Jealous of a roommate; The friendship that ends in a chat; 17 activities and a midterm; Posts the fight

---

### Idea 21 · card 637 · how cooked is your life after 40 according to grok, dad edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-21.png`. Uploaded hash: `451bf05baf5d078d3640d16961159fdb.png`.
- Current point count: 23 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life after 40 according to grok, dad edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Grill dad; Lawn Saturday; Home-cook Sundays; Hardware-store trips; Early coffee before the kids; Dog walk; Board games; Bookstore with a kid; Crossword; Sourdough now; Garage project; Fishing; One reliable friend; Sunday reset; Bird feeder; Kids' bedtime, on time; Slow cooker; Radio in the shed; Letter on a birthday; Quiet after 8

**top right (Wrecked but fun) · 19 items**

Coach of two teams; Marathon or the threat of one; Always-hosting; Startup or second act; Travel with kids; Home gym; Ski weekends; Fantasy league commissioner; Networker; New-hobby-every-month; Pickleball; Content-creator dad; Always on a plane for work; 'We're doing a retreat'; Plans every vacation; Boat talk; Triathlon; '17 activities' but he likes it; Scout leader

**bottom left (Fit but dull) · 19 items**

'I'll fix it this weekend'; 'Just 5 more minutes'; One-eyebrow; 'I told you so'; Doomscrolling after bedtime; 'Ask their mother'; 'The thermostat is fine'; Forgot an anniversary; Silent in the den; Sunday scaries; 'I'm fine'; Leaves the room during feelings; Forwards an article; Naps at kickoff; 'Work is crazy' as a personality; Avoidant at home; Comparing to other dads' houses; Career plateau; Student loans leftover

**bottom right (Falling apart and cooked) · 19 items**

'Honey, I quit. It's a startup'; Bought a boat without asking; Home-reno, year 6; New truck they can't afford; Always-on-slack; 'We're hosting'; Thermostat war; Founder working at 2 AM; 17 activities, and he's tired; Third-dog surprise; Crisis every Sunday; Lives in the work chat; Public callout at work; Fights the HOA; Surprise motorcycle; The year everything happens at once; Moves cities for a job; Family-newsletter they regret; Crypto all-in, again

---

### Idea 22 · card 638 · how cooked is your life around 30, mom edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-22.png`. Uploaded hash: `ae5094847ef5a7e95eb4d467eda50ae4.png`.
- Current point count: 23 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 74. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 30, mom edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Book club if the nap happens; Plant apartment or a first house; Sourdough with a toddler nearby; Soft-life attempt; Farmers market; Yoga-at-home; Library storytime; Home-cooked Sundays; Crossword after bedtime; Picnic; Film camera of the kid; Garden balcony; Quiet relationship with a partner who shows up; Dog park circuit; Sunday reset; Letter to a friend; One reliable friend; Early coffee, actually hot; Walk at 6 before anyone wakes; Soup on the stove

**top right (Wrecked but fun) · 17 items**

Pilates when there's a sitter; Startup job plus a baby; Travel with a stroller; Always-hosting; Content-creator mom; Run club, stroller wing; Group trip planner; '17 activities'; Pinterest birthday; New-hobby-every-month; Van-life fantasy; Ski with a kid; Always on a plane to see grandparents; Networker; Six group chats, two are moms; 'We're doing a retreat'; City hop for a job

**bottom left (Fit but dull) · 20 items**

'I'm fine'; Doomscrolling at 2am; Astrology era, again; 'We should hang soon'; Career pause confusion; 'I'll start the savings later'; Avoidant with friends; True-crime at 1am; One-word texts after a long day; 'Work is crazy' plus a baby; Comparing Instagram moms; 'I told you so' from a parent; Still in a muted chat; Rewatches the same show; Rental they outgrew; Sunday scaries; 'You look tired' from everyone; Student loans leftover; Forgot their own birthday; Silent judgment at playgroup

**bottom right (Falling apart and cooked) · 17 items**

'We're hosting, I decided'; Instagram influencer mom; 'Honey, I quit. It's a startup'; 17 activities and a meltdown; House-reno they can't afford; Bought a dog without asking; Always-on-stories of the kid; Perfectionist spiral; Sephora as a nap; Crisis every Sunday; Lives in the mom group chat; Public callout in the friends chat; Home-reno, year 2; The year everything happens at once; Family-newsletter they regret; Third activity of the day; Posts the kids every hour

---

### Idea 23 · card 639 · where smart people move in Europe

- Current chart: `/workspace/x-growth/ideas/media/maxim-23.png`. Uploaded hash: `c9c9d2706f5c634af141dcaf3dc3a47d.png`.
- Current point count: 32 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Europe
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Porto; Barcelona; Valencia; Prague; Malta; Cyprus; Canary Islands; Monaco (tax); Remote worker in Madeira; Málaga; Alicante; Palma; Split; Dubrovnik; Thessaloniki; Braga; Coimbra; Tbilisi

**top right (Smart and booming) · 18 items**

Lisbon; Madrid; Amsterdam; Munich; Zurich; Vienna; Copenhagen; Tallinn; Dublin; Rotterdam; Utrecht; Basel; Lausanne; Luxembourg City; Stockholm archipelago towns; Aarhus; Bergen; Edinburgh

**bottom left (Dumb and emptying) · 18 items**

Warsaw; Budapest; Rome; Athens; Brussels; Naples; Bucharest; Belgrade; Skopje; Sarajevo; Palermo; Bari; Thessaloniki outskirts; Sofia sprawl; Krakow old rental stock; Lodz; Katowice; Timisoara

**bottom right (Smart but leaving) · 18 items**

Berlin; Hamburg; Geneva; Stockholm; Oslo; Helsinki; Milan; Paris; London; Frankfurt; Cologne; Stuttgart; Düsseldorf; The Hague; Antwerp; Lyon; Gothenburg; Malmö

---

### Idea 24 · card 640 · where smart people move in Canada

- Current chart: `/workspace/x-growth/ideas/media/maxim-24.png`. Uploaded hash: `a11fbeb6bcbb875db6d1c1e9c9e79406.png`.
- Current point count: 21 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Canada
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Halifax; Moncton; St. John's; Quebec City; Saskatoon; Regina; Winnipeg; Hamilton; Kelowna; Sherbrooke; Charlottetown; Saint John; Kingston; Barrie; Guelph; London, Ontario; Fredericton; Nanaimo

**top right (Smart and booming) · 17 items**

Vancouver; Victoria; Calgary; Ottawa; Waterloo; North Vancouver; Oakville; Burlington; Canmore; Banff; Montreal plateau; Saanich; Markham; Richmond; Burnaby; Whitehorse (remote); Yellowknife (short stint)

**bottom left (Dumb and emptying) · 18 items**

Toronto to Calgary pipeline; Back to the US; Windsor; Niagara Falls town; Sudbury; Thunder Bay; Cape Breton outflow; Fort McMurray bust years; Leave for a US visa; Small-town Prairie outflow; Northern Ontario outflow; Windsor to Detroit; Prince George; Medicine Hat; Lethbridge; Sault Ste. Marie; Corner Brook; Moose Jaw

**bottom right (Smart but leaving) · 18 items**

Toronto (leaving for cheaper); Vancouver (leaving for price); Montreal (leaving for work); Ottawa (leaving for industry); Edmonton; Victoria price-out; Waterloo to the US; Calgary to the US; Whistler seasonal leave; Banff seasonal leave; Brain drain to the US; Tech layoff to Austin; Back to Europe; Hamilton after the Toronto attempt; Halifax after the Toronto attempt; Mississauga price-out; Burnaby price-out; North York to the suburbs then out

---

### Idea 25 · card 641 · where smart people move in Germany

- Current chart: `/workspace/x-growth/ideas/media/maxim-25.png`. Uploaded hash: `b62eea9026773fe2de92673cf31bfbe8.png`.
- Current point count: 23 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Germany
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Leipzig; Dresden; Potsdam; Rostock; Kiel; Erfurt; Magdeburg; Chemnitz; Halle; Lübeck; Jena; Weimar; Bamberg; Passau; Stralsund; Schwerin; Regensburg; Göttingen

**top right (Smart and booming) · 18 items**

Munich; Stuttgart; Heidelberg; Freiburg; Münster; Karlsruhe; Bonn; Aachen; Tübingen; Darmstadt; Mainz; Wiesbaden; Ulm; Ingolstadt; Wolfsburg; Erlangen; Konstanz; Reutlingen

**bottom left (Dumb and emptying) · 18 items**

Village with fiber internet; Berlin to Leipzig pipeline; Gelsenkirchen; Duisburg; Bremerhaven; Hoyerswerda; Zwickau; Plauen; Gera; Hagen; Salzgitter; Cottbus outflow; Magdeburg outflow; Wilhelmshaven; Wuppertal outskirts; Remscheid; Bitterfeld; Cottbus

**bottom right (Smart but leaving) · 18 items**

Berlin; Hamburg; Frankfurt; Cologne; Düsseldorf; Nuremberg; Hanover; Bremen; Dortmund; Essen; Mannheim; Augsburg; Braunschweig; Kassel; Saarbrücken; Bielefeld; Ludwigshafen; Bochum

---

### Idea 26 · card 642 · where smart people retire in Europe

- Current chart: `/workspace/x-growth/ideas/media/maxim-26.png`. Uploaded hash: `626cc4c53853c288b858ebbcd3e9ad8a.png`.
- Current point count: 23 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people retire in Europe
- Axes (unchanged): up Living the dream; down Cooked; left Affordable; right Expensive.
- Corner labels (unchanged): Cheap paradise, Expensive but dreamy, Cheap but rough, Expensive and cooked.
- Footer (unchanged): Based on vibes and cost of living. Not retirement advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Cheap paradise) · 18 items**

Algarve; Costa del Sol; Canary Islands; Bulgarian coast; Montenegro; Croatian coast; Sicily; Puglia; Crete; Cyprus (some towns); Valencia coast; Almería; Murcia; Alentejo; Peloponnese; Corfu; Sardinia east; Living with your kids

**top right (Expensive but dreamy) · 18 items**

Lisbon; Valencia; Malta; Cyprus; Tuscany; Lake Como; Provence; Irish countryside; Swiss Alps; Austrian lakes; Madeira; French Riviera; Dordogne; Bordeaux countryside; Cotswolds; Lake Garda; Algarve west (calmer); Bavarian lakes

**bottom left (Cheap but rough) · 18 items**

Nursing home; Bulgarian coast resorts off-season; Costa del Sol high-rises; All-inclusive forever; A cruise ship berth in Europe; Benidorm; Magaluf after 65; Black Sea high-rise; A village with no doctor; An island with a once-a-week ferry; The cheap apartment with no heat; A walk-up with no elevator, after 75; A place you picked only for tax; A resort town in January; A border town with no friends; The house the kids never visit; A flat in a city you don't speak; The 'deal' with hidden fees

**bottom right (Expensive and cooked) · 18 items**

Paris (too much city); London (too much city); Zurich (too much cost); Geneva; Oslo; Stockholm; Amsterdam; Munich; Copenhagen; Dublin; Milan; Frankfurt; Hamburg; Vienna (if the stairs win); Barcelona (if the rent wins); Rome (if the stairs win); Leaving the Alps for hospitals; Leaving the island for the mainland

---

### Idea 27 · card 643 · where smart people retire abroad

- Current chart: `/workspace/x-growth/ideas/media/maxim-27.png`. Uploaded hash: `e8531721ffd603acd82e77de0335584a.png`.
- Current point count: 23 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people retire abroad
- Axes (unchanged): up Living the dream; down Cooked; left Affordable; right Expensive.
- Corner labels (unchanged): Cheap paradise, Expensive but dreamy, Cheap but rough, Expensive and cooked.
- Footer (unchanged): Based on vibes and cost of living. Not retirement advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Cheap paradise) · 18 items**

Mérida; Da Nang; Dominican Republic; Belize; Philippines (some towns); Ecuador (coast); Goa; Siem Reap; Cebu; Hoi An; Georgian coast; Albania coast; Colombia small cities; Mexico beach towns off the main strip; Van life; Cruise ship forever; A border town; A tax haven you don't like

**top right (Expensive but dreamy) · 18 items**

Portugal; Spain; San Miguel de Allende; Costa Rica; Panama; Chiang Mai; Penang; Bali (the quiet side); Uruguay; Medellín; Greece; Italy; Malta; Cyprus; Japan countryside; New Zealand (if you can); Canada west coast (if you can); Australia coast (if you can)

**bottom left (Cheap but rough) · 18 items**

Florida only because it's easy; A resort you never leave; A compound with no local friends; A cheap country you won't learn the language in; A place picked only for the visa; A beach town in hurricane season, every year; An 'expat bubble' you outgrow; A medical-tourism town with no other plan; A mountain town with no hospital; A city that got expensive after you arrived; The house the kids never visit; A cruise you can't get off; The 'deal' with hidden fees; A walk-up after 75; A village with a once-a-week market; The apartment over a nightclub; A country you can't get meds in; A second passport plan that stalls

**bottom right (Expensive and cooked) · 18 items**

NYC (leaving); London (leaving); Zurich (leaving); Singapore (cost); Hong Kong (cost); Sydney (cost); Vancouver (cost); LA (leaving); Dubai (if the visa ends); Shanghai (leaving); Seoul (leaving); Tokyo (if the stairs win); Paris (leaving); San Francisco (leaving); Boston (leaving); Chicago (leaving); Leaving Bali when it got loud; Leaving Mexico City for care

---

### Idea 28 · card 644 · where smart people raise their kids in Europe

- Current chart: `/workspace/x-growth/ideas/media/maxim-28.png`. Uploaded hash: `d08570bf2545af3ec86ba49c44e605d8.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people raise their kids in Europe
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Ghent; Coimbra; Tartu; Bergen; Porto; Valencia; Lisbon; Barcelona; Ljubljana; Tallinn; Edinburgh; Prague; Krakow; Vilnius; Riga; Brno; Aarhus; Graz

**top right (Smart and booming) · 18 items**

Copenhagen; Amsterdam; Utrecht; Zurich; Munich; Hamburg; Vienna; Oslo; Helsinki; Stockholm; Luxembourg; Basel; Lausanne; Cambridge; Leiden; Delft; Freiburg; Salzburg

**bottom left (Dumb and emptying) · 17 items**

Countryside with grandparents; A village with one school; A city you picked only for rent; A place with no playgrounds; A walk-up with a stroller and no elevator; An island with a once-a-week ferry; A resort town in winter; A neighborhood with no other kids; A short-term rental life; A border town with two languages and no plan; A city you don't speak, with a toddler; The cheap apartment under a flight path; A posting you didn't choose; A school that closes in your year; A commute that eats the evenings; Split-city parenting; The house far from any cousins

**bottom right (Smart but leaving) · 18 items**

London; Paris; Berlin; Milan; Rome; Brussels; Athens; Madrid (some leaving); Barcelona price-out; Dublin price-out; Amsterdam price-out; Oslo (cost); Geneva; Frankfurt; Cologne; Lyon; Manchester; Birmingham

---

### Idea 29 · card 645 · where smart people raise their kids in the world

- Current chart: `/workspace/x-growth/ideas/media/maxim-29.png`. Uploaded hash: `e49fbf3f7ff03144287353f5c6a32c24.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 70. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people raise their kids in the world
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Lisbon; Mexico City; Bali (the quiet side); Worldschooling on the road; Porto; Valencia; Medellín; Buenos Aires; Cape Town; Kuala Lumpur; Taipei; Prague; Chiang Mai (with a plan); Montevideo; Austin (if you can); Boulder; Wellington; Edinburgh

**top right (Smart and booming) · 17 items**

Copenhagen; Tokyo; Singapore; Zurich; Toronto; Melbourne; Auckland; Vancouver; Amsterdam; Seoul; Helsinki; Oslo; Munich; Stockholm; Sydney (if you can); Boston; Utrecht

**bottom left (Dumb and emptying) · 17 items**

A resort town in the off season; A compound with no local friends; A city you don't speak, with a toddler; A short-term rental life; A visa run every 90 days; A school that changes every year; A place picked only for weather; A neighborhood with no other kids; A walk-up with a stroller and no elevator; Split-continent parenting; The cheap apartment under a flight path; A posting you didn't choose; A commute that eats the evenings; The house far from any cousins; A border town with no plan; A 'digital nomad' city with a 4-year-old; The third country in two years

**bottom right (Smart but leaving) · 18 items**

NYC; LA; London; Hong Kong; Dubai; Paris; Berlin; San Francisco; Singapore cost-out; Vancouver price-out; Sydney price-out; Seoul (some leaving); Tokyo (if the hours win); Shanghai; DC; Chicago; Seattle price-out; Philadelphia

---

### Idea 30 · card 646 · where smart people date women in Europe

- Current chart: `/workspace/x-growth/ideas/media/maxim-30.png`. Uploaded hash: `31284f0a17cd1c98aec507c63ac3d465.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 70. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people date women in Europe
- Axes (unchanged): up Great dating pool; down Dead dating pool; left Easy; right Brutal.
- Corner labels (unchanged): Easy and fun, Brutal but worth it, Easy but empty, Brutal and cooked.
- Footer (unchanged): Based on vibes, dating apps and one guy.
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Easy and fun) · 17 items**

Lisbon; Porto; Valencia; Barcelona; Prague; Budapest; Belgrade; Bucharest; Athens; Split; Krakow; Warsaw (some); Sofia; Tallinn nightlife; Riga; Vilnius; Tallinn

**top right (Brutal but worth it) · 17 items**

Paris; Milan; Madrid; Amsterdam; Stockholm; Copenhagen; Vienna; Zurich; Munich; London; Dublin; Rome; Hamburg; Oslo; Helsinki; Lyon; Berlin

**bottom left (Easy but empty) · 18 items**

Small town back home; A city you don't speak; A resort town in January; A club-only plan; A city you visit twice a year; An app-only city you never leave the app in; A tourist strip; A place you picked only for a stereotype; A weekend with no plan and no language; A border town; A campus town in August; A city after everyone your age left; A group trip that is not a date; A wedding as a dating strategy; A language exchange that never leaves the bar; A city you can't afford a second date in; A situationship airport; The ex's city

**bottom right (Brutal and cooked) · 18 items**

London (exhausted); Paris (exhausted); Berlin (exhausted); Amsterdam (exhausted); Stockholm (tired of the apps); Oslo (cost); Zurich (cost); Dublin (cost); Munich (closed circles); Milan (closed circles); Rome (chaos); Barcelona price-out; Copenhagen (tired of the apps); Hamburg (tired of the apps); Leaving the city for a town; Leaving the apps for a friend-of-a-friend, and it works, or it doesn't; The city you outgrew; The scene that moved

---

### Idea 31 · card 647 · where smart people date men in the US

- Current chart: `/workspace/x-growth/ideas/media/maxim-31.png`. Uploaded hash: `5291232900087d4161bf5853a826f44b.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people date men in the US
- Axes (unchanged): up Great dating pool; down Dead dating pool; left Easy; right Brutal.
- Corner labels (unchanged): Easy and fun, Brutal but worth it, Easy but empty, Brutal and cooked.
- Footer (unchanged): Based on vibes, dating apps and one group chat. Not dating advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Easy and fun) · 18 items**

Nashville; Austin (still); Denver; Raleigh; Charlotte; Phoenix; Salt Lake City; Dallas; Houston; Atlanta; Tampa; Minneapolis; Kansas City; Columbus; Pittsburgh; Madison; Boise; Richmond

**top right (Brutal but worth it) · 18 items**

NYC; San Francisco; Boston; Seattle; LA; Chicago; DC; Boulder; Silicon Valley (founders); Brooklyn; Cambridge, Massachusetts; Santa Monica; Oakland; Berkeley; Jersey City; Arlington; Evanston; Pasadena

**bottom left (Easy but empty) · 18 items**

Small-town Midwest; A campus town in August; A resort town in January; An app-only city you never leave the app in; A place you picked only for a stereotype; A weekend with no plan; A group trip that is not a date; A wedding as a dating strategy; A city after everyone your age left; A military town you don't have a plan for; A city you visit twice a year; A situationship airport; The ex's city; A suburb with no third places; A pickup-only plan; A city you can't afford a second date in; A conference as a dating strategy; A 'I'll be in town' text

**bottom right (Brutal and cooked) · 18 items**

NYC (exhausted); SF (exhausted); LA (exhausted); DC (exhausted); Boston (closed circles); Seattle (tired of the apps); Austin price-out; Denver price-out; Miami (exhausted); Leaving the city for a town; The scene that moved; The city you outgrew; Silicon Valley after the layoff; Brooklyn price-out; Chicago winters plus the apps; Leaving the apps for a friend-of-a-friend; A city you moved to for someone who left; The group house that became the whole plan

---

### Idea 32 · card 648 · where smart people move in the UK

- Current chart: `/workspace/x-growth/ideas/media/maxim-32.png`. Uploaded hash: `e5774c878618cd45c1d969fcbce86c9c.png`.
- Current point count: 21 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 70. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in the UK
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Manchester; Leeds; Liverpool; Newcastle; Sheffield; Nottingham; Cardiff; Belfast; Norwich; York; Glasgow (some); Leicester; Coventry; Hull; Stoke; Middlesbrough; Swansea; Plymouth

**top right (Smart and booming) · 17 items**

London (if you can); Cambridge; Oxford; Bristol; Edinburgh; Bath; Brighton; Reading; Guildford; St Albans; Winchester; Harrogate; Canterbury; Durham; Exeter; Warwick; Cheltenham

**bottom left (Dumb and emptying) · 17 items**

London to Manchester pipeline; Cornwall in winter with no plan; A high street with empty shops; A coastal town after the season; A village with one bus; A post-industrial town with no train; A new-build estate with no shops; A place picked only for a cheap ticket; A city you don't have friends in, still; A commute that eats the evenings; Split between two cities; The house far from any cousins; A flat over a pub you can't sleep in; A short-term let life; A visa that is about to end; A university town in August; Back to your parents' house

**bottom right (Smart but leaving) · 18 items**

London (leaving for cheaper); Oxford price-out; Cambridge price-out; Bristol price-out; Edinburgh price-out; Brighton price-out; Bath price-out; Manchester after the bump; Glasgow (some leaving); Birmingham (some leaving); Leeds after the bump; Leaving for Europe; Leaving for Australia; Leaving for Canada; Leaving for the US; Cornwall seasonal leave; The city you outgrew; A job that moved to Dublin

---

### Idea 33 · card 649 · where smart people move in Australia

- Current chart: `/workspace/x-growth/ideas/media/maxim-33.png`. Uploaded hash: `a3f97076a6d245740395783c7afee684.png`.
- Current point count: 17 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 69. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Australia
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Gold Coast; Sunshine Coast; Newcastle; Geelong; Townsville; Cairns; Hobart (some arriving); Darwin; Wollongong; Ballarat; Bendigo; Toowoomba; Launceston; Coffs Harbour; Mackay; Rockhampton; Bunbury; Albury

**top right (Smart and booming) · 16 items**

Sydney (if you can); Melbourne (if you can); Brisbane; Perth (some); Adelaide (some); Canberra; Hobart; Byron Bay (if you can); Fremantle; Noosa; Mornington Peninsula; Surry Hills; Fitzroy; Paddington, Sydney; St Kilda; Manly

**bottom left (Dumb and emptying) · 17 items**

Sydney to Brisbane pipeline; Bali (technically not Australia); A mining town after the boom; A coastal town after the season; A university town in January; A place picked only for a working holiday; A short-term let life; A visa that is about to end; Back to your parents' house; A commute that eats the evenings; The house far from any cousins; A flat you can't afford after the rate rise; Darwin if the posting ends; A regional town with one flight a day; The backpacker trail you outgrew; A farm stay that became the plan; A city you don't have friends in, still

**bottom right (Smart but leaving) · 18 items**

Sydney (leaving for cheaper); Melbourne (leaving for cheaper); Byron Bay price-out; Perth (some leaving); Canberra (if the job ends); Brisbane after the bump; Gold Coast after the bump; Leaving for Europe; Leaving for the US; Leaving for NZ; Leaving for Asia; The city you outgrew; Bondi price-out; Melbourne winters plus rent; A job that moved to Singapore; Adelaide after the job leaves; Hobart price-out; A visa that sends you home

---

### Idea 34 · card 650 · where smart people spend christmas

- Current chart: `/workspace/x-growth/ideas/media/maxim-34.png`. Uploaded hash: `b3dabf8d09cd17cd9526a37f10666250.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people spend christmas
- Axes (unchanged): up Everyone; down Everyone regrets it; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but popular, Smart and popular, Dumb and regretted, Smart but lonely.
- Footer (unchanged): Based on vibes and family group chats. Not travel advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but popular) · 18 items**

Grandma's house; Staying home; Cabin with no wifi; Both families in one day; Hotel buffet; The same living room as last year; A small dinner, one table; A church service and a walk; A potluck; A drive to a nearby town; Leftovers for three days; A movie and a puzzle; The house you grew up in; A quiet rental near family; A day with no photos; One present each; The cousins' basement; Breakfast for dinner

**top right (Smart and popular) · 18 items**

Lapland; Vienna markets; Ski trip in the Alps; NYC; Tokyo; Iceland; Australian beach; Dubai (some); Paris; London; Prague markets; Copenhagen; Quebec City; Banff; Kyoto; Swiss Alps; A chalet you actually booked early; A city market plus a good hotel

**bottom left (Dumb and regretted) · 18 items**

Las Vegas; Theme park in a crush; The trip you booked late; A house with no plan and too many people; A flight that lands at midnight with kids; A split-holiday, two cities, one day; A group chat that becomes the itinerary; A dinner with a seating-chart fight; A gift exchange that becomes a fight; A hotel that was not as described; A cruise you can't get off; Both families in one room; A 'surprise' that nobody wanted; A destination with no winter clothes; A cabin with no heat plan; A house with no exit plan; The year nobody cooks; The year everybody cooks and fights

**bottom right (Smart but lonely) · 18 items**

Canary Islands (if it's only about leaving); Thailand (if it's only about leaving); Bali (if it's only about leaving); Mexico (if the group is too big); Caribbean cruise (if it's only the buffet); The trip that becomes content; The trip that becomes a fight; The family trip with no days off; The 'workation' Christmas; The year you travel and miss everyone; The year you stay and resent it; An airport Christmas; A connection that misses; A booking that explodes the budget; A rental with 16 people and one bathroom; A ski trip with no snow plan; A market trip with no hotel plan; The itinerary that never sleeps

---

### Idea 35 · card 651 · where smart people put their money in 2027

- Current chart: `/workspace/x-growth/ideas/media/maxim-35.png`. Uploaded hash: `12300834bca3b392436b13059f4d53a7.png`.
- Current point count: 24 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people put their money in 2027
- Axes (unchanged): up Makes you rich; down Slowly ruins you; left Safer; right Riskier.
- Corner labels (unchanged): Safe and rich, Risky but rich, Safe and cooked, Risky and cooked.
- Footer (unchanged): Based on vibes and group chat tips. Not financial advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Safe and rich) · 18 items**

High-yield savings; T-bills; Bonds; Savings account; Dividend stocks; Target-date fund; I-bonds or local equivalent; Cash buffer; CD ladder; Money market; Paying off the mortgage extra; Kids' college fund (plain); Emergency fund first; Inflation-linked bonds; Short-term treasuries; A boring pension contribution; Local currency savings; A credit-union account

**top right (Risky but rich) · 18 items**

Index funds; Own business; Their own skills; Rental property; Farmland; Angel checks (small, real); Gold (some); Bitcoin (a slice); AI stocks (a slice); World ETF; Own-company stock, on purpose; A second skill that bills; A trade business; A simple brokerage account they actually use; A house they can rent a room of; A small fund of funds; A boring equity portfolio; A cash-flowing shop or practice

**bottom left (Safe and cooked) · 18 items**

Lottery tickets; Surveys-as-a-plan; A friend's restaurant, as their whole plan; Timeshare; Trading cards as a plan; Sports betting as a plan; A 'tip' from a group chat; A course about making money, as the plan; A copy-trade app; A leverage loop they don't understand; A 'guaranteed' yield; A private deal with no documents; A coin they can't name in a week; A watch they call an investment and wear once; A bottle they can't store; Cash under the mattress only; A spreadsheet with no account; A plan that starts next year, every year

**bottom right (Risky and cooked) · 18 items**

Memecoins; NFTs; Day trading as a job; 0DTE options; A single stock as the whole plan; A house they can't afford, as an 'investment'; Angel checks they can't afford to lose; A fund they can't redeem; A token unlock they didn't read; A forex bot; A 'DAO' they can't explain; A leveraged real-estate deal; A timeshare-plus-crypto package; A car they call an asset; A boat they call an asset; A friend's round they over-allocated to; A tax plan that is only a rumor; A 2027 thesis with no exit

---

### Idea 36 · card 652 · where smart people put their money in Europe

- Current chart: `/workspace/x-growth/ideas/media/maxim-36.png`. Uploaded hash: `47ab56ce6109041ac64bdf452ac72c6a.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people put their money in Europe
- Axes (unchanged): up Makes you rich; down Slowly ruins you; left Safer; right Riskier.
- Corner labels (unchanged): Safe and rich, Risky but rich, Safe and cooked, Risky and cooked.
- Footer (unchanged): Based on vibes and group chat tips. Not financial advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Safe and rich) · 18 items**

Instant access savings; Government bonds; Danish mortgage bonds (some); Pension fund, default; Savings account at 0.5%; Cash under the mattress (still); A local bank account they understand; A credit union or mutual bank; A simple euro money-market fund; Paying the mortgage extra; A term deposit; Inflation-linked bonds where they exist; A workplace pension they actually check; A boring life-insurance wrapper they understand; A cash buffer in euros; A second euro account in another country, for safety; T-bills via a broker; A conservative allocation they can sleep on

**top right (Risky but rich) · 18 items**

World ETF; Own business; Apartment in a city they understand (Lisbon, or not); Swiss bank account (if they have a reason); Gold bars (a slice); Dutch housing (if they can); Company shares, on purpose; A simple brokerage they actually use; A trade business; A cash-flowing shop or practice; A second skill that bills; A small angel check they can lose; Farmland or a forest share where that's real; A pension they top up on purpose; A world equity fund, monthly; A rental they can actually manage; A business in Berlin or Lisbon they run, not just toast; A boring equity portfolio

**bottom left (Safe and cooked) · 18 items**

Car leasing as an 'investment'; Art they can't store; A wine cellar as a plan; Watches as a plan; A vacation home they never rent and rarely visit; A 'tip' from a group chat; A course about making money, as the plan; A copy-trade app; A 'guaranteed' yield; A private deal with no documents; Cash only, in one country, under one mattress; A timeshare; A coin they can't name in a week; A spreadsheet with no account; A plan that starts next year, every year; A tax trick they heard on a podcast; A friend's restaurant, as their whole plan; A fund they don't read the KIID of

**bottom right (Risky and cooked) · 18 items**

Crypto as the whole plan; A single stock as the whole plan; A house they can't afford, as an 'investment'; A leveraged flat in a hot city; A startup in Berlin they over-allocated to; A fund they can't redeem; A token unlock they didn't read; A forex bot; A vacation home with a bad HOA and worse yields; A 'golden visa' property they never needed; A boat they call an asset; A tax plan that is only a rumor; A 2027 thesis with no exit; Options as a hobby and a hole; A private credit deal they can't underwrite; A currency bet as the whole plan; A country bet as the whole plan; A 'family office' with one person and a Telegram chat

---

### Idea 37 · card 653 · where smart people earn their first $100k (according to grok)

- Current chart: `/workspace/x-growth/ideas/media/maxim-37.png`. Uploaded hash: `db1edbafe9152e7ca3724cc16b4a511e.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people earn their first $100k (according to grok)
- Axes (unchanged): up Fast to $100k; down Takes forever; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but fast, Smart and fast, Dumb and slow, Smart but slow.
- Footer (unchanged): Based on vibes and success stories. Not career advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but fast) · 18 items**

Nursing; Skilled trades; Sales job; Overtime; Freelance dev (steady); A job with a raise they asked for; A public-sector path that actually pays; Teaching plus a second skill; A union job they kept; A trade apprenticeship they finished; A boring B2B job; A healthcare shift job; A government contractor job; A support job that became a career; A shop they stayed at long enough; A commission job they were good at; A remote job in a high-pay market; A second language that billed

**top right (Smart and fast) · 17 items**

SaaS; AI startup (if it is real); Agency; Big Tech engineer; Consulting; App Store app (if it ships and stays); YouTube (if it compounds); Newsletter (if it compounds); Own business; A studio or practice; A productized service; A trade business with staff; Real estate agent (in a real market); A small SaaS they shipped; A marketplace shop that compounds; A book or course after a real audience; A partnership they didn't rush

**bottom left (Dumb and slow) · 18 items**

Lottery; Online course about making money, as the plan; Surveys; Dropshipping as a week-one plan; A coin they can't name in a week; A 'tip' from a group chat; A copy-trade app; A friend's restaurant, as their whole plan; A leverage loop they don't understand; A 'guaranteed' yield; A plan that starts next year, every year; A spreadsheet with no product; A podcast about getting rich, as the work; A thread that never becomes a product; A 'personal brand' with no offer; A waitlist with no product; A pitch deck with no customers; A guru's template, unchanged

**bottom right (Smart but slow) · 18 items**

Day trading; Memecoins; Influencer as the only plan; Poker as the only plan; Food truck with no unit math; A single client they can't lose; A single platform they can't lose; Options as a job; A startup they can't explain; A fundraise with no product; A dropshipping store with paid ads as the whole P&L; A course before the skill; A coin, then another coin; A 'DAO' paycheck; A stream that never monetizes and becomes the job anyway; A visa bet as the whole plan; A move to a 'rich city' with no skill change; A 100k story they posted before the 100k

---

### Idea 38 · card 654 · where smart people earn their first $1M in Europe (according to grok)

- Current chart: `/workspace/x-growth/ideas/media/maxim-38.png`. Uploaded hash: `611a7b943272beca90f1e3802aed7b20.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people earn their first $1M in Europe (according to grok)
- Axes (unchanged): up Fast to $1M; down Takes forever; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but fast, Smart and fast, Dumb and slow, Smart but slow.
- Footer (unchanged): Based on vibes and success stories. Not career advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but fast) · 18 items**

Skilled trades business; Medicine (long path); Law partner (long path); Family business they actually run; A shop or practice they kept; A union-to-business path; A public-sector specialty that bills privately later; A boring B2B firm; A regional company they stayed at; A franchise they underwrote; A farm or food business that compounds; A property they paid down, then another, slowly; A second language plus a trade; A healthcare clinic; A small factory or workshop; A logistics firm; A school or training business that is real; A professional firm they didn't rush

**top right (Smart and fast) · 17 items**

Startup exit; SaaS; Investment banking in London; Consulting; Big Tech in Zurich or Dublin or London; Hedge fund; Agency that compounds; A product company they shipped; A studio or practice with leverage; Real estate, done as a business; A fund they actually worked at; A company share they earned, then held; A small fund or rolling fund they can defend; A marketplace that compounds; A European AI company that is real; A climate or industry firm with contracts; A second act that used the first career

**bottom left (Dumb and slow) · 18 items**

Lottery; Online course about making money, as the plan; Inheritance as the only plan (and it may not come); A 'tip' from a group chat; A copy-trade app; A friend's hotel in Portugal, as their whole plan; A coin they can't name in a week; A plan that starts next year, every year; A golden-visa story with no business; A spreadsheet with no company; A podcast about exits, as the work; A guru's template, unchanged; A pitch deck with no customers; A personal brand with no offer; A visa bet as the whole plan; A move to Lisbon with no skill change; A waitlist with no product; A 'family office' in a Telegram chat

**bottom right (Smart but slow) · 18 items**

Day trading; Crypto as the whole plan; Football career as the only plan (for almost everyone); A single stock as the whole plan; A leveraged flat in a hot city as the 1M plan; A fundraise with no product; Options as a job; A token unlock they didn't read; A hotel they can't operate; A restaurant they can't operate; A 'DAO' paycheck; A course before the skill; A 1M story they posted before the 1M; A tax plan that is only a rumor; A country bet as the whole plan; A currency bet as the whole plan; A yacht they call a business; A 2027 thesis with no exit

---

### Idea 39 · card 655 · where smart people spend their first $1M

- Current chart: `/workspace/x-growth/ideas/media/maxim-39.png`. Uploaded hash: `d35f66d705a141216cdd5e50881f9813.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people spend their first $1M
- Axes (unchanged): up Makes you richer; down Slowly ruins you; left Boring; right Flashy.
- Corner labels (unchanged): Boring and rich, Flashy but rich, Boring and cooked, Flashy and cooked.
- Footer (unchanged): Based on vibes and lottery winner stories. Not financial advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Boring and rich) · 18 items**

Paying off the mortgage; Index funds, first; Kids' college fund; Emergency fund, finally fat; A boring brokerage account; Parents' house help, quietly; A reliable car, not a show car; A small family trip that is actually rest; Dental and health they postponed; A will and a lawyer; A cash buffer; A modest home repair they've needed for years; A year of runway for a real business; A modest donation they can stand behind; Paying off student loans, if they remain; A simple watch they will wear; A better mattress and a door that closes; A trip to see people, not a place

**top right (Flashy but rich) · 17 items**

Own business; Angel investing (a slice they can lose); Rental property; Early retirement runway; Second home they will use; A skill they pay to get, expensive and real; A company they start; A fund they understand; Charity they stay in, not a gala; A studio or workshop; A small farm or a plot they will use; A boat they will actually take out, maybe; Travel that is long, not loud; A partner's business they underwrite carefully; A first employee in their own firm; A tool or machine that changes the work; A year off that has a date and a plan

**bottom left (Boring and cooked) · 18 items**

Lending to friends as a habit; A timeshare; A course about spending money; A 'family office' logo; A party that becomes a story and a hole; A car they can't insure calmly; A closet they don't wear; A membership they don't use; A renovation with no budget; A wedding that becomes a content day; A gift that becomes a fight; A loan to a cousin with no note; A club they joined to be seen; A bottle they can't store; A 'surprise' everyone has to photograph; A trip with 16 people and no plan; A house for the photos; A plan that starts with a logo

**bottom right (Flashy and cooked) · 18 items**

Sports car as the whole story; Crypto, again, with the 1M; A boat they can't dock or maintain; Luxury wedding as the whole story; A startup round they can't lose and then lose; A watch collection they don't wear; Gold they hide and never reprice; A restaurant they can't operate; A second home they never visit; A car plus a boat plus a club, in month one; A tax plan that is only a rumor; A 'family office' with one person and a Telegram chat; A 1M story posted as a thread, first; A house in a city they don't like, for the post; A school they picked for the logo only; A donation they didn't mean, for the room; A leverage loop on the 1M; A year that spends like five

---

### Idea 40 · card 656 · how smart people earn their first $1000 online (according to grok)

- Current chart: `/workspace/x-growth/ideas/media/maxim-40.png`. Uploaded hash: `6cd51ea266dc4981a5c17e7898eaac53.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 68. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how smart people earn their first $1000 online (according to grok)
- Axes (unchanged): up Fast to $1000; down Takes forever; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but fast, Smart and fast, Dumb and slow, Smart but slow.
- Footer (unchanged): Based on vibes and side hustle stories. Not financial advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but fast) · 15 items**

Selling old stuff; Tutoring; Freelance writing (a real client); Web design for local shops; Virtual assistant, one good client; A simple repair or install booked online; A language lesson; A used-gear shop on a real marketplace; A neighborhood skill (photos, music, repairs) booked in DMs; A boring spreadsheet job for one company; A transcription or research task they finish; A weekend market stall that also takes orders online; A garden or bake sale that compounds; A local service with a simple site; A newsletter swap that turns into a paid task

**top right (Smart and fast) · 17 items**

Small app; Fiverr gigs that repeat; Etsy shop that repeats; UGC videos for real brands; Newsletter, first paid; YouTube shorts that compound into a real thing; Affiliate links for a thing they actually use; A tiny SaaS or template; A shopify store for a real product they make; A paid community they can stand behind; A design or code template; A workshop that sells out once, then again; A licensing deal for a thing they made; A game or tool on a store; A photography edit pack; A niche site with ads, earned slowly; A retainer, even a small one

**bottom left (Dumb and slow) · 18 items**

Surveys as the whole plan; A course about making $1000, as the work; A guru's template, unchanged; A waitlist with no product; A 'personal brand' with no offer; A thread that never becomes a product; A podcast about hustle, as the work; A plan that starts next year, every year; A coin they can't name in a week; A copy-trade app; A 'guaranteed' yield; A spreadsheet with no product; A dropshipping store they never fulfill; A giveaway as a business; A fake testimonial as a launch; A stolen template, posted as theirs; A 'DAO' paycheck that never comes; A bot that gets the account banned

**bottom right (Smart but slow) · 18 items**

Memecoins as the $1000 plan; Day trading as the $1000 plan; Matched betting as the whole personality; Dropshipping with paid ads as the whole P&L; Reselling sneakers as a 3am job and a hole; A stream that never monetizes and becomes the job anyway; A single platform they can't lose, then lose; A coin, then another coin; A 'signal' group they paid to join; A replica shop; A review they didn't write, for a commission; A stolen audience; A launch that is only a countdown; A $1000 story they posted at $80; A paid shoutout spiral; A leverage loop; An account they bought; A 2027 thesis with no product

---

### Idea 79 · card 695 · how cooked is your sister

- Current chart: `/workspace/x-growth/ideas/media/maxim-79.png`. Uploaded hash: `9d7321d9d7a512a96b4a7a811debd7b4.png`.
- Current point count: 19 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your sister
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and family dinners. Not family advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Book-club sister; Plant sister; Home-cook sister; Library sister; Quiet-hobby sister; Sourdough sister; Letter-writer sister; Dog-mom sister; Farmers-market sister; Crossword sister; Sunday-call sister; Handmade-gift sister; Yoga sister; Picnic sister; Film-camera sister; Garden sister; Knitting sister; Museum sister; Soft-life sister; Early-coffee sister

**top right (Chaotic but happy) · 19 items**

Travel sister; Startup sister; Always-hosting sister; Content-creator sister; Run-club sister; Wedding-every-weekend sister; Pilates sister; Group-chat admin sister; Lawyer sister; Med-school sister; Always-on-a-plane sister; New-hobby-every-month sister; Van-life sister; Ski sister; Pinterest sister; 'We're doing a retreat' sister; Networker sister; Mom-of-3-and-a-business sister; Festival sister

**bottom left (Chill and unimpressed) · 19 items**

'I'm fine' sister; One-eyebrow sister; 'I told you so' sister; Doomscrolling sister; True-crime sister; Astrology sister; 'Does everything' sister; Forgot-your-birthday sister; Replies-in-three-weeks sister; Compares-you-to-a-cousin sister; Silent-judgment sister; 'You look tired' sister; Leaves-you-on-read sister; 'I'm only asking' sister; Rewatches-the-same-show sister; Avoidant sister; Forwards-the-family-article sister; 'In my day' at 28 sister; Dry-humor sister

**bottom right (Chaotic and cooked) · 19 items**

Group-chat admin from hell sister; Drama-forwarder sister; Always-on-stories sister; 'We're hosting, I decided' sister; Love-bombs-then-disappears sister; Crisis-every-Sunday sister; Posts-the-family-fight sister; Takes-over-the-holidays sister; Borrowed-money sister; Jealous-of-your-partner sister; Invites-herself-on-your-trip sister; 'Reply all' to the family sister; Public-callout sister; Third-dog surprise sister; 'I quit, come with me' sister; Plans-your-life-in-a-thread sister; Shows-up-unannounced sister; The-sister-who-ends-Thanksgiving sister; Lives-in-the-family-chat sister

---

### Idea 80 · card 696 · how cooked is your brother

- Current chart: `/workspace/x-growth/ideas/media/maxim-80.png`. Uploaded hash: `00dd622ff567e83e7ef5fb0382b0d996.png`.
- Current point count: 18 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your brother
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and family dinners. Not family advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Grill brother; Board-game brother; Fishing brother; Hardware-store brother; Quiet-hobby brother; Home-cook brother; Dog-walk brother; Puzzle brother; Bookstore brother; Sunday-call brother; Lawn brother; Coffee-at-6 brother; Garage brother; Sourdough-now brother; Hiker brother; Film-photography brother; Early-to-bed brother; Tool-wall brother; Radio-in-the-car brother; Letter-on-your-birthday brother

**top right (Chaotic but happy) · 19 items**

Gym brother; Startup brother; Fantasy-football-commissioner brother; Travel brother; Always-hosting brother; Coach brother; Crossfit brother; Boat brother; Ski brother; Content-creator brother; Networker brother; New-hobby-every-month brother; Van-life brother; Run-club brother; DJ brother; 'We're doing a trip' brother; Finance brother; Marathon brother; Always-on-a-plane brother

**bottom left (Chill and unimpressed) · 20 items**

'I'll fix it this weekend' brother; 'Just 5 more minutes' brother; One-eyebrow brother; 'I told you so' brother; Doomscrolling brother; Replies-in-three-weeks brother; Forgot-your-birthday brother; 'Ask mom' brother; Silent-in-the-group brother; 'I'm fine' brother; Leaves-you-on-read brother; 'Work is crazy' brother; Dry-humor brother; Avoidant brother; Only-texts-when-he-needs-a-ride brother; Nostalgia-only brother; Corrects-your-story brother; Forwards-you-an-article brother; Gaming-until-3am brother; 'That's not how you do it' brother

**bottom right (Chaotic and cooked) · 19 items**

Crypto-all-in brother; 'Honey, I quit, it's a startup' but he tells you first; Bought a boat without asking; Group-chat admin brother; Drama-adjacent brother; Always-on-stories brother; New-truck-we-can't-afford brother; Crisis-every-Sunday brother; Borrowed-money brother; Third-dog surprise brother; Shows-up-unannounced brother; Fights-at-Thanksgiving brother; 'We're hosting, I decided' brother; Public-callout brother; Lives-in-the-family-chat brother; Surprise-motorcycle brother; Moves-in-for-a-month brother; Takes-over-the-group-trip brother; The-brother-who-ends-the-holiday brother

---

### Idea 81 · card 697 · how cooked is your father-in-law

- Current chart: `/workspace/x-growth/ideas/media/maxim-81.png`. Uploaded hash: `48b2cc96bad2bd516bdb9bb6276bb306.png`.
- Current point count: 17 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 76. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your father-in-law
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and holiday dinners. Not family advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Grill FIL; Hardware-store FIL; Fishing FIL; Golf FIL; Quiet-hobby FIL; Crossword FIL; History-channel FIL; Lawn FIL; Coffee-at-5am FIL; Toolbox FIL; Sunday-paper FIL; Bird-feeder FIL; Sourdough-now FIL; Dog-walk FIL; Map-in-the-glovebox FIL; Early-to-bed FIL; Radio-in-the-shed FIL; Lends-the-ladder FIL; Pays-for-dinner FIL; Handwritten-card FIL

**top right (Chaotic but happy) · 19 items**

Boat FIL; Always-hosting FIL; Travel FIL; Second-home FIL; Coach FIL; Country-club FIL; Startup-advice FIL; Networker FIL; Ski FIL; Cruise-every-month FIL; Pickleball FIL; 'We're going to Italy' FIL; Real-estate FIL; Always-on-a-plane FIL; Fantasy-league FIL; New-hobby-every-month FIL; 'Let me call my friend' FIL; Grandkids-every-weekend FIL; Charity-gala FIL

**bottom left (Chill and unimpressed) · 19 items**

'In my day' FIL; 'I'll fix it this weekend' FIL; One-eyebrow FIL; 'I told you so' FIL; Thermostat police FIL; 'Ask your mother' FIL; Silent-in-the-recliner FIL; Forwards-you-an-article FIL; 'That's not how you park' FIL; Compares-mileage FIL; News-radio FIL; Corrects-your-story FIL; 'You look tired' FIL; Leaves-the-room-during-feelings FIL; 'I'm only asking' FIL; Compares-you-to-his-son FIL; 'The thermostat is fine' FIL; Naps-at-kickoff FIL; Forgot-the-birthday FIL

**bottom right (Chaotic and cooked) · 18 items**

Parenting opinions FIL; Takes-over-Christmas FIL; Bought a boat and invited himself; Home-reno advice for a house he doesn't own; 'We're hosting, I decided' FIL; Surprise-visit-with-a-van FIL; Fights-with-your-dad-at-dinner FIL; Rewrites-your-guest-list FIL; 'The kids prefer my house' FIL; Name-picked-for-baby-#2 FIL; Crisis-every-Sunday FIL; Lives-in-the-family-chat FIL; Public-callout FIL; Moves-in-for-a-month FIL; Plans-your-career-at-dinner FIL; Shows-up-unannounced FIL; The-FIL-who-ends-Thanksgiving FIL; Lawsuit-energy-about-the-will FIL

---

### Idea 82 · card 698 · how cooked is your grandma

- Current chart: `/workspace/x-growth/ideas/media/maxim-82.png`. Uploaded hash: `aa5148ea8373a19fbfafe48f89c65fcd.png`.
- Current point count: 17 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your grandma
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and Sunday lunches. Not family advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 19 items**

Casserole grandma; Knitting grandma; Church grandma; Photo-album grandma; Handwritten-card grandma; Garden grandma; Crossword grandma; Library grandma; Sourdough grandma; Bird-watching grandma; Early-coffee grandma; Brings-dessert grandma; Quiet-in-the-corner grandma; Babysits-and-leaves grandma; Seamstress grandma; Sunday-call grandma; Recipe-box grandma; Walks-slowly-on-purpose grandma; Candy-in-the-bowl grandma

**top right (Chaotic but happy) · 19 items**

Cruise grandma; Always-hosting grandma; Travel grandma; Facebook-famous grandma; Spoils the grandkids grandma; Pickleball grandma; Group-trip planner grandma; Second-home grandma; Church-committee grandma; 'We're going to Italy' grandma; Content-creator grandma; Always-on-a-bus-tour grandma; Spa-weekend grandma; Grandkids-every-weekend grandma; Charity-gala grandma; Pilates grandma; 'Let me call my friend' grandma; Family-newsletter grandma; New-hobby-every-month grandma

**bottom left (Chill and unimpressed) · 20 items**

Facebook grandma; 'In my day' grandma; Forwards-chain-emails grandma; 'You look thin' grandma; 'I'm only asking' grandma; Silent-judgment grandma; 'When are you giving me more' grandma; Comments-on-the-house grandma; Compares-you-to-a-cousin grandma; 'We don't do it that way' grandma; Hangs-up-and-calls-back grandma; Corrects-your-cooking grandma; Brings-her-own-food grandma; 'I saw it on Facebook' grandma; Sits-in-the-car-for-20-minutes grandma; 'Just dropping by' grandma; Rearranges your kitchen grandma; One-eyebrow grandma; 'I told you so' grandma; Doomscrolling grandma

**bottom right (Chaotic and cooked) · 19 items**

Takes-over-Christmas grandma; 'We're hosting, I decided' grandma; Moves-in-for-a-month grandma; Posts-the-kids-without-asking grandma; Group-chat admin grandma; Rewrites-your-guest-list grandma; Name-picked-for-baby-#2 grandma; Shows-up-unannounced-with-a-van grandma; Fights-with-the-other-grandma grandma; 'The kids prefer my house' grandma; Surprise-puppy-for-the-kids grandma; Crisis-every-Sunday grandma; Lives-in-the-family-chat grandma; Public-callout grandma; Vacation-with-you-every-year grandma; Plans-a-wedding-for-a-toddler grandma; Emergency-every-holiday grandma; The-grandma-who-ends-Thanksgiving grandma; Guilt-trip-as-a-love-language grandma

---

### Idea 83 · card 699 · how cooked is your ex

- Current chart: `/workspace/x-growth/ideas/media/maxim-83.png`. Uploaded hash: `76b0e1986244e1bcf43236d4f2e4b4a7.png`.
- Current point count: 17 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your ex
- Axes (unchanged): up You; down Still checking their profile; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and over it, Chaotic but over it, Chill but checking, Chaotic and cooked.
- Footer (unchanged): Based on vibes and screenshots. Not relationship advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and over it) · 20 items**

Civil-ex; 'Hope you're well' ex; Returns-the-box-on-time ex; Quiet-unfriend ex; Co-parents-cleanly ex; Sends-one-birthday-text ex; No-social-media-lurking ex; Splits-the-friends-fairly ex; Dog-handoff-is-calm ex; Never-mentions-you-online ex; Pays-their-half ex; Same-city-no-drama ex; Lets-the-group-stay-intact ex; New-relationship-they-don't-advertise ex; Apologized-once-and-meant-it ex; Leaves-you-alone ex; Friendly-nod-at-the-grocery ex; Shared-playlist-stays-shared ex; No-mutual-friend-interrogation ex; Grown-up ex

**top right (Chaotic but over it) · 19 items**

'We're still friends' ex; Always-at-the-same-parties ex; Travelled-and-got-interesting ex; Startup-glow-up ex; Content-creator-now ex; Runs-in-your-run-club-now ex; Looks-great-and-you-hate-it ex; Joined-your-friend-group-for-real ex; Always-hosting, still ex; New-hobby-every-month ex; Networker ex; Marathon-now ex; Van-life-now ex; Engaged-in-six-months ex; Lives-in-the-same-group-chat ex; Public-glow-up ex; 'We should all get dinner' ex; Soft-launched-a-new-person ex; Festival-circuit ex

**bottom left (Chill but checking) · 20 items**

'My phone died' ex; Leaves-you-on-read ex; 'I need space' forever ex; One-word-replies ex; Lurks-and-never-likes ex; 'I'm not ready' for two years ex; Forgot-they-still-have-a-key ex; Still-in-recents ex; Avoidant ex; 'Let's play it by ear' about the couch ex; Takes-3-days-to-venmo ex; Rewrites-the-story-to-friends ex; 'I'm fine' ex; Nostalgia-texts-at-1am then-gone ex; Dry-humor-that-stings ex; Still-wears-the-sweatshirt ex; Mute-but-not-block ex; 'Work is crazy' about the deposit ex; Passive-aggressive-notes ex; Only-talks-through-a-friend ex

**bottom right (Chaotic and cooked) · 19 items**

Love-bombs-then-disappears ex; Drama-forwarder ex; Posts-about-you-without-naming-you ex; Shows-up-unannounced ex; Added-your-mom-on-instagram ex; Group-chat-with-your-friends-still ex; Crisis-every-Sunday ex; New-person-in-your-spot-in-two-weeks ex; Public-callout ex; Fights-in-the-comments ex; Keeps-the-dog-hostage ex; Screenshots-leave-the-chat ex; Invites-themselves-to-your-wedding ex; Borrowed-money-never-back ex; The-ex-who-ends-the-friend-group ex; Always-on-stories, of your street ex; Lives-in-your-notes-app ex; Revenge-glow-up-tour ex; Starts-a-group-chat-about-you ex

---

### Idea 84 · card 700 · how cooked is your landlord

- Current chart: `/workspace/x-growth/ideas/media/maxim-84.png`. Uploaded hash: `5fcd573e35391398eb56b30d5ea39da7.png`.
- Current point count: 16 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your landlord
- Axes (unchanged): up You; down You; left Chill; right Chaotic.
- Corner labels (unchanged): Chill and happy, Chaotic but happy, Chill and unimpressed, Chaotic and cooked.
- Footer (unchanged): Based on vibes and leaking ceilings. Not legal advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Chill and happy) · 20 items**

Fixes-things-fast landlord; Pays-for-the-good-repairs landlord; Gives-notice landlord; Fair-deposit landlord; Quiet-building landlord; Replies-the-same-day landlord; Lets-you-paint landlord; Knows-the-building landlord; No-surprise-fees landlord; Renews-without-a-fight landlord; Leaves-you-alone landlord; Clear-lease landlord; Heat-that-works landlord; Takes-care-of-pests landlord; Meets-you-on-time landlord; Small-building-they-live-in landlord; Reasonable-rent-bump landlord; Lets-you-have-a-dog landlord; Sends-receipts landlord; Human landlord

**top right (Chaotic but happy) · 18 items**

Always-renovating landlord; Portfolio-of-12-buildings landlord; Startup-landlord; Content-creator-property landlord; New-amenities-every-year landlord; Networker landlord; Always-on-a-plane landlord; 'We're doing a roof deck' landlord; Professional-management landlord; Brand-new-build landlord; Self-guided-tours landlord; Dynamic-pricing landlord; App-for-everything landlord; Instagram-building landlord; Short-term-and-long-term landlord; Family-office landlord; Convert-to-condos energy landlord; Always-hosting-open-houses landlord

**bottom left (Chill and unimpressed) · 20 items**

Takes-3-days-to-reply landlord; 'I'll look into it' landlord; Forgotten-work-order landlord; 'That's normal' landlord; Heat-is-'fine' landlord; 'The last tenant never complained' landlord; Nitpicks-the-move-out landlord; Surprise-inspection-energy landlord; 'Per the lease' landlord; Leaves-you-on-read landlord; One-word-replies landlord; Shows-up-without-notice-almost landlord; Blames-the-previous-tenant landlord; 'We don't do it that way' landlord; Raises-rent-for-no-upgrade landlord; Slow-deposit landlord; 'You should have emailed' landlord; Corrects-your-maintenance-request landlord; Silent-for-a-week landlord; 'I'm only asking' about guests landlord

**bottom right (Chaotic and cooked) · 19 items**

Shows-up-unannounced landlord; Enters-with-a-camera landlord; Eviction-energy landlord; Surprise-renovation-at-7am landlord; Sells-the-building-mid-lease landlord; Keeps-the-deposit-for-fun landlord; Changes-the-locks-story landlord; Harassment-via-the-portal landlord; Crisis-every-Monday landlord; Illegal-fees landlord; Turns-off-the-heat-during-a-dispute landlord; Lists-your-apartment-while-you're-in-it landlord; Public-callout-in-the-hallway landlord; Moves-in-a-cousin-next-door landlord; The-landlord-who-ends-the-building-chat landlord; Construction-for-14-months landlord; 'We're converting to short-term' landlord; Threatens-the-lease landlord; Shows-the-unit-while-you're-in-the-shower landlord

---

### Idea 85 · card 701 · how cooked is your life around 35, women edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-85.png`. Uploaded hash: `4df6923bb8a167abb9d8ae496b99eb5d.png`.
- Current point count: 22 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 35, women edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a mortgage. Not life advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Book club that actually meets; Garden in a real yard; Sourdough, settled; Soft-life on purpose; Farmers-market Saturdays; Yoga-at-home or a studio; Library card, used; Home-cooked Sundays; Crossword; Pottery; Hiker group; Film camera; One reliable friend group; Sunday reset; Dog park; Letter writing; Partner who shows up; Kids' bedtime, on time; Early coffee; Soup on the stove

**top right (Wrecked but fun) · 19 items**

Pilates; Startup or second act; Travel every quarter; Always-hosting; Content-creator; Run club; Group trip planner; Mom of 2; Law or medicine peak hours; New-hobby-every-month; Van-life still on the list; Ski weekends; Always on a plane; Networker; Six group chats; Pinterest house; 'We're doing a retreat'; City hop for a job; PTA plus a job

**bottom left (Fit but dull) · 20 items**

'I'm fine' at 35; Doomscrolling after bedtime; Astrology; 'We should hang soon'; Career plateau; 'I'll start the savings later'; Avoidant with friends; True-crime at 1am; One-word texts; 'Work is crazy'; Comparing Instagram; 'I told you so' from a parent; Muted chats; Rewatches the same show; Rental they outgrew; Sunday scaries; Student loans leftover; Forgot their own birthday; 'You look tired'; Silent judgment at school pickup

**bottom right (Falling apart and cooked) · 18 items**

'We're hosting, I decided'; Influencer era; 'Honey, I quit. It's a startup'; 17 activities; House-reno they can't afford; Bought a dog without asking; Always-on-stories; Perfectionist spiral; Crisis every Sunday; Lives in the group chat; Public callout; Home-reno, year 3; The year everything happens at once; Family-newsletter they regret; PTA president; Third activity of the day; Posts the kids every hour; HOA plus a job plus a family

---

### Idea 86 · card 702 · how cooked is your life around 25, women edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-86.png`. Uploaded hash: `0971b8118ea361b848bb3ad00e65aa3a.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 76. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 25, women edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and rent. Not life advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Book club in a shared apartment; Plant collection; Sourdough attempt; Soft-life era; Farmers market; Yoga video; Library card; Home-cooked Sundays when she has the kitchen; Crossword; Pottery class; Hiker group; Film camera; Thrifted wardrobe; Letter writing; One reliable friend; Picnic; Garden balcony; Quiet relationship; Sunday reset; Coffee-shop work, actually working

**top right (Wrecked but fun) · 18 items**

Pilates membership; First real job sprint; Travel every quarter; Always-hosting; Content-creator start; Run club; Group trip planner; Law or med school; New-hobby-every-month; Van-life fantasy; Ski weekends; Always on a plane or a train; Networker; Six group chats; City hop; 'We're doing a retreat'; Festival summers; Internship glow

**bottom left (Fit but dull) · 20 items**

Situationship on year two; 'I'm fine'; Doomscrolling the ex; Astrology era; 'We should hang soon'; 'I'll start the savings later'; Avoidant dating; True-crime at 1am; One-word texts; 'Work is crazy'; Comparing Instagram; 'I told you so' from a parent; Muted chats; Rewatches the same show; 'I'm not ready'; Rental with too many roommates; Sunday scaries; Student loans; Forgot their own birthday; Homesick and hiding it

**bottom right (Falling apart and cooked) · 18 items**

Always-on-stories; Love-bombs then disappears; Crisis every Sunday; Lives in the group chat; Public callout; 17 activities and a job; Wedding-every-weekend burnout; Bought a dog in a studio; Perfectionist spiral; The year everything happens at once; Family-newsletter they regret; Triple texts then silent; Jealousy in the friend group; The friendship that ends in a chat; Posts the fight; Moves apartments twice; 'We're basically engaged' after 3 weeks; Party-every-Friday burnout

---

### Idea 87 · card 703 · how cooked is your life around 60 according to grok, men edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-87.png`. Uploaded hash: `89b0246aa8b12c69199a392016125a93.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 77. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 60 according to grok, men edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a pension. Not life advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Grill and a quiet yard; Fishing at dawn; Hardware-store mornings; Crossword and coffee; Grandkids on Sundays; Garden; Bird feeder; Early bedtime; Radio in the shed; Sunday paper; Tool wall; Slow cooker; Dog walk; Letter writing; One reliable friend; Long walk; Puzzle table; Map in the glovebox; History documentaries, on purpose; Coffee at 5am, on purpose

**top right (Wrecked but fun) · 19 items**

Travel every quarter; Always-hosting; Golf three times a week; Boat; Pickleball league; Second home; 'We're doing a reunion'; Grandkids every weekend; Mentor or board seat; New-hobby-every-month; Ski still, carefully; Content-creator granddad; Always on a plane; Charity board; Country club; Plans every family trip; Van-life retirement; Coach of adult kids' teams, still; Networker still

**bottom left (Fit but dull) · 19 items**

'In my day'; 'I'll fix it this weekend'; One-eyebrow; 'I told you so'; Doomscrolling the news; Forwards an article; 'The thermostat is fine'; Silent in the recliner; 'Ask your mother'; Naps at kickoff; Compares mileage; Leaves the room during feelings; Forgot a birthday; News radio all day; 'That's not how you park'; Corrects the story; Avoidant at holidays; 'I'm fine'; 'You look tired' to adult kids

**bottom right (Falling apart and cooked) · 19 items**

Takes over Christmas; Bought a boat and invited himself; Home-reno, year 12; 'We're hosting, I decided'; Moves in for a month; Crisis every Sunday; Lives in the family chat; Public callout at dinner; Fights about the will; The holiday that ends a relationship; Plans everyone's career at dinner; Shows up unannounced; Lawsuit energy; Third dog surprise; Family-newsletter they regret; Always-on-email in retirement; Surprise motorcycle, again; New truck energy; 'I don't need a doctor' until he does

---

### Idea 88 · card 704 · how cooked is your life around 60, women edition

- Current chart: `/workspace/x-growth/ideas/media/maxim-88.png`. Uploaded hash: `155ab15af888af3f4e915b32ac3d47df.png`.
- Current point count: 19 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 78. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life around 60, women edition
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes, a calendar and a pension. Not life advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Book club; Garden; Knit and a quiet house; Sourdough; Library mornings; Handwritten cards; Crossword; Bird watching; Early coffee; Photo albums; Long walk; Soup on the stove; Grandkids on Sundays; Walks the dog at 6; Pottery; Soft-life, earned; Sunday reset; Letter writing; Plant room; Picnic with one friend

**top right (Wrecked but fun) · 19 items**

Travel every quarter; Always-hosting; Pilates or water aerobics; Group trip planner; Content-creator grandma; Pickleball; 'We're going to Italy'; Spa weekends; Charity gala; New-hobby-every-month; Second home; Grandkids every weekend; Always on a plane; Family newsletter, well done; Church committee; 'We're doing a reunion'; Mentor; Networker still; Plans every family trip

**bottom left (Fit but dull) · 20 items**

Facebook era; 'In my day'; Forwards chain emails; 'You look thin'; 'I'm only asking'; Silent judgment; 'When are you giving me more grandkids'; Comments on the house; 'We don't do it that way'; Corrects the cooking; Hangs up and calls back; 'I saw it on Facebook'; Doomscrolling; One-eyebrow; 'I told you so'; Brings her own food; 'Just dropping by' energy; Compares cousins; 'I'm fine'; 'You look tired'

**bottom right (Falling apart and cooked) · 19 items**

Takes over Christmas; 'We're hosting, I decided'; Moves in for a month; Posts the kids without asking; Group-chat admin for the whole family; Rewrites the guest list; Shows up unannounced with a van; Fights with the other grandma; 'The kids prefer my house'; Crisis every Sunday; Lives in the family chat; Public callout; Vacation with you every year, required; Emergency every holiday; The holiday that ends a relationship; Guilt trip as a love language; Plans a wedding for someone who isn't engaged; Name picked for a baby not announced; Family-newsletter they regret

---

### Idea 89 · card 705 · how cooked is your life as a new dad (according to grok)

- Current chart: `/workspace/x-growth/ideas/media/maxim-89.png`. Uploaded hash: `9de40bf1bbb7a7f07fb9198b9f7776dd.png`.
- Current point count: 18 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 74. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life as a new dad (according to grok)
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes and sleep trackers. Not parenting advice..
- **PLACEHOLDER:** this title still has 'according to grok'. Keep those three words only if Grok really generated this label set. Otherwise drop them. Ali has not confirmed. Do not invent a citation to make the phrase look official.
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

3am bottle, calm; Walks the block at dawn; Takes the early shift on purpose; Learns the swaddle; Quiet house after 8; Grocery run as a gift; Home-cooked whatever they can; One reliable friend who shows up; Sunday reset, or the attempt; Letter to the baby; Photo dump, private album; Dog still gets a walk; Coffee, actually hot, once a day; Naps when the baby naps, sometimes; Reads one page; Lawn can wait; Board book voice; Partner who tags in; Slow cooker; Leave the house in 40 minutes, a win

**top right (Wrecked but fun) · 15 items**

Always-hosting anyway; Travel with a 3-month-old; Back at the gym at week 4; Startup plus a newborn; Group-chat announcements every hour; 'We're doing a retreat'; Networker with a baby carrier; Always on a plane to see grandparents; New-hobby-every-month, still; Plans every vacation; Stroller run club; Second baby conversation, early; Van-life with a car seat; Ski, somehow; Documentary of the first year, public

**bottom left (Fit but dull) · 20 items**

Sleeps through the baby; 'Just 5 more minutes'; 'Ask their mother'; Doomscrolling at 2am; 'I'm fine'; Silent in the den; Leaves the room during the cry; Forgot an appointment; Sunday scaries, worse; Comparing to other dads; 'Work is crazy' plus a newborn; One-word texts; Avoidant with friends; Rewatches the same show at 3am; 'I'll start being useful later'; Forgot their own birthday; Career stall fear; Student loans plus a baby; 'The thermostat is fine' during a cluster feed; One-eyebrow at the in-laws

**bottom right (Falling apart and cooked) · 19 items**

'Honey, I quit. It's a startup' with a newborn; Bought a dog without asking; Always-on-slack at 2am; Founder working at 2 AM, still; 'We're hosting' a week after birth; Crisis every Sunday; Lives in the work chat; Public callout about parenting; Third-activity energy; Home-reno, year 1, with a baby; The year everything happens at once; Family-newsletter they regret; Posts the baby every hour; Fights about whose turn; In-laws move in for a month; Surprise trip they booked; New truck energy; Crypto all-in, again; The group chat that becomes a press release

---

### Idea 90 · card 706 · how cooked is your life as a new mom

- Current chart: `/workspace/x-growth/ideas/media/maxim-90.png`. Uploaded hash: `c65e215ca277a4ee1b84ea721bc9d0b1.png`.
- Current point count: 17 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 72. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): how cooked is your life as a new mom
- Axes (unchanged): up Still fun; down Just surviving; left Healthy; right Falling apart.
- Corner labels (unchanged): Fit and fun, Wrecked but fun, Fit but dull, Falling apart and cooked.
- Footer (unchanged): Based on vibes and sleep trackers. Not medical advice..
- Data note: typologies and quoted phrases, placed by vibe, no numbers. Same humor density as the wife chart.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Fit and fun) · 20 items**

Cluster feeding, somehow calm; Walks the block at dawn; One hot coffee; Library storytime, later; Home-cooked when someone else shops; One reliable friend who shows up; Sunday reset, or the attempt; Letter to the baby; Private photo album; Dog still gets a walk; Partner who tags in; Slow cooker; Leave the house in 40 minutes, a win; Soft-life attempt; Plant still alive; Soup on the stove; Quiet after 8, sometimes; Board book voice; Naps when the baby naps, sometimes; A walk without the phone

**top right (Wrecked but fun) · 15 items**

Always-hosting anyway; Travel with a 3-month-old; Pilates at week 6; Startup plus a newborn; Group-chat announcements every hour; 'We're doing a retreat'; Networker with a baby carrier; Always on a plane to see grandparents; Pinterest nursery, finished; Stroller run club; Second baby conversation, early; Van-life with a car seat; Documentary of the first year, public; Mom group of 40; 'We're going to Italy' with an infant

**bottom left (Fit but dull) · 20 items**

'I'm fine'; Doomscrolling at 2am; 'You look tired' from everyone; Comparing Instagram moms; 'I told you so' from a parent; One-word texts after a long night; Avoidant with friends; True-crime at 1am; Sunday scaries, worse; Career pause confusion; 'I'll start being myself later'; Forgot their own birthday; Student loans plus a baby; Muted chats; Rewatches the same show; Silent judgment at the playgroup; Rental they outgrew, now with a crib; 'We should hang soon' that never happens; Astrology at 3am; Cluster feeding and a deadline

**bottom right (Falling apart and cooked) · 17 items**

'We're hosting, I decided' a week after birth; Influencer-newborn era; 'Honey, I quit. It's a startup'; 17 activities and a meltdown; Bought a dog without asking; Always-on-stories of the baby; Perfectionist spiral; Crisis every Sunday; Lives in the mom group chat; Public callout; Home-reno with a newborn; The year everything happens at once; Family-newsletter they regret; Posts the baby every hour; In-laws move in for a month; Third activity of the day, week 3; The group chat that becomes a press release

---

### Idea 91 · card 707 · where smart people move in Asia

- Current chart: `/workspace/x-growth/ideas/media/maxim-91.png`. Uploaded hash: `3cf434ac8b2e1570e27606141eb01923.png`.
- Current point count: 21 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Asia
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Chiang Mai; Da Nang; Hanoi; Hoi An; Phuket (off-strip); Cebu; Penang; Bali (the quiet side); Osaka (some arriving); Taipei (some); Busan; Fukuoka; Davao; Chiang Rai; Siem Reap; George Town, Penang; Hue; Yogyakarta

**top right (Smart and booming) · 18 items**

Singapore; Tokyo; Seoul; Hong Kong (if you can); Taipei; Bangalore; Mumbai (if you can); Dubai; Shenzhen; Shanghai (if you can); Osaka; Kyoto (if you can); Kuala Lumpur (some); Bangkok (some); Ho Chi Minh City (some); Abu Dhabi; Doha; Kuala Lumpur

**bottom left (Dumb and emptying) · 17 items**

Tbilisi as a stand-in 'Asia-adjacent' plan you outgrow; A visa-run town; A resort town in the off season; A short-term rental life; A city you don't speak, still, after two years; A place picked only for weather; A digital-nomad street you outgrew; A border town; A compound with no local friends; A 90-day visa loop; A posting you didn't choose; A cheap apartment under a flight path; A city after the scene moved; A 'hub' that is only a mall; An island with a once-a-week ferry; A language school as the whole plan; Back to your parents' house in another country

**bottom right (Smart but leaving) · 18 items**

Hong Kong (leaving for cost or policy); Singapore (if the cost wins); Tokyo (if the hours win); Seoul (if the hours win); Shanghai (leaving); Beijing (leaving); Dubai (if the visa ends); Bangalore (some leaving); Mumbai (some leaving); Shenzhen (some leaving); Leaving Bali when it got loud; Leaving Bangkok when it got loud; Leaving Chiang Mai when it got loud; A job that moved to Singapore, from you; A job that moved to the US; The city you outgrew; Sydney as the next hop; London as the next hop

---

### Idea 92 · card 708 · where smart people move in Latin America

- Current chart: `/workspace/x-growth/ideas/media/maxim-92.png`. Uploaded hash: `f28d6e78d9e6784994c6ef0db5ae71e7.png`.
- Current point count: 18 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 70. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Latin America
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 17 items**

Oaxaca; Guadalajara; Quito; Cartagena (off-season); Florianópolis (some); Tulum (the quieter side, maybe not); Playa del Carmen (some arriving, some leaving); Arequipa; Valparaíso; Córdoba, Argentina; Mendoza; Cuenca, Ecuador; Santa Marta; Puebla; Mérida; Porto Alegre; Recife

**top right (Smart and booming) · 18 items**

Mexico City; Medellín; Buenos Aires (if you can); Santiago; São Paulo; Montevideo; Panama City; San José, Costa Rica; Lima (some); Bogotá (some); Rio (some); Curitiba; Campinas; Rosario; Punta del Este (if you can); Monterrey; Punta del Este; Lima

**bottom left (Dumb and emptying) · 17 items**

A resort town in the off season; A short-term rental life; A visa-run town; A city you don't speak, still; A place picked only for weather; A digital-nomad street you outgrew; A compound with no local friends; A 90-day visa loop; A cheap apartment under a flight path; A 'hub' that is only a mall; An island with a once-a-week ferry; A language school as the whole plan; A border town; A city after the scene moved; Back to the US; Back to Europe; A posting you didn't choose

**bottom right (Smart but leaving) · 18 items**

Mexico City (if the cost or safety math changes); Buenos Aires (if inflation wins); São Paulo (some leaving); Santiago (some leaving); Medellín (if the scene got loud); Tulum price-out; Playa del Carmen price-out; Rio (some leaving); Bogotá (some leaving); Leaving for the US; Leaving for Europe; Leaving for Portugal; The city you outgrew; A job that moved north; A visa that ends; Miami as the next hop; Madrid as the next hop; Lisbon as the next hop

---

### Idea 93 · card 709 · where smart people move in Spain

- Current chart: `/workspace/x-growth/ideas/media/maxim-93.png`. Uploaded hash: `4bb931f079c2495411268098f6b8a609.png`.
- Current point count: 16 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 70. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Spain
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Valencia; Alicante; Granada; Zaragoza; A Coruña; Seville (some); Murcia; Santander; Gijón; Cádiz; Tarragona; Girona; Toledo; Salamanca; Las Palmas; Santa Cruz de Tenerife; Palma (some); Málaga (some arriving)

**top right (Smart and booming) · 17 items**

Madrid; Barcelona (if you can); Bilbao; San Sebastián; Palma (if you can); Málaga (if you can); Seville (some arriving); Pamplona; Vitoria-Gasteiz; Santiago de Compostela; Oviedo; Logroño; Marbella (if you can); Sitges; Getafe no; Marbella; Córdoba

**bottom left (Dumb and emptying) · 17 items**

Canary Islands as a weather-only plan; A resort town in January; A short-term rental life; A visa-run plan; A city you don't speak, still; A digital-nomad street you outgrew; A coastal town after the season; A village with one bus; A flat over a bar you can't sleep in; A university town in August; A place picked only for a cheap ticket; A commute that eats the evenings; The house far from any cousins; A 'hub' that is only a mall; Back to your parents' house; A 90-day loop; An island with a once-a-week ferry

**bottom right (Smart but leaving) · 18 items**

Barcelona price-out; Madrid price-out; San Sebastián price-out; Palma price-out; Ibiza price-out; Málaga after the bump; Valencia after the bump; Leaving for Portugal; Leaving for France; Leaving for the US; Leaving for Latin America; The city you outgrew; A job that moved to Madrid, from you; A job that moved to Lisbon; A visa that ends; Bilbao after the bump; Seville after the bump; A coastal town you outgrew

---

### Idea 94 · card 710 · where smart people move in Italy

- Current chart: `/workspace/x-growth/ideas/media/maxim-94.png`. Uploaded hash: `5191216fd3ccdd46eb8ee02917bf0c6f.png`.
- Current point count: 17 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in Italy
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Bari; Palermo; Puglia towns; 1 euro house in Sicily (the fantasy vs the work); Catania; Lecce; Perugia; Trieste (some); Genoa (some); Parma; Modena; Ancona; Pescara; Taranto; Reggio Calabria; Messina; Cagliari; Genoa

**top right (Smart and booming) · 18 items**

Milan; Bologna; Florence (if you can); Turin; Rome (if you can); Trieste; Verona; Lake Como (if you can); Tuscany village (if you can actually live there); Sardinia (the workable towns); Padua; Brescia; Bergamo; Trento; Bolzano; Vicenza; Treviso; Parma

**bottom left (Dumb and emptying) · 17 items**

A 1 euro house with a 100,000 euro roof; A village with one bus and no doctor; A short-term rental life; A coastal town after the season; A university town in August; A place picked only for a cheap ticket; A flat over a bar you can't sleep in; A commute that eats the evenings; The house far from any cousins; A 'hub' that is only a mall; Back to your parents' house; A visa that ends; An island with a once-a-week ferry; A tourist center with no winter; A house you can't heat; A burocracy-only plan; A postcard town with no work

**bottom right (Smart but leaving) · 18 items**

Milan price-out; Rome price-out; Florence price-out; Lake Como price-out; Venice (living there vs visiting); Bologna after the bump; Turin (some leaving); Leaving for Spain; Leaving for France; Leaving for the UK; Leaving for the US; The city you outgrew; A job that moved north; A job that moved to Switzerland; A visa that ends; Naples (some leaving); Palermo (some leaving); A coastal town you outgrew

---

### Idea 95 · card 711 · where smart people move in France

- Current chart: `/workspace/x-growth/ideas/media/maxim-95.png`. Uploaded hash: `750c57122499ce5bfdf9e8592111914b.png`.
- Current point count: 16 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 68. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in France
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Nantes; Montpellier; Lille; Rennes; Toulouse (some); Grenoble; Clermont-Ferrand; Angers; Tours; Reims; Caen; Brest; Le Havre; Dijon; Limoges; Orléans; Saint-Étienne; Rouen

**top right (Smart and booming) · 15 items**

Paris (if you can); Lyon; Bordeaux; Nice (if you can); Toulouse (some arriving); Annecy; Biarritz (if you can); Strasbourg; Aix-en-Provence; Provence village (if you can actually live there); Versailles; Boulogne-Billancourt; Bayonne; La Rochelle; Toulouse

**bottom left (Dumb and emptying) · 17 items**

Paris suburbs as a default, not a choice; A village with one bus; A coastal town after the season; A university town in August; A short-term rental life; A place picked only for a cheap ticket; A flat over a bar you can't sleep in; A commute that eats the evenings; The house far from any cousins; Back to your parents' house; A visa that ends; A postcard town with no work; A house you can't heat; A 'hub' that is only a mall; An island with a once-a-week ferry; A tourist center with no winter; A banlieue with no plan and no friends

**bottom right (Smart but leaving) · 18 items**

Paris price-out; Nice price-out; Biarritz price-out; Annecy price-out; Lyon after the bump; Bordeaux after the bump; Marseille (some leaving); Leaving for Spain; Leaving for Portugal; Leaving for Switzerland; Leaving for the UK; Leaving for the US; The city you outgrew; A job that moved to Paris, from you; A job that moved to London; A visa that ends; Provence after the bump; A coastal town you outgrew

---

### Idea 96 · card 712 · where smart people move in the Nordics

- Current chart: `/workspace/x-growth/ideas/media/maxim-96.png`. Uploaded hash: `dc2a82a5366440e7418264aab918a82f.png`.
- Current point count: 15 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 67. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people move in the Nordics
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, rent prices and one Reddit thread. Not census data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 17 items**

Odense; Uppsala; Tampere; Aalborg; Turku; Umeå; Linköping; Oulu; Kristiansand; Esbjerg; Västerås; Jönköping; Jyväskylä; Kuopio; Tromsø (some arriving); Lofoten (the workable towns); Reykjavik suburbs

**top right (Smart and booming) · 15 items**

Stockholm (if you can); Copenhagen (if you can); Oslo (if you can); Helsinki (if you can); Gothenburg; Aarhus; Bergen; Malmö; Reykjavik; Trondheim; Lund; Espoo; Stavanger; Tromsø; Roskilde

**bottom left (Dumb and emptying) · 17 items**

A village with one bus and a long winter; A coastal town after the season; A university town in July; A short-term rental life; A place picked only for a salary screenshot; A commute that eats the evenings and the light; The house far from any cousins; Back to your parents' house; A visa that ends; A postcard town with no winter plan; A dark season you didn't budget for; A 'hub' that is only a mall; A housing queue you didn't believe; A cabin with no plan and no car; An island with a once-a-week ferry; A posting you didn't choose; A city you don't speak, still, after two years

**bottom right (Smart but leaving) · 18 items**

Oslo price-out; Copenhagen price-out; Stockholm price-out; Helsinki (some leaving); Reykjavik price-out; Bergen after the bump; Gothenburg (some leaving); Leaving for Germany; Leaving for the Netherlands; Leaving for the UK; Leaving for the US; The city you outgrew; A job that moved south; A visa that ends; Tromsø after the season; Lofoten after the season; Malmö after the bump; A dark season that sent you home

---

### Idea 97 · card 713 · where smart people retire in Asia

- Current chart: `/workspace/x-growth/ideas/media/maxim-97.png`. Uploaded hash: `ee69adb8d27b5c06137e351845b73028.png`.
- Current point count: 18 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people retire in Asia
- Axes (unchanged): up Living the dream; down Cooked; left Affordable; right Expensive.
- Corner labels (unchanged): Cheap paradise, Expensive but dreamy, Cheap but rough, Expensive and cooked.
- Footer (unchanged): Based on vibes and cost of living. Not retirement advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Cheap paradise) · 18 items**

Hoi An; Da Nang; Cebu; Goa; Sri Lanka coast; Siem Reap; Phuket (the quieter side); George Town, Penang; Hua Hin; Chiang Rai; Nha Trang; Subic; Dumaguete; Ubud (the quieter side); A beach town with a clinic; A mid-size city with a hospital you checked; An apartment with an elevator, on purpose; A town with other retirees and a bus

**top right (Expensive but dreamy) · 17 items**

Chiang Mai; Penang; Bali (the quiet side); Kuala Lumpur; Okinawa; Kyoto (if you can); Taipei; Singapore (if you can); Hong Kong (if you can); Osaka; Fukuoka; Bangkok (some); Seoul (if you can); Tokyo (if you can); Dubai (if the visa works); Abu Dhabi; Doha

**bottom left (Cheap but rough) · 18 items**

A resort you never leave; A compound with no local friends; A place picked only for the visa; A beach town in typhoon season, every year; An 'expat bubble' you outgrow; A medical-tourism town with no other plan; A mountain town with no hospital; A city that got expensive after you arrived; The house the kids never visit; A walk-up after 75; A village with a once-a-week market; The apartment over a nightclub; A country you can't get meds in; A second-passport plan that stalls; A 90-day visa loop in retirement; A cruise you can't get off; The 'deal' with hidden fees; A language you never started

**bottom right (Expensive and cooked) · 18 items**

Singapore (cost); Hong Kong (cost); Tokyo (if the stairs or the cost win); Seoul (if the cost wins); Dubai (if the visa ends); Shanghai (leaving); Bangkok (if the air or the traffic wins); Bali when it got loud; Phuket when it got loud; Leaving for Australia for care; Leaving for Europe for care; Leaving for the US for care; The city you outgrew; A visa that ends; A hospital you have to fly to; Kyoto after the bump; Taipei after the bump; A beach town you outgrew

---

### Idea 98 · card 714 · where smart people raise their kids in the suburbs

- Current chart: `/workspace/x-growth/ideas/media/maxim-98.png`. Uploaded hash: `d6388f5849b21f3f3fef4b239dbcb563.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 71. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people raise their kids in the suburbs
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, school pickup lines and one Reddit thread. Not census or school ranking data..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 18 items**

Overland Park; Sugar Land; The Woodlands; Gilbert, Arizona; Alpharetta; Cary (some); Fort Collins; Boise suburbs; Madison suburbs; Columbus suburbs; Indianapolis suburbs; Kansas City suburbs; Omaha suburbs; Des Moines suburbs; Greenville, South Carolina suburbs; Chattanooga suburbs; Huntsville suburbs; Raleigh-adjacent towns

**top right (Smart and booming) · 18 items**

Naperville; Plano; Frisco; Irvine; Cary; Carmel, Indiana; Bellevue; Scarsdale; Palo Alto (if you can); Lexington, Massachusetts; Westchester; North Jersey; Brentwood, Tennessee; Brookline; Newton, Massachusetts; Bethesda; McLean; Cupertino

**bottom left (Dumb and emptying) · 17 items**

Exurb with a 90 minute commute; A HOA with no sidewalks; A new-build with no trees and no shops; A school-rating-only plan; A house far from any cousins; A suburb with no third places; A driveway life with no friends yet; A bus that never comes; A short-term rental in a suburb, with kids; A split-custody commute; A 'good district' you can't afford to leave; A cul-de-sac with no kids the same age; A basement you never finish; A move for a school that then redistricts; A 2-hour after-school sports commute; A house you can't heat or cool calmly; A neighborhood with no library and no park

**bottom right (Smart but leaving) · 18 items**

Palo Alto price-out; Irvine price-out; Bellevue price-out; Scarsdale price-out; Long Island price-out; Westchester price-out; North Jersey price-out; Brookline price-out; Leaving for a cheaper metro; Leaving for the city again; Leaving for another country; The suburb you outgrew; A job that went remote, then went back, far away; A district you moved for, then left; A HOA fight that ends the plan; A commute that ate the evenings; A house that became the whole personality; A 90-minute school run that broke the week

---

### Idea 99 · card 715 · where smart people go on their honeymoon

- Current chart: `/workspace/x-growth/ideas/media/maxim-99.png`. Uploaded hash: `828430f949ab558509544c62eb666e6a.png`.
- Current point count: 18 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 70. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people go on their honeymoon
- Axes (unchanged): up Everyone; down Everyone regrets it; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but popular, Smart and popular, Dumb and regretted, Smart but lonely.
- Footer (unchanged): Based on vibes and wedding group chats. Not travel advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but popular) · 17 items**

Staycation; Road trip in Portugal; A cabin with no itinerary; A train trip; A national park and a porch; A small hotel in a town you can walk; A week at a friend's empty house; A beach town in shoulder season; A long weekend that is actually long; A cooking-and-walking trip; A ferry and a quiet island; A bookstore city; A hike and a bathtub; A place with no content plan; A second week at home, on purpose; A family house, just the two of you; A cheap flight to a city with good food

**top right (Smart and popular) · 17 items**

Maldives; Santorini; Amalfi Coast; Paris; Japan; Mauritius; Seychelles; Hawaii (if you can); Safari in Tanzania; Iceland; Kyoto; Bali (the quiet side, if you can); A villa you actually booked early; New Zealand; Patagonia; A Greek island you researched; A ryokan week

**bottom left (Dumb and regretted) · 18 items**

Honeymoon with the in-laws; A group trip that is not a honeymoon; A house with 16 people and one bathroom; A booking you made late; A flight that lands at midnight; A cruise you can't get off; A resort you never leave, and resent; A 'surprise' that nobody wanted; A destination with the wrong season; A hotel that was not as described; A trip with no days off; A content day that outruns the week; A seating-chart energy, but it's just you two, fighting the itinerary; A visa you didn't check; A connection that misses; A budget that explodes on day two; A place you picked only for the photos; A week that is only logistics

**bottom right (Smart but lonely) · 18 items**

Cancún all-inclusive (if it's only the buffet); Las Vegas (if it's only the night); Disney (if it's only the plan); Bali when it got loud; A cruise that becomes the whole story; The trip that becomes content; The trip that becomes a fight; An airport honeymoon; A 'workation' honeymoon; A wedding-guest-tour that never ends; A villa with a manager in your kitchen; A safari you under-prepared for; An island with a once-a-day boat and a missed boat; A booking that explodes the budget; A schedule that never sleeps; A place you can't get care if you need it; A luxury week you can't enjoy because of the bill; A destination you outgrew on day three

---

### Idea 100 · card 716 · where smart people study abroad

- Current chart: `/workspace/x-growth/ideas/media/maxim-100.png`. Uploaded hash: `cd9939c3b9e2e54cd27d8e35596cf1f0.png`.
- Current point count: 20 in the original brief (the live render matches this sparse layout, with large gaps).
- New point count: 70. Keep every current item that still fits the angle, and use the full list below.
- Title (unchanged): where smart people study abroad
- Axes (unchanged): up Everyone; down Everyone; left Dumber; right Smarter.
- Corner labels (unchanged): Dumb but booming, Smart and booming, Dumb and emptying, Smart but leaving.
- Footer (unchanged): Based on vibes, tuition fees and exchange student stories. Not admissions advice..
- Data note: names below are real places, instruments, or paths, placed by vibe, not by a census, ranking, or return figure. Do not add fake stats. The footer already says this is not official advice.
- Spread items over all 4 quadrants. Pack them. Bottom-right stays the dotted cooked or leaving quadrant.

**top left (Dumb but booming) · 17 items**

Prague; Budapest; Lisbon; Porto; Valencia; Krakow; Tallinn; Vilnius; Buenos Aires; Cape Town; Mexico City; Santiago; Athens; Rome (some); Florence (some, also TR); Galway; Granada

**top right (Smart and booming) · 18 items**

London (if you can); Barcelona (if you can); Amsterdam; Berlin; Paris (if you can); Copenhagen; Seoul; Tokyo; Singapore; Melbourne; Sydney; Toronto; Boston; Madrid; Dublin (if you can); Edinburgh; Florence (if you can); Munich

**bottom left (Dumb and emptying) · 17 items**

A program you picked only for the photos; A campus town in August, when you arrive wrong; A city you don't speak, with no language plan; A short-term let life; A visa you didn't start early; A budget that assumes free weekends forever; A 'hub' that is only a mall; A party year with no classes you can transfer; A place with no international office that answers; A commute that eats the term; Back to your parents' house mid-year; A credit transfer that fails; A housing queue you didn't believe; A roommate lottery that becomes the year; A program that is only online, abroad; A city after the scene moved; A semester that is only logistics

**bottom right (Smart but leaving) · 18 items**

London price-out; Paris price-out; NYC study-away price-out; Sydney price-out; Singapore price-out; Amsterdam price-out; Dublin price-out; Boston price-out; Leaving mid-year; A visa that ends early; A program that moves online; The city you outgrew in a semester; A job that started at home, so you left early; A health thing that sends you home; A budget that breaks in month two; Tokyo after the bump; Seoul after the bump; Barcelona after the bump

---

