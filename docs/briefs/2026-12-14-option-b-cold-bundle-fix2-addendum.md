# Final checks after the current helper edit

The independent review of the frozen round 2 diff confirmed the existing fix2 scope. Before compiling and generating a fresh diff, check the following in state/cold_hunt_helper.py.

1. If sanitize removes or changes the normalized draft body, hold the item before submission. A control character inside an otherwise nonempty draft must never produce a card without its reply.
2. A positive parent with a direct sample and found zero has inconsistent evidence. Reject malformed or understated declared counts, a contradictory replies_on_post and invalid unread flags. Keep the legitimate case of found larger than the sample size, since found is measured before sampling. Retain the previous raw page behavior where a valid direct sample has no explicit count.
3. Ensure malformed non-null quoted, card and media values produce holds. Bundle error messages must not recommend bypass flags or an incompatible legacy tone file.
4. Cover the two new cases in offline selfchecks. No live operations or selfcheck runs. Compile all three Python files and review the same fresh full diff twice independently.
