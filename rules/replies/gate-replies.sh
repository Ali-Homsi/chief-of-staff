#!/usr/bin/env bash
# Reply gate (COS-83 parity, Dec 7, 2026): every own-reply or cold-reply batch must pass all three before it is shown or pushed.
#   gate-replies.sh DRAFTS.json [CANDIDATES.json]
# 1) reply-bot/lint-drafts.py (I'd advice, AI slop frames)  2) reply-bot/fact-check-drafts.py (numbers-bank facts only)
# 3) replies/lint-replies.py (Stanley copywriting bible via writer/copybible.py: 12 AI tells, versions_n>=5, pick_why; 6 reply types, tone note, Copy Humanizer pack / learned preferences, stiff-opener check, no em dash, no hashtag, length)
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
rc=0
python3 "$R/reply-bot/lint-drafts.py" "$1" || rc=1
if [ -n "${2:-}" ]; then python3 "$R/reply-bot/fact-check-drafts.py" "$1" --candidates "$2" || rc=1
else python3 "$R/reply-bot/fact-check-drafts.py" "$1" || rc=1; fi
python3 "$R/replies/lint-replies.py" "$1" || rc=1
[ $rc -eq 0 ] && echo "reply gate: PASS" || echo "reply gate: FAIL"
exit $rc
