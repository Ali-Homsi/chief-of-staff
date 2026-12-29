"""Pure Post Lab v6 intake, confirmed ancestry and original expiry."""

import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from rules.writer.gate_hash import quote_validation


SEEDS = {
    952: ("D166", "vpscos-D166-f3b30de0", "2137693464934650130"),
    953: ("D168", "vpscos-D168-a195c6d1", "2137622862605553706"),
    954: ("D164", "vpscos-D164-49983b35", "2137590565197824050"),
    955: ("D165", "vpscos-D165-5ed84ae2", "2137433073872769300"),
}
_DID = re.compile(r"D[1-9][0-9]*")
_EXT = re.compile(r"vpscos-(D[1-9][0-9]*)-[a-f0-9]{8}")
_STATUS = r"([A-Za-z0-9_]{1,15})/status/([1-9][0-9]{4,24})"
_URL = re.compile(r"https://(?:www\.)?(?:x|twitter)\.com/(?![iI]/)" + _STATUS)
# Alias spellings can reveal a conflicting handle even when they cannot be primary sources.
_ALIAS = re.compile(
    r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/(?!i/)"
    r"([A-Za-z0-9_]{1,15})/status/([0-9]{5,25})(?:[/?#]\S*)?",
    re.I | re.ASCII,
)
_WHY = re.compile(
    r"(Repurpose of|Experiment from|Repackage of|Wave from|Quote of) "
    r"@([A-Za-z0-9_]{1,15}) ([1-9][0-9]{4,24})(?=$|[\s:.,;!?()–—-])",
    re.I | re.ASCII,
)
_UTC_ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)")
_UNIX = datetime(1970, 1, 1, tzinfo=timezone.utc)
_MAX_AGE = timedelta(hours=24)
_IMPORT_KEYS = {"idea_id", "batch_id", "file_sha", "parent_ext_id"}
_CONFLICT = "Conflicting Post Lab v6 ancestry"


def _positive_id(value):
    return type(value) is int and value > 0


def _matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def _sources(d):
    sources = d.get("sources")
    if not isinstance(sources, list) or not all(isinstance(url, str) for url in sources):
        raise ValueError("Invalid Post Lab v6 sources")
    return sources


def _direct_identity(url):
    match = _URL.fullmatch(url) if isinstance(url, str) else None
    return (match[1].lower(), match[2]) if match else None


def _attribution(d):
    why = d.get("why")
    match = _WHY.match(why) if isinstance(why, str) else None
    if not match:
        raise ValueError("Missing or invalid Post Lab v6 original attribution")
    return match[1].lower(), (match[2].lower(), match[3])


def _seed(d):
    if (d.get("pushed") is True and "postlab_v6" not in d and "postlab_import" not in d
            and d.get("replaces_idea_id") is None and d.get("postlab_parent_ext_id") is None):
        for draft_id, ext_id, status_id in SEEDS.values():
            if d.get("id") == draft_id and d.get("accepted_ext_id") == ext_id:
                return status_id
    return None


def _original(d):
    seed_status = _seed(d)
    if seed_status is None:
        return d.get("topic_source")
    _, attributed = _attribution(d)
    if attributed[1] != seed_status:
        raise ValueError("Conflicting Post Lab v6 seed original")
    if "topic_source" in d:
        return d["topic_source"]
    # Older saved seeds may lack the topic_source field. Only attribution can select it.
    originals = {url for url in _sources(d) if _direct_identity(url) == attributed}
    if len(originals) != 1:
        raise ValueError("Missing or ambiguous Post Lab v6 seed original")
    return originals.pop()


