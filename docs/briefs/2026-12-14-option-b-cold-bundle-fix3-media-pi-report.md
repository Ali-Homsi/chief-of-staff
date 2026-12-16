# Option B cold bundle fix 3, item 2 (media): implementer report

Date: 2026-12-14 (Damascus). Scope: `state/cold_hunt_helper.py` media handling plus the offline fixtures that
touch it. Implementation only.

## Files changed

- `state/cold_hunt_helper.py` (only production file).
- This report.

No other file was edited. No external repo was imported or modified.

## Read-only anchors inspected

- `~/Repos/x-creation/scripts/grok_import.py` lines 231 to 274 (`_media_url`, `_clean_media`).
- `~/Repos/x-creation/scripts/media.py` `ALLOWED_HOSTS` (`pbs.twimg.com`, `video.twimg.com`).
- `~/Repos/x-creation/docs/grok/schemas.v1.json` lines 1 to 8 and the cold `item.media` node (max 4,
  `kind`/`src`/`poster` only).

The importer semantics are mirrored locally; nothing is imported from x-creation and no live call is made.

## Changed functions and data

- New constants: `MEDIA_ALLOWED_HOSTS`, `MEDIA_KIND_ALIASES`, `MEDIA_KINDS`, `MEDIA_MAX_ENTRIES`,
  `MEDIA_CONTROL_RE`.
- New pure helpers:
  - `_media_kind`: maps X's raw `animated_gif` to the dashboard `gif` kind (raw and normalized paths), other kinds
    pass through lowercased.
  - `_media_url`: the URL exactly as `grok_import._clean_media` keeps it. HTTPS only, hostname in
    `scripts/media.py` `ALLOWED_HOSTS`, no userinfo, no port other than 443, 1 to 2000 chars, no whitespace or
    control characters.
  - `_project_cold_media`: returns `(dashboard entries, problems)`. Photo and gif require an importable `src`, a
    video requires an importable `poster` and never an `src`. Only `kind`/`src`/`poster` are projected; the rich
    local entry is left untouched. A GIF poster is optional; an invalid or absent one is simply not projected.
- `_resolve_media` (raw v2 path): maps the kind, keeps the rich metadata, and adds an explicit hold for an
  unknown kind, a photo or gif whose `src` is not fetchable, or a video with no importable poster. Unresolved
  keys and missing playable URLs behave as before.
- `_normalize_ready_parent` (normalized path): maps `animated_gif` to `gif` on a copy of the supplied entry, holds a
  photo or gif without an importable `src`, holds a video without an importable poster, and keeps the previous
  malformed-poster hold for photos and gifs.
- `_mixed_parent_entry`: unchanged. The existing rule that raw media-key holds are moot when the row supplied its
  own attachment list still applies; the new raw holds start with `media key `, so they follow the same rule.
- `build_cold_item`: the candidate's rich `media` is projected through `_project_cold_media`; any problem holds the
  item with the attachment number and reason before anything is sent. The dashboard item carries only the
  projected list, so the rich local evidence and the dashboard representation stay separate. The post-sanitize
  proof now compares the projection, not the raw evidence.

## Fixtures

- Existing raw and normalized media fixtures now use the actually accepted hosts (`pbs.twimg.com`,
  `video.twimg.com`) instead of the synthetic `https://p/` host, including the mixed raw/normalized rows and the
  delivery fixtures.
- The `no_src` fixture now expects the still-correct photo hold and the new video-poster hold.
- New fixtures cover: a raw `animated_gif` mapped to `gif` with its poster and rich fields retained; a raw video
  with no poster held; a raw photo on a non-media host held; a normalized `animated_gif` mapped to `gif`; a
  normalized gif with no poster still importable; a normalized photo or gif with an `http://` or non-media `src`
  held; a normalized video with a missing or non-media poster held; an unknown media kind held; a non-object
  attachment held; the delivery projection mapping a GIF and holding unusable video/photo entries.
- Language edge fixtures: `en`, `und`, `zxx`, `qme`, `en-US`, `qaa` and a missing language are retained;
  `fr`, `de` and `es` are dropped as `lang`.

## Assumptions

- The accepted media hosts are exactly `scripts/media.py` `ALLOWED_HOSTS`; no other host is projected.
- The cold schema's four-attachment cap and the importer's `MAX_MEDIA` are the same number, so the existing
  over-cap hold is reused (now named by `MEDIA_MAX_ENTRIES`).
- A GIF with a missing or invalid poster is still importable (the importer stores the gif without a poster), so it
  is projected without one and its raw poster remains in the local evidence. Only a video requires a poster.
- `build_cold_item` keeps holding rather than dropping, so an attachment the importer would discard never becomes
  a silently different post.

## Deviations

None. The language filtering, mixed author/URL resolution and size-proof edits already patched in
`state/cold_hunt_helper.py` were preserved; this change touches media only.

## Gate status

- Python parse check (`ast.parse`) on `state/cold_hunt_helper.py`: passed.
- No test run, including the offline `--selfcheck`, per the brief. No claim is made that the selfcheck passes.
- No live action, no X or dashboard call, no secrets, no git, no external write.

## Unresolved risks

- A candidate stored before this change with a media URL outside the two accepted hosts will now be held at
  delivery. That is the intended importer-faithful behavior, but old saved candidate files can need a re-read.
- Raw X media is assumed to carry its poster on `pbs.twimg.com` and its GIF/video file on `video.twimg.com`, as the
  v2 field names (`preview_image_url`, `url`, `variants`) provide. A future X field change would need a new host or
  field check.
- The fixtures were updated by reading only; the offline selfcheck has not been executed.
