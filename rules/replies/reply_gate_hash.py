"""Exact content bindings shared by reviewers, submission and audit."""

import hashlib, json, os, re, stat, time
from pathlib import Path

MODEL = "commandcode/deepseek/deepseek-v4.1-flash"
CHECKS = {
    "B": "WHO_IS_SPEAKING CONVERSATIONAL_FIT NON_GENERIC_SPECIFIC NO_FORCED_FLEX_OR_LECTURE VOICE_AND_CORRECTIONS FACTS_AND_PUBLIC_SAFE".split(),
    "C": "HUMAN_NOT_AI NATURAL_LENGTH_AND_FLOW WORTH_READING".split(),
}
FIELDS = "tweet_id draft intent graph_pack_hash tone_proof_hash facts".split()


def digest(obj):
    return hashlib.sha256(
        json.dumps(
            obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode()
    ).hexdigest()


def reply_hash(item):
    data = {k: item[k] for k in FIELDS}
    if not all(isinstance(data[k], str) and data[k].strip() for k in FIELDS[:-1]):
        raise ValueError("missing binding")
    if not re.fullmatch(r"\d+", data["tweet_id"]) or not all(
        re.fullmatch("[a-f0-9]{64}", data[k]) for k in FIELDS[3:5]
    ):
        raise ValueError("invalid binding")
    if not isinstance(data["facts"], list) or not all(re.fullmatch(r"F\d+", s) for s in data["facts"]):
        raise ValueError("invalid facts")
    return digest(data)


def validate(stage, review, draft):
    if not isinstance(review, dict) or set(review) - {"checks", "weakest_phrase"}:
        raise ValueError(stage + " unexpected review fields")
    checks = review["checks"]
    if set(checks) != set(CHECKS[stage]):
        raise ValueError(stage + " check set mismatch")

    def quote(s):
        if not isinstance(s, str) or not s.strip() or s not in draft:
            raise ValueError(stage + " nonverbatim evidence")

    if stage == "C":
        quote(review["weakest_phrase"])
    for name in CHECKS[stage]:
        c = checks[name]
        if set(c) != {"status", "reason", "evidence"}:
            raise ValueError(stage + " malformed check")
        quote(c["evidence"])
        if not isinstance(c["reason"], str) or not c["reason"].strip():
            raise ValueError("missing reason")
        if c["status"] != "PASS":
            raise ValueError(name + " " + c["reason"])


def read(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in [path, *path.parents]) or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("unsafe receipt")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW)) as f:
        return json.load(f)


def verify(folder, item):
    h = reply_hash(item)
    r = read(Path(folder) / (h + ".json"))
    if set(r) != {"at", "reply_hash", "model", "A", "B", "C"}:
        raise ValueError("invalid receipt fields")
    if r["reply_hash"] != h or r["model"] != MODEL or r["A"] != "PASS":
        raise ValueError("invalid certification")
    if not 0 <= time.time() - r["at"] <= 86400:
        raise ValueError("stale certification")
    for stage in CHECKS:
        validate(stage, r[stage], item["draft"])
    return r


if __name__ == "__main__":
    import sys, tempfile

    if sys.argv[1:] != ["--selfcheck"]:
        raise SystemExit(2)
    item = dict(
        tweet_id="12345",
        draft="hello",
        intent="test",
        facts=[],
        graph_pack_hash=digest(1),
        tone_proof_hash=digest(2),
    )
    h = reply_hash(item)
    for k in FIELDS:
        assert digest({**item, k: None}) != h
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / (h + ".json")
        path.symlink_to(__file__)
        try:
            verify(tmp, item)
        except ValueError:
            pass
        else:
            raise AssertionError
    print("hash PASS")
