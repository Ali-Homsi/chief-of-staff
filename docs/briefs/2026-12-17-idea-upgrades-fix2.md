# Dec 17 | Snapshot selection regression

Only state/idea_learn_helper.py. Original implementation constraints remain. The offline selfcheck at line 3028 failed with 125 vs expected 150. In _collect_early_rows the comparison on distance is backwards. Select minimum distance to 2 hours and prefer later taken and index on ties. Do not edit the existing expected values. Also keep the generated winning basis legible on disk (clean_swipe_text strips the greater sign in >=, use safe words in persisted lines). Add one disk assertion for the readable basis. No other changes.
