# T4 report: AGENTS.md (Monid primary, burners fallback)

## What changed

File edited: `AGENTS.md` only.

1. Replaced only the second bullet of `## Hard rules (never break)`, the one that began
   "- X READS GO THROUGH BURNERS ONLY ... No fallback." It now reads exactly as the brief's section 10 T4
   blockquote, with the file's existing two-space continuation indentation:
   `- X READS GO THROUGH MONID FIRST, BURNERS AS FALLBACK, via python3 ~/cos-agent/cosctl.py x ...`
   covering `--source monid|burners|auto` (default `auto`), Monid as paid primary via `monidread.py` on the
   `anyapi`/`sft` lanes only (never `scrapecreators`), burners (HazelChase3s, CarlSteven1e through `xread.py`
   with `X_TRANSPORT=burners` forced) answering only on Monid transport failure, every fallback announced and
   tagged `source: burners-fallback`, the unchanged bans, the both-lanes-down stop, and the 0-row rule.
2. Appended one sentence as a continuation of the "- Burner budget:" bullet, after
   "...only risk the reserve.": "Monid has its own budget: 60 reads per rolling hour, 240 per rolling 24 hours,
   and a $0.10 balance floor (`COS_MONID_MIN_BALANCE`); both are shown by `x status`."

Nothing else was reworded. No other file was edited. No commands were run.

## Confirmations (after the edit)

- "- IMPLEMENTATION WORK FOLLOWS `~/Repos/agent-rules`" bullet: present (1 match).
- "NO X WRITES AT ALL": present (1 match), untouched.
- "Burner budget:": present (1 match), original sentences kept plus the new Monid budget sentence.
