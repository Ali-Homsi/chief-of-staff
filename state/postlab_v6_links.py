"""Private link projections for confirmed Post Lab revisions."""

import json
import logging
import os
from pathlib import Path
import re
import stat
from urllib.parse import unquote


_REVISION = re.compile(r"vpscos-(D[1-9][0-9]{0,5})-[a-f0-9]{8}")
_STATUS = re.compile(
    r"(?i:https://(?:(?:www|mobile)\.)?(?:x\.com|twitter\.com))"
    r"/([A-Za-z0-9_]{1,15})/status/([1-9][0-9]{4,24})"
)
_ATTRIBUTION = re.compile(
    r"\s*(?:Repurpose of|Experiment from|Repackage of|Wave from|Quote of)"
    r"\s+@([A-Za-z0-9_]{1,15})\s+([1-9][0-9]{4,24})(?![0-9])",
    re.IGNORECASE | re.ASCII,
)
_SEEDS = {
    952: ("vpscos-D166-f3b30de0", "2137693464934650130"),
    953: ("vpscos-D168-a195c6d1", "2137622862605553706"),
    954: ("vpscos-D164-49983b35", "2137590565197824050"),
    955: ("vpscos-D165-5ed84ae2", "2137433073872769300"),
}
_PAPER = "http://eegilbert.org/papers/chi14.faces.bakhshi.pdf"
_HTTPS = re.compile(r"https://([A-Za-z0-9.-]+)(/[A-Za-z0-9._~!$&'()*+,;=:@%/-]*)?")
_DNS = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{1,63}")
_BLOCKED_HOST = re.compile(
    r"(?:^|\.)(?:localhost|local|internal|home|home\.arpa|lan|invalid|test|example|onion|ts\.net"
    r"|x\.com|twitter\.com|t\.co|twimg\.com|twitter\.inc)$"
)
_AUTH = re.compile(
    r"(?:^|[/;,&])(?:authorization|auth(?:entication)?|access[-_]?token|token|signature"
    r"|sig|credential|password|secret|api[-_]?key|x-amz-[\w-]+|x-goog-[\w-]+)[=:/]",
    re.IGNORECASE | re.ASCII,
)
_MAX_BYTES = 262144


def _support_link(value):
    if not isinstance(value, str) or len(value) > 4096:
        return None
    status = _STATUS.fullmatch(value)
    if status:
        handle, status_id = status.groups()
        return f"https://x.com/{handle}/status/{status_id}", status_id
    if value == _PAPER:
        return value, value
    match = _HTTPS.fullmatch(value)
    if not match:
        return None
    host = match[1].lower()
    if len(host) > 253 or not _DNS.fullmatch(host) or _BLOCKED_HOST.search(host):
        return None
    path = match[2] or "/"
    if any(segment in (".", "..") for segment in path.split("/")):
        return None
    if re.search(r"%(?![0-9a-f]{2})", path, re.IGNORECASE):
        return None
    decoded = unquote(path)
    if any(not re.fullmatch(r"[A-Za-z0-9_~-]", chr(int(code, 16)))
           for code in re.findall(r"%([0-9a-f]{2})", path, re.IGNORECASE)):
        return None
    if _AUTH.search(decoded):
        return None
    return f"https://{host}{path}", f"https://{host}{decoded}"


def _encode(value):
    data = json.dumps(value, separators=(",", ":")).encode("utf-8")
    if len(data) > _MAX_BYTES:
        raise ValueError("Post Lab link manifest exceeds size limit")
    return data