def source_identity(d: dict) -> tuple[str, str]:
    """Return the lowercased handle and canonical decimal ID of the attributed original."""
    prefix, attributed = _attribution(d)
    url = _original(d)
    identity = _direct_identity(url)
    sources = _sources(d)
    if identity is None or url not in sources:
        raise ValueError("Missing or invalid Post Lab v6 original link")
    if identity != attributed:
        raise ValueError("Conflicting Post Lab v6 original attribution")
    _, quote_errors = quote_validation(d)
    quote_url = d.get("quote_url")
    quoted = _direct_identity(quote_url)
    if (quote_errors or (quote_url is not None and (quoted is None or quote_url not in sources))
            or (prefix == "quote of" and quoted != identity)):
        raise ValueError("Conflicting Post Lab v6 quote attribution")
    for candidate in sources:
        alias = _ALIAS.fullmatch(candidate.strip())
        if alias is None:
            continue
        handle, status_id = alias[1].lower(), alias[2].lstrip("0")
        if status_id == identity[1] and handle != identity[0]:
            raise ValueError("Conflicting Post Lab v6 original link")
        if quoted is not None and status_id == quoted[1] and handle != quoted[0]:
            raise ValueError("Conflicting Post Lab v6 quote link")
    return identity


def _status_time(status_id):
    return _UNIX + timedelta(milliseconds=(int(status_id) >> 22) + 1288834974657)


def _original_times(d):
    _, status_id = source_identity(d)
    raw = d.get("postlab_published_at")
    if not _matches(_UTC_ISO, raw):
        raise ValueError("Missing or invalid Post Lab v6 original UTC receipt")
    try:
        receipt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        status = _status_time(status_id)
    except (ValueError, OverflowError):
        raise ValueError("Invalid Post Lab v6 original time") from None
    if receipt != status and receipt != status.replace(microsecond=0):
        raise ValueError("Conflicting Post Lab v6 original time")
    return receipt, status


def _names_target(value, idea_id):
    # A malformed form of the same target must fail validation rather than disappear.
    if isinstance(value, str):
        value = value.strip().removeprefix("+")
        return value.lstrip("0") == str(idea_id)
    return value == idea_id


def _claims_target(d, idea_id):
    proof = d.get("postlab_import")
    return (_names_target(d.get("replaces_idea_id"), idea_id)
            or (isinstance(proof, dict) and _names_target(proof.get("idea_id"), idea_id)))


def _confirmation(d, idea_id):
    proof = d.get("postlab_import")
    draft_id, ext_id = d.get("id"), d.get("accepted_ext_id")
    ext = _EXT.fullmatch(ext_id) if isinstance(ext_id, str) else None
    if (d.get("postlab_v6") is not True or d.get("pushed") is not True
            or ext is None or ext[1] != draft_id
            or not isinstance(proof, dict) or proof.keys() != _IMPORT_KEYS
            or not _positive_id(proof["idea_id"]) or proof["idea_id"] != idea_id
            or not _matches(r"vpscos-[0-9]+", proof["batch_id"])
            or not _matches(r"[a-f0-9]{64}", proof["file_sha"])):
        raise ValueError(_CONFLICT)
    parent = proof["parent_ext_id"]
    target = d.get("replaces_idea_id")
    if parent != d.get("postlab_parent_ext_id"):
        raise ValueError(_CONFLICT)
    if parent is None and target is not None:
        raise ValueError(_CONFLICT)
    if parent is not None and (not _matches(_EXT, parent) or not _positive_id(target) or target != idea_id):
        raise ValueError(_CONFLICT)
    _original_times(d)
    return parent


