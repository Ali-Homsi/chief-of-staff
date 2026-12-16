# T8 report: `rules/cold-reply-search.md` (docs only)

File: `/home/xcreation/cos-agent/rules/cold-reply-search.md` (200 lines, unchanged total; three in-place replacements)

## Edit 1: section 7 first paragraph, line 97

Replaced `Allowed X path: only ... (burners HazelChase3s and CarlSteven1e through `xread.py`).` with the two-lane sentence:

> Allowed X path: only `python3 ~/cos-agent/cosctl.py x ...`. Monid (`monidread.py`) is the primary lane; the burners (HazelChase3s and CarlSteven1e through `xread.py`) are the fallback. `--source monid|burners|auto` picks the lane per call (default `auto`: Monid first, burners only on a Monid failure before it produces a run, announced and tagged `source: burners-fallback`), and both lanes write one shared nonce-bound handoff to `state/last-xread.json`.

All command names kept verbatim: `x search <query>`, `x profile <handle>`, `x posts <handle>`, `x tweet <id>`, `x status`.

## Edit 2: section 7 burner budget paragraph, line 99

Inserted after the burner reserve sentence:

> Monid budget, alongside it: 60 reads per rolling hour and 240 per rolling 24 hours, with a $0.10 balance floor (`COS_MONID_MIN_BALANCE`), about $0.00039 per search and $0.00012 per tweet or profile. The 12-per-10-minutes pacing applies to the burner lane only.

Existing burner budget sentence left intact.

## Edit 3: section 14.1 item 1, line 181

Appended to item 1:

> Monid is not paced (no browser to serialise); its limit is the hourly cap and the balance floor, and `x status` shows both.

## Not touched

- Section 13.5 unchanged.
- Gates, section 14.2 cadence, and the Stanley copywriting bible section unchanged.
- No other file edited. No commands run. No git.