def manifest(d: dict, idea_id: int) -> dict:
    """Project a saved row whose membership and ancestry the caller resolved."""
    ext = d.get("accepted_ext_id")
    revision = _REVISION.fullmatch(ext) if isinstance(ext, str) else None
    if (type(idea_id) is not int or not 0 < idea_id < 2**53 or not revision
            or d.get("id") != revision[1] or d.get("pushed") is not True):
        raise ValueError("Invalid Post Lab link registration")
    seed = _SEEDS.get(idea_id)
    legacy_seed = "postlab_v6" not in d and seed is not None and ext == seed[0]
    if legacy_seed:
        if "postlab_import" in d:
            raise ValueError("Invalid Post Lab link registration")
    else:
        proof = d.get("postlab_import")
        if (d.get("postlab_v6") is not True or not isinstance(proof, dict)
                or set(proof) != {"idea_id", "batch_id", "file_sha", "parent_ext_id"}
                or type(proof["idea_id"]) is not int or proof["idea_id"] != idea_id
                or not isinstance(proof["batch_id"], str)
                or not re.fullmatch(r"vpscos-[0-9]+", proof["batch_id"])
                or not isinstance(proof["file_sha"], str)
                or not re.fullmatch(r"[a-f0-9]{64}", proof["file_sha"])
                or proof["parent_ext_id"] != d.get("postlab_parent_ext_id")
                or (proof["parent_ext_id"] is not None
                    and (not isinstance(proof["parent_ext_id"], str)
                         or not _REVISION.fullmatch(proof["parent_ext_id"])
                         or proof["parent_ext_id"] == ext))):
            raise ValueError("Invalid Post Lab link registration")

    sources = d.get("sources")
    why = d.get("why")
    origin = _ATTRIBUTION.match(why) if isinstance(why, str) else None
    if not isinstance(sources, list) or not origin or (legacy_seed and origin[2] != seed[1]):
        raise ValueError("Invalid Post Lab link original")
    topic = d.get("topic_source")
    candidates = sources if legacy_seed and "topic_source" not in d else [topic]
    for candidate in candidates:
        status = _STATUS.fullmatch(candidate) if isinstance(candidate, str) else None
        if status and status[2] == origin[2] and status[1].lower() == origin[1].lower():
            if candidate in sources:
                original = f"https://x.com/{status[1]}/status/{status[2]}"
                break
    else:
        raise ValueError("Invalid Post Lab link original")

    seen = {origin[2]}
    support = []
    skipped = False
    for value in sources:
        link = _support_link(value)
        if link is None:
            skipped = True
            continue
        url, key = link
        if key not in seen:
            seen.add(key)
            support.append(url)
    if skipped:
        logging.getLogger(__name__).warning("Skipped unsafe Post Lab supporting links for %s", revision[1])
    result = dict(schema="postlab.links.v1", idea_id=idea_id, ext_id=ext,
                  original=original, support=support)
    _encode(result)
    return result


def _open_link_dir(root):
    # Walk from the filesystem root with directory descriptors, as for gate receipts.
    path = root.absolute() / "state" / "postlab-v6-links"
    if ".." in path.parts:
        raise ValueError("Invalid Post Lab link directory")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:-1]:
            next_fd = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        try:
            os.mkdir(path.name, 0o700, dir_fd=fd)
        except FileExistsError:
            pass
        directory = os.open(path.name, flags, dir_fd=fd)
        try:
            info = os.fstat(directory)
            if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
                raise OSError("Untrusted Post Lab link directory")
        except BaseException:
            os.close(directory)
            raise
        return directory
    finally:
        os.close(fd)


def write_manifest(root: Path, d: dict, idea_id: int) -> None:
    """Atomically publish a private sidecar under the confirmed external ID."""
    value = manifest(d, idea_id)
    data = _encode(value)
    name = value["ext_id"] + ".json"
    temporary = f".{name}.{os.urandom(8).hex()}.tmp"
    directory = _open_link_dir(root)
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                existing = os.lstat(name, dir_fd=directory)
            except FileNotFoundError:
                existing = None
            if existing is not None and not stat.S_ISREG(existing.st_mode):
                raise OSError("Untrusted Post Lab link file")
            os.replace(temporary, name, src_dir_fd=directory, dst_dir_fd=directory)
        finally:
            try:
                os.unlink(temporary, dir_fd=directory)
            except FileNotFoundError:
                pass
    finally:
        os.close(directory)