def parent_for(idea_id: int, rows: list[dict]) -> dict | None:
    """Resolve the unique leaf of the confirmed chain for this dashboard card."""
    if not _positive_id(idea_id):
        raise ValueError("Invalid Post Lab v6 target")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Invalid Post Lab v6 saved rows")
    did_counts = Counter(row["id"] for row in rows if isinstance(row.get("id"), str))
    ext_counts = Counter(row["accepted_ext_id"] for row in rows if isinstance(row.get("accepted_ext_id"), str))
    seed = SEEDS.get(idea_id)
    chain = {}
    for row in rows:
        draft_id, ext_id = row.get("id"), row.get("accepted_ext_id")
        if seed and (draft_id == seed[0] or ext_id == seed[1]):
            if _seed(row) != seed[2]:
                raise ValueError(_CONFLICT)
            source_identity(row)
            parent = None
        elif _claims_target(row, idea_id) and _claims_v6_confirmation(row):
            parent = _confirmation(row, idea_id)
        else:
            continue
        if not _matches(_DID, draft_id) or did_counts[draft_id] != 1 or ext_counts[ext_id] != 1:
            raise ValueError(_CONFLICT)
        chain[ext_id] = (parent, row)
    if not chain:
        if seed:
            raise ValueError(_CONFLICT)
        return None
    if seed and seed[1] not in chain:
        raise ValueError(_CONFLICT)

    # A finalized replacement of this card must be in the confirmed chain.
    children = {}
    for row in rows:
        proof = row.get("postlab_import")
        if not isinstance(proof, dict) and row.get("pushed") is not True and row.get("accepted_ext_id") is None:
            continue
        parents = [row.get("postlab_parent_ext_id")]
        if isinstance(proof, dict):
            parents.append(proof.get("parent_ext_id"))
        if _claims_target(row, idea_id) or any(isinstance(parent, str) and parent in chain for parent in parents):
            ext_id = row.get("accepted_ext_id")
            if not isinstance(ext_id, str) or ext_id not in chain or chain[ext_id][1] is not row:
                raise ValueError(_CONFLICT)
    for ext_id, (parent, row) in chain.items():
        if parent in children or (parent is not None and parent not in chain):
            raise ValueError(_CONFLICT)
        children[parent] = ext_id
        if parent is not None:
            predecessor = chain[parent][1]
            old_time = predecessor.get("postlab_published_at") if predecessor.get("postlab_v6") is True else None
            if _original(row) != _original(predecessor) or (
                old_time is not None and row.get("postlab_published_at") != old_time
            ):
                raise ValueError(_CONFLICT)

    current = None
    for _ in chain:
        if current not in children:
            raise ValueError(_CONFLICT)
        current = children[current]
    return chain[current][1]


def _claims_v6_confirmation(d):
    pushed = d.get("pushed")
    finalized = (pushed is not None and pushed is not False) or d.get("accepted_ext_id") is not None
    return "postlab_import" in d or finalized and ("postlab_v6" in d or "postlab_parent_ext_id" in d)


def _target_parent(target, rows):
    if target is None:
        return None
    if _positive_id(target):
        return parent_for(target, rows)
    if any(_names_target(target, known) for known in SEEDS):
        raise ValueError(_CONFLICT)
    for row in rows:
        proof = row.get("postlab_import")
        if isinstance(proof, dict) and _positive_id(proof.get("idea_id")) and _names_target(target, proof["idea_id"]):
            raise ValueError(_CONFLICT)
    return None


