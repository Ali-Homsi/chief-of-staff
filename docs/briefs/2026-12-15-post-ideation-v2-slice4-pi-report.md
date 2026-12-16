# Slice 4 Cleanup Fixer report (2026-12-15)

File: `/home/xcreation/cos-agent/state/sheet_renderer.py`

## Delivered
Fixed all listed token glitch lines with targeted line edits:
- Line 662: set literal -> `{"mascot"}`
- Line 872: `width="5.8..."` -> `width="5.8"`
- Line 942: malformed closing tag -> `"</g>"`
- Line 1100: malformed div tag -> `'<div class="sheet-footer">'`
- Line 1194: `MIN..._MIN` -> `MIN_SHEET_HEIGHT`
- Line 1225: malformed PNG header check -> `if data[8:12] != b"\x00\x00\x00\x0d" or data[12:16] != b"IHDR":`
- Line 1281: exception raise -> `raise OutputError(...)`
- Line 1327: stray variable -> `out = None`
- Line 1334: function call -> `_check_output_paths(out, html_out, meta_out)`
- Line 1338: message -> `f"cannot create output directory: {out.parent}"`
- Line 1354: message -> `"google-chrome did not write a screenshot PNG"`
- Line 1867: label -> `"alt nonblank"`

Also fixed adjacent ASCII token glitches that broke compilation:
- Line 1266: `specolone_path` -> `spec_path`
- Line 1276: `mustermo not be` -> `must not be`
- Line 1278: output exception name -> `raise OutputError`
- Line 1329: `html_outJunge` -> `html_out`
- Line 1342: measurement call arg -> `markup`
- Line 1346: `_ Lump chrome_argv` -> `_chrome_argv`
- Line 1349: `--screenshot=` arg -> `temp_png.resolve()`

Verification: `python3 -m py_compile state/sheet_renderer.py` exits 0. Scan found zero non-ASCII characters other than the intentional middle dot (25 occurrences) and zero em/en dashes.

## Deviations
Seven extra ASCII glitch lines beyond the original 12 were fixed because they broke parsing (lines 1266, 1276, 1278, 1329, 1342, 1346, 1349). The "alt nonblank" fix landed on line 1867 because the file's actual line numbering differs from the brief by a few lines; verified by content.

## Unrun checks
- Did not run `--selfcheck`
- Did not run Playwright/Chrome renders or any tests
