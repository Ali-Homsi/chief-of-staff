"""Exact content bindings shared by reviewers, submission and audit."""

from contextlib import contextmanager
import hmac, secrets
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
        if (not isinstance(s, str) or len(s.strip()) < 2 or s not in draft
                or (s != draft if len(draft.split()) < 4 else
                    len(s.strip()) < 12 and len(re.findall(r"\w+", s)) < 2)):
            raise ValueError(stage + " nonverbatim evidence")

    if stage == "C":
        quote(review["weakest_phrase"])
    reasons = set()
    for name in CHECKS[stage]:
        c = checks[name]
        if set(c) != {"status", "reason", "evidence"}:
            raise ValueError(stage + " malformed check")
        quote(c["evidence"])
        if (not isinstance(c["reason"], str) or len(set(re.findall(r"\w+", c["reason"].lower()))) < 5
                or re.fullmatch(r"(?i)(?:(?:this|the|all|it|check|checks|draft|reply|looks|good|passes?|"
                                r"passed|meets|requirements|criteria|is|fine|no|issues|are|found|here|"
                                r"as|expected|everything|satisfied|valid|ok)\b[ .,!]*)+", c["reason"].strip())):
            raise ValueError("missing reason")
        reason = " ".join(c["reason"].casefold().split())
        if reason in reasons:
            raise ValueError(stage + " repeated explanation")
        reasons.add(reason)
        if c["status"] != "PASS":
            raise ValueError(name + " " + c["reason"])


@contextmanager
def directory(path, create=False):
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    fd = os.open("/", flags)
    try:
        for part in Path(path).absolute().parts[1:]:
            if part == "..":
                raise ValueError("unsafe parent")
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def opened(path, append=False):
    path = Path(path)
    flags = os.O_CREAT | os.O_APPEND | os.O_WRONLY if append else os.O_RDONLY
    with directory(path.parent) as parent:
        fd = os.open(path.name, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=parent)
        with os.fdopen(fd, "ab" if append else "rb", buffering=0) as f:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                raise ValueError("unsafe file")
            yield f


def write(path, obj):
    with directory(path.parent, create=True) as parent:
        tmp = "." + secrets.token_hex(16)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        fd = os.open(tmp, flags, 0o600, dir_fd=parent)
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(obj, f, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path.name, src_dir_fd=parent, dst_dir_fd=parent)
            os.fsync(parent)
        finally:
            try:
                os.unlink(tmp, dir_fd=parent)
            except FileNotFoundError:
                pass


def read(path):
    with opened(path) as f:
        return json.load(f)


def _mac(domain, obj):
    path = os.environ.get("REPLY_GATE_KEY_FILE")
    if path is None:
        return None
    if not Path(path).is_absolute():
        raise ValueError("absolute signing key path required")
    with opened(path) as f:
        st = os.fstat(f.fileno())
        if st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) not in (0o400, 0o600):
            raise ValueError("unsafe signing key permissions")
        key = f.read(4097)
    if not 32 <= len(key) <= 4096:
        raise ValueError("invalid signing key length")
    return hmac.digest(key, (domain + ":" + digest(obj)).encode(), "sha256").hex()


def signed(domain, obj):
    mac = _mac(domain, obj)
    return dict(obj, hmac=mac) if mac else obj


def authenticate(domain, obj):
    body = dict(obj)
    supplied = body.pop("hmac", None)
    expected = _mac(domain, body)
    if expected is None:
        if "hmac" in obj:
            raise ValueError("signing key required")
    elif not isinstance(supplied, str) or not hmac.compare_digest(supplied, expected):
        raise ValueError("authentication failed")
    return body


def verify(folder, item):
    receipt = read(Path(folder) / (reply_hash(item) + ".json"))
    check_receipt(receipt, item, time.time())
    return receipt


def check_receipt(receipt, item, at):
    h = reply_hash(item)
    r = authenticate("receipt", receipt)
    if set(r) != {"at", "reply_hash", "model", "A", "B", "C"}:
        raise ValueError("invalid receipt fields")
    if r["reply_hash"] != h or r["model"] != MODEL or r["A"] != "PASS":
        raise ValueError("invalid certification")
    if not 0 <= at - r["at"] <= 86400:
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
        except (ValueError, OSError):
            pass
        else:
            raise AssertionError
    print("hash PASS")