def prepare(item: dict, rows: list[dict], *, prior: dict | None = None) -> dict:
    """Validate a proposed unfinalized record and fill its inherited v6 fields."""
    if prior is not None and _seed(prior) is not None:
        raise ValueError("Confirmed Post Lab v6 drafts cannot be edited")
    if "postlab_import" in item:
        raise ValueError("Post Lab v6 import metadata is server-managed")
    if "postlab_v6" in item and item["postlab_v6"] is not True:
        raise ValueError("Invalid Post Lab v6 marker")
    marked = item.get("postlab_v6") is True
    was_marked = prior is not None and prior.get("postlab_v6") is True
    candidate = dict(item)
    target = candidate.get("replaces_idea_id")
    prior_target = prior.get("replaces_idea_id") if prior is not None else None
    if was_marked or (prior_target != target and _target_parent(prior_target, rows) is not None):
        target = candidate.setdefault("replaces_idea_id", prior_target) if prior_target is not None else target
        if prior_target != target:
            raise ValueError(_CONFLICT)
    parent = _target_parent(target, rows)
    if not (marked or was_marked or parent is not None):
        if any(isinstance(key, str) and key.startswith("postlab_") for key in candidate):
            raise ValueError("Post Lab v6 fields require enrollment")
        return candidate
    if (target is not None and parent is None) or prior_target not in (None, target):
        raise ValueError(_CONFLICT)
    if "accepted_ext_id" in candidate or "pushed" in candidate:
        raise ValueError("Post Lab v6 finalization metadata is server-managed")
    candidate["postlab_v6"] = True
    parent_ext = parent["accepted_ext_id"] if parent is not None else None
    if ("postlab_parent_ext_id" in candidate and candidate["postlab_parent_ext_id"] != parent_ext
            or was_marked and prior.get("postlab_parent_ext_id") != parent_ext):
        raise ValueError(_CONFLICT)
    if parent is not None:
        candidate["postlab_parent_ext_id"] = parent_ext
    if was_marked:
        _original_times(prior)
        for field in ("postlab_intent", "postlab_generated", "postlab_history_complete"):
            if field in prior:
                candidate.setdefault(field, prior[field])

    # Validate before retention can turn malformed input into a valid-looking list.
    proposed_history = candidate.get("postlab_generated")
    if candidate.get("postlab_history_complete") is True and not (
        isinstance(proposed_history, list)
        and all(isinstance(text, str) and text.strip() for text in proposed_history)
    ):
        candidate["postlab_history_complete"] = False

    if was_marked:
        old_history = prior.get("postlab_generated", [])
        changed_copy = any(
            field in candidate and candidate[field] != prior.get(field)
            for field in ("text", "hooks_tested")
        )
        history_changed = False
        if changed_copy or ("postlab_generated" in candidate and old_history != proposed_history):
            variants = []
            for history in (old_history, proposed_history):
                if isinstance(history, list):
                    variants.extend(text for text in history if isinstance(text, str) and text.strip())
            if changed_copy:
                variants.append(prior.get("text"))
                old_hooks = prior.get("hooks_tested")
                if isinstance(old_hooks, list):
                    variants.extend(old_hooks)
            candidate["postlab_generated"] = list(dict.fromkeys(
                text for text in variants if isinstance(text, str) and text.strip()
            ))
            history_changed = candidate["postlab_generated"] != old_history
        if changed_copy or history_changed:
            candidate["postlab_history_complete"] = False

    for inherited in (parent, prior if was_marked else None):
        if inherited is None:
            continue
        original = _original(inherited)
        if candidate.setdefault("topic_source", original) != original:
            raise ValueError("Conflicting Post Lab v6 original link")
        stamp = inherited.get("postlab_published_at") if inherited.get("postlab_v6") is True else None
        if stamp is not None and candidate.setdefault("postlab_published_at", stamp) != stamp:
            raise ValueError("Conflicting Post Lab v6 original time")
        new_sources = _sources(candidate) if "sources" in candidate else []
        candidate["sources"] = list(dict.fromkeys([*new_sources, *_sources(inherited)]))
    _original_times(candidate)
    return candidate


def check(d: dict, *, now: datetime) -> None:
    """Refuse future or expired original and quote evidence at the caller's UTC clock."""
    if "postlab_v6" not in d:
        return
    if d["postlab_v6"] is not True:
        raise ValueError("Invalid Post Lab v6 marker")
    if not isinstance(now, datetime) or now.utcoffset() != timedelta(0):
        raise ValueError("Invalid Post Lab v6 UTC clock")
    receipt, status = _original_times(d)
    if max(receipt, status) > now:
        raise ValueError("Post Lab v6 original is in the future")
    if now - min(receipt, status) > _MAX_AGE:
        raise ValueError("Post Lab v6 original is older than 24 hours")
    quoted = _direct_identity(d.get("quote_url"))
    if quoted is not None:
        try:
            quote_time = _status_time(quoted[1])
        except OverflowError:
            raise ValueError("Invalid Post Lab v6 quote time") from None
        if quote_time > now:
            raise ValueError("Post Lab v6 quote is in the future")
        if now - quote_time > _MAX_AGE:
            raise ValueError("Post Lab v6 quote is older than 24 hours")
