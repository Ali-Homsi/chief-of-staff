# Task A report

Implemented task A in `rules/writer/gate_hash.py`.

- Added an exact `d.get('hook') == 'direct'` branch in `template(d)` after the `quote(d)` exemption and before the Ryan lookup, returning the nonempty string `"direct"`.
- No trimming, case folding, prefix handling or coercion added.
- Ryan lookup, bans, missing-template exception, quote validation, `FIELDS`, `CHECKS`, hashing, signatures, validators and receipts left unchanged.

No tests, builds or selfchecks run. No deviations from the brief. No em or en dashes.
