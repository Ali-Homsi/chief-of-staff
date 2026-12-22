# Cold replies v3

## Learning and retrieval

Sync from Nov 10 using the local read-only export, manual bundles, saved snapshots
and redraft history. Increase the in-memory export cap when necessary. Compare all
known versions. The exporter only supplies the latest draft. Leave approvals and
uncertain authorship out of voice retrieval. Keep cardless rows with their source
confidence. Subtract contiguous matches and review stitched insights separately.
A blank redraft rejects the thought on that card. It creates no global preference.

**Dec 22, dashboard cold redrafts.** A missing, empty or whitespace-only note
rejects the current point and every earlier version on the same cold card.
Check copied wording first. Have a separate reader compare the proposed
point with each rejection, then require the existing reply gates and a final
check of the card. The worker has one retry to find a different point. Keep
the current draft if the evidence is missing, review fails or the card changes.
Written directions and other routes keep their existing behavior. See the
[worker brief](../briefs/2026-12-22-cold-blank-redraft.md).

**Dec 22, published reply outcomes.** After unpacking each requested cold hunt
and before slicing the candidates, run the usual
`python3 -B state/reply_learn.py sync --backfill-since 2026-11-10` once.
The same local pass refreshes the private `state/reply-outcomes.json` report
from saved receipts. It adds no requests. The [observation brief](../briefs/2026-12-22-reply-outcomes.md)
defines which replies qualify and how to count them.

The observation period covers replies published from Dec 22, 2026 at 16:00
to Jan 5, 2027 at 16:00 Damascus, excluding the end instant. Keep older
replies and deliberately selected checks separate. Compare impressions,
likes, reposts, saves, quotes and replies at similar ages. Count each reply
once per age band and once overall. Show missing coverage and unknown metrics.
Review only verified human contributions with parent context by topic and
intent. Unchanged approvals and uncertain contributions get counts only.

Follower conversion remains the goal. The current connection lacks attributed
follows, profile visits and the event times and actor IDs needed to match likes
with follows in either order. Leave these fields unknown.
Review coverage and the public evidence with Ali after the observation period.
No automatic change to voice, ranking, search allocation or draft selection.

Read the source before promoting a stance. Key stance-reviews.json by the digest of
the array containing ID, text and ordered topics. Record source, status, claim and
position. Changes require fresh review. For a common reviewed claim, a later position
supersedes the earlier one. Opposite positions also create a contradiction edge.

Storage has no cap. The router, voice, intent leaf, separators and serialized retrieval
result together have a budget of 2,500 tokens and a ceiling of 7,500 UTF-8 bytes.
Check exact token counts on the evaluation corpus. The raw parent, thread, media
and model framing are separate. Pack matching rules, active stances, up to two
ranked eligible facts and global rules before up to three voice samples.
Never truncate inside a fact.

## Evidence and gate order

Run the replies step even for all-zero waves. Search captures empty threads only
from observed zeros. Bundle samples carry the bundle ID and fetch time. Each snapshot
binds parent ID, text, author, quote, count, source, timestamp and direct reply IDs
and text. Refresh after 12 hours. Record a hand read with the following command.

```sh
python3 -B state/cold_hunt_helper.py tone-read ID "direction in words" --replies COUNT --evidence FILE
```

Supply a positive count and a JSON file with candidate, reader and replies. Each
direct reply needs a unique numeric string ID, text and a true direct flag.
The sample count cannot exceed the reported total. Record the reader and a descriptive direction separately. Treat manual reads as operator testimony.
Restrict capture to the trusted reader. A digest alone cannot authenticate a source.

Use the router, voice, one intent and the candidate pack. Check eligibility, context
and duplicates including manual replies. Explore three distinct thoughts. Gate A
checks the batch. B checks fit and facts. C sees the parent, draft and any rhythm
warning. A dry run cannot issue receipts. A failure revokes the same hash until
a new pass. Audit both current status and the latest event at import. A later pass
cannot clear an earlier violation. Append order breaks timestamp ties. The dashboard
blank cold route has the two-attempt limit above. Elsewhere this plan allows three
attempts with prior findings and fresh certification. A hold never submits.

## Deployment boundary

The patch covers grok_drop, grok_import, grok_export and cos_redraft. Apply together
only after review. Local cold submissions require certification at drop and import.
Both intake and import check the target kind for every redraft, including SSH.
Intake fails closed if the target lookup is unavailable. The importer records
the hash, ingress and precise insertion time in cold_provenance in the draft
transaction. Keep steering separate.
Run state/reply_gate_audit.py after rollout to check every cold draft version in the
last day by draft ID. Pre-migration drafts with missing provenance are flagged.
Bot names never grant privileges.

Reserve a dedicated Unix account named grok-ssh for the cold SSH key only.
Use a root-controlled authorized keys file with this forced command prefix.

```text
restrict,command="/usr/bin/python3 -I /home/xcreation/Repos/x-creation/scripts/grok_drop.py --forced"
```

Append the authorized public key in server configuration. Disable shell access
outside that forced command, other authentication methods, environment forwarding
and user startup files. Keep the executable and its parents protected. The client
requests drop. Give this UID access to the shared inbox via a dedicated setgid group
and sticky directory owned by the importer. SSH files use mode 0640 so the importer
can read them. The sweep imports pending SSH files. It checks ownership and mode
on the same descriptor used to read the bytes. Do not share that UID with local
agents. Leave other keys and local callers on their normal path.

For authenticated operation set REPLY_GATE_KEY_FILE in the trusted service environment
to an absolute path in a protected directory. Use a single-link regular file owned by
the effective signing UID, mode 0400 or 0600, with at least 32 random bytes. Signing
covers tone snapshots, receipts and audit events including their context seals.
Configure the same protected environment for capture, certification, verification,
import and audit. Missing or invalid signatures fail when signing is configured.
Regenerate evidence and certificates at cutover. Retain prior logs separately.

HMAC verifiers can also sign. Run these operations behind a dedicated service identity
separate from the agent and SSH account. Keep the code, graph, model executable,
environment, keys, database, audit log and receipt directories outside agent write
access. Expose only fixed operations with controlled paths. Never let a requester
supply an executable, interpreter environment, key selection or a signing primitive.
A same-UID agent can read a shared key, replace Python code or rewrite history.
Unsigned mode detects inconsistency only. Protect the log against truncation with
separate append-only storage if rollback resistance is required. No host configuration
or live deployment is part of this change.
