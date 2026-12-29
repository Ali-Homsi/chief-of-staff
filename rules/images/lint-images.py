#!/usr/bin/env python3
"""Image gate (COS-83, Dec 7, 2026). Run before any image-needed card is pushed.

Usage: lint-images.py DRAFTS.json [--min-side 600]
       lint-images.py --selfcheck

Item fields: format, text, image_path or media, image_text or alt, source_line (optional if already in image_text),
how_cooked: {axes, points, quadrants, cooked_arrow, joke_footer} when the card is how-cooked.

Checks: image file exists; width and height can be read (PNG, JPEG, WebP) and each side is at least --min-side;
image_text or alt is present; when numbers appear on the image, a source line (file+commit or URL) is present;
how-cooked cards include the 2D spec fields (two named axes, about 48 points, four quadrants, Cooked arrow, joke footer).
Exit 0 clean, 1 FAIL, 2 usage.
"""
import json, re, struct, sys, tempfile, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE_FMT = re.compile(r"image|graphic|carousel|chart|card|visual|how-cooked", re.I)
COOKED = re.compile(r"how cooked (is|are) your\b", re.I)
NUM = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?(?:[kKmM%x]|h\b)?(?!\w)")
SOURCE = re.compile(
    r"https?://|github\.com/|\bparam\.rs\b|\bcommit\b|\b[0-9a-f]{7,40}\b|\.rs\b|\.md\b|\bxai-org\b",
    re.I,
)
SMALL = {str(i) for i in range(11)}


def image_needed(it):
    fmt = str(it.get("format") or "")
    text = it.get("text") or it.get("draft") or ""
    return bool(
        IMAGE_FMT.search(fmt)
        or COOKED.search(text)
        or it.get("image_path")
        or it.get("media")
        or it.get("how_cooked")
    )


def png_dims(data):
    if len(data) < 24 or data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR":
        return None
    return struct.unpack(">II", data[16:24])


def jpeg_dims(data):
    if data[:2] != b"\xff\xd8":
        return None
    i, n = 2, len(data)
    while i + 8 < n:
        if data[i] != 0xFF:
            return None
        # Skip fill bytes and leave i at the marker's final 0xFF prefix.
        while i + 1 < n and data[i + 1] == 0xFF:
            i += 1
        if i + 8 >= n:
            return None
        marker, length = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker in (0x00, 0xD9, 0xDA) or length < 2 or i + 2 + length > n:
            return None
        if marker in (0xC0, 0xC1, 0xC2):
            if length < 8:
                return None
            component_count = data[i + 9]
            # The length includes eight fixed bytes and three bytes per component.
            if component_count == 0 or length != 8 + 3 * component_count:
                return None
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + length
    return None


def webp_dims(data):
    if len(data) < 20 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    riff_size = int.from_bytes(data[4:8], "little")
    kind = data[12:16]
    chunk_size = int.from_bytes(data[16:20], "little")
    # The RIFF size covers the WEBP tag, the chunk header, and the padded payload.
    if riff_size < 12 + chunk_size + (chunk_size & 1) or riff_size % 2:
        return None
    if (
        kind == b"VP8 "
        and chunk_size >= 10
        and len(data) >= 30
        and not (data[20] & 1)  # Only keyframes have dimension fields.
        and data[23:26] == b"\x9d\x01\x2a"
    ):
        w, h = struct.unpack("<HH", data[26:30])
        w, h = w & 0x3FFF, h & 0x3FFF
        return (w, h) if w and h else None
    if kind == b"VP8L" and chunk_size >= 5 and len(data) >= 25 and data[20] == 0x2F:
        bits = struct.unpack("<I", data[21:25])[0]
        # Bit 28 is the alpha flag. Bits 29 to 31 store the version.
        if bits >> 29:
            return None
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8X" and chunk_size == 10 and len(data) >= 30:
        w = 1 + int.from_bytes(data[24:27], "little")
        h = 1 + int.from_bytes(data[27:30], "little")
        if w * h > 0xFFFFFFFF:
            return None
        return w, h
    return None


def dims_of(path):
    with Path(path).open("rb") as image:
        header = image.read(30)
        if header.startswith(b"\xff\xd8"):
            image.seek(0)
            return jpeg_dims(image.read())
    return png_dims(header) or webp_dims(header)


def write_png(path, w, h, rgb=(240, 240, 240)):
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    Path(path).write_bytes(data)


def check(it, min_side=600):
    fails = []
    text = it.get("text") or it.get("draft") or ""
    img_text = it.get("image_text") or it.get("alt") or ""
    src_line = it.get("source_line") or ""
    path = it.get("image_path") or it.get("media")
    if isinstance(path, str):
        path = str(Path(path).expanduser())
    if not path or not Path(path).is_file():
        fails.append("image file missing or not found (image-first: hold, do not push)")
    else:
        try:
            d = dims_of(path)
        except OSError as exc:
            d = None
            fails.append(f"image unreadable: {exc}")
        if not d:
            fails.append("could not read image dimensions (need a PNG, JPEG or WebP)")
        else:
            w, h = d
            if min(w, h) < min_side:
                fails.append(f"image too small ({w}x{h}, min side {min_side})")
    if not img_text.strip():
        fails.append("image_text or alt missing")
    nums = [m.group(0) for m in NUM.finditer(img_text) if m.group(0).rstrip("x%h").lstrip("+-") not in SMALL]
    combined_src = img_text + "\n" + src_line
    if nums and not SOURCE.search(combined_src):
        fails.append(f"numbers on the image need a source line (file+commit or URL); found {nums[:4]}")
    cooked = COOKED.search(text) or COOKED.search(img_text) or "how-cooked" in str(it.get("format") or "").lower() or it.get("how_cooked")
    if cooked:
        hc = it.get("how_cooked") if isinstance(it.get("how_cooked"), dict) else {}
        axes = hc.get("axes") or []
        if not (isinstance(axes, (list, tuple)) and len(axes) == 2 and all(str(a).strip() for a in axes)):
            fails.append("how-cooked 2D spec: how_cooked.axes must be two named axes")
        pts = hc.get("points")
        try:
            pts = int(pts)
        except (TypeError, ValueError):
            pts = 0
        if pts < 40:
            fails.append("how-cooked 2D spec: how_cooked.points must be about 48 (min 40)")
        q = hc.get("quadrants")
        try:
            q = int(q)
        except (TypeError, ValueError):
            q = 0
        if q != 4:
            fails.append("how-cooked 2D spec: how_cooked.quadrants must be 4")
        if not hc.get("cooked_arrow"):
            fails.append("how-cooked 2D spec: how_cooked.cooked_arrow must be true (Cooked arrow at the bottom)")
        if not str(hc.get("joke_footer") or "").strip():
            fails.append("how-cooked 2D spec: how_cooked.joke_footer missing")
    return fails


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    min_side = 600
    if "--min-side" in argv:
        i = argv.index("--min-side")
        min_side = int(argv[i + 1])
        argv = [a for j, a in enumerate(argv) if j not in (i, i + 1)]
    try:
        data = json.loads(Path(argv[0]).read_text())
    except (OSError, json.JSONDecodeError, IndexError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    items = data.get("items") if isinstance(data, dict) else data
    bad = 0
    for it in items:
        if not image_needed(it):
            print(f"SKIP {it.get('id')} (not image-needed)")
            continue
        fails = check(it, min_side=min_side)
        iid = it.get("id") or it.get("tweet_id") or "?"
        if fails:
            bad += 1
            for f in dict.fromkeys(fails):
                print(f"FAIL {iid}: {f}")
        else:
            print(f"OK   {iid}")
    if bad:
        print(f"{bad} image(s) failed the image gate (rules/images/IMAGE-RULES.md)")
        return 1
    return 0


def selfcheck():
    tmp = Path(tempfile.mkdtemp())
    good = tmp / "ok.png"
    tiny = tmp / "tiny.png"
    write_png(good, 800, 800)
    write_png(tiny, 64, 64)
    hc = {
        "axes": ["chill", "chaotic"],
        "points": 48,
        "quadrants": 4,
        "cooked_arrow": True,
        "joke_footer": "based on vibes, not a study",
    }
    cases = [
        ({"id": "miss", "format": "graphic", "image_text": "hello"}, True, "missing"),
        ({"id": "tiny", "format": "graphic", "image_path": str(tiny), "image_text": "hello"}, True, "too small"),
        ({"id": "nonums", "format": "graphic", "image_path": str(good), "image_text": "setup card, no digits"}, False, "ok no nums"),
        ({"id": "nums-nosrc", "format": "graphic", "image_path": str(good), "image_text": "copy link weight 20"}, True, "source"),
        ({"id": "nums-src", "format": "graphic", "image_path": str(good),
          "image_text": "copy link weight 20", "source_line": "https://github.com/xai-org/x-algorithm"}, False, "ok src"),
        ({"id": "cooked-bad", "format": "how-cooked", "image_path": str(good),
          "image_text": "how cooked is your gym", "text": "how cooked is your gym"}, True, "cooked fields"),
        ({"id": "cooked-ok", "format": "how-cooked", "image_path": str(good),
          "text": "how cooked is your gym", "image_text": "how cooked is your gym",
          "how_cooked": hc}, False, "cooked ok"),
        ({"id": "noalt", "format": "graphic", "image_path": str(good), "image_text": ""}, True, "alt"),
    ]
    bad = []
    for it, should_fail, name in cases:
        fails = check(it, min_side=600)
        if bool(fails) != should_fail:
            bad.append(f"{name}: expected fail={should_fail}, got {fails}")

    # Dimension prefixes are enough for this gate. JPEG has a full APP1 segment before SOF0.
    png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR" + struct.pack(">II", 800, 600)
    vp8 = b"RIFF\x16\x00\x00\x00WEBPVP8 \x0a\x00\x00\x00"
    vp8 += b"\x10\x00\x00\x9d\x01\x2a" + struct.pack("<HH", 800, 600)
    vp8l = b"RIFF\x12\x00\x00\x00WEBPVP8L\x05\x00\x00\x00\x2f"
    vp8l += struct.pack("<I", 799 | (599 << 14))
    vp8x = b"RIFF\x16\x00\x00\x00WEBPVP8X\x0a\x00\x00\x00"
    vp8x += b"\x00" * 4 + (799).to_bytes(3, "little") + (599).to_bytes(3, "little")
    sof = b"\xff\xc0\x00\x0b\x08" + struct.pack(">HH", 600, 800) + b"\x01\x01\x11\x00"
    jpeg = b"\xff\xd8\xff\xe1" + struct.pack(">H", 60002) + b"\x00" * 60000 + sof
    dimensions = (800, 600)
    dimension_cases = [
        ("PNG", png, dimensions),
        ("VP8", vp8, dimensions),
        ("VP8L", vp8l, dimensions),
        ("VP8X", vp8x, dimensions),
        ("JPEG with long metadata", jpeg, dimensions),
        ("short PNG", png[:-1], None),
        ("short VP8", vp8[:-1], None),
        ("short VP8L", vp8l[:-1], None),
        ("short VP8X", vp8x[:-1], None),
        ("short JPEG", jpeg[:-5], None),
        ("invalid PNG chunk", png[:12] + b"IDAT" + png[16:], None),
        ("invalid VP8 start code", vp8[:23] + b"\x00" + vp8[24:], None),
        ("invalid VP8L signature", vp8l[:20] + b"\x00" + vp8l[21:], None),
        ("invalid JPEG marker", b"\xff\xd8\xff\x00\x00\x02" + sof, None),
        ("invalid JPEG frame length", b"\xff\xd8" + sof[:2] + b"\x00\x02" + sof[4:], None),
        ("unsupported header", b"GIF89a", None),
        ("JPEG frame without component count", b"\xff\xd8\xff\xc0\x00\x07" + sof[4:9], None),
        ("JPEG frame with zero components", b"\xff\xd8\xff\xc0\x00\x08" + sof[4:9] + b"\x00", None),
        ("JPEG frame with too few components", b"\xff\xd8" + sof[:9] + b"\x02" + sof[10:], None),
        ("JPEG frame with extra component bytes", b"\xff\xd8\xff\xc0\x00\x0e" + sof[4:] + b"\x02\x11\x00", None),
        ("progressive color JPEG", b"\xff\xd8\xff\xc2\x00\x11" + sof[4:9] + b"\x03\x01\x22\x00\x02\x11\x01\x03\x11\x01", dimensions),
        ("zero-length VP8X chunk", vp8x[:16] + struct.pack("<I", 0) + vp8x[20:], None),
        ("short declared VP8 chunk", vp8[:16] + struct.pack("<I", 9) + vp8[20:], None),
        ("short declared VP8L chunk", vp8l[:16] + struct.pack("<I", 4) + vp8l[20:], None),
        ("RIFF shorter than VP8 header", vp8[:4] + struct.pack("<I", 20) + vp8[8:], None),
        ("RIFF shorter than VP8X header", vp8x[:4] + struct.pack("<I", 20) + vp8x[8:], None),
        ("RIFF omits VP8L padding", vp8l[:4] + struct.pack("<I", 17) + vp8l[8:], None),
        ("VP8 chunk extends past RIFF", vp8[:16] + struct.pack("<I", 18) + vp8[20:], None),
        ("odd RIFF size", vp8x[:4] + struct.pack("<I", 23) + vp8x[8:], None),
        ("larger VP8 chunk",
         vp8[:4] + struct.pack("<I", 30) + vp8[8:16] + struct.pack("<I", 18) + vp8[20:] + b"\x00" * 8,
         dimensions),
        ("larger odd VP8L chunk",
         vp8l[:4] + struct.pack("<I", 26) + vp8l[8:16] + struct.pack("<I", 13) + vp8l[20:] + b"\x00" * 9,
         dimensions),
        ("VP8X with a following VP8 chunk", vp8x[:4] + struct.pack("<I", 40) + vp8x[8:] + vp8[12:], dimensions),
        ("JPEG with APP1 marker fill", b"\xff\xd8\xff\xff\xe1\xe1\xe0" + b"\x00" * 57822 + sof, dimensions),
        ("JPEG with SOF0 marker fill", b"\xff\xd8\xff\xff" + sof, dimensions),
        ("JPEG with truncated marker fill", b"\xff\xd8" + b"\xff" * 16, None),
        ("VP8 interframe", vp8[:20] + b"\x11" + vp8[21:], None),
        ("VP8 zero width", vp8[:26] + struct.pack("<HH", 0xC000, 600), None),
        ("VP8 zero height", vp8[:26] + struct.pack("<HH", 800, 0xC000), None),
        ("VP8 dimension bounds with scale bits", vp8[:26] + struct.pack("<HH", 0xFFFF, 0xC001), (16383, 1)),
        ("VP8L nonzero version", vp8l[:21] + struct.pack("<I", 799 | (599 << 14) | (1 << 29)), None),
        ("VP8L maximum dimensions with alpha",
         vp8l[:21] + struct.pack("<I", 0x3FFF | (0x3FFF << 14) | (1 << 28)),
         (16384, 16384)),
        ("oversized VP8X chunk",
         vp8x[:4] + struct.pack("<I", 24) + vp8x[8:16] + struct.pack("<I", 12) + vp8x[20:] + b"\x00\x00",
         None),
        ("VP8X all-ones canvas dimensions", vp8x[:24] + b"\xff" * 6, None),
        ("VP8X canvas one pixel over the limit", vp8x[:24] + (65535).to_bytes(3, "little") * 2, None),
        ("VP8X maximum canvas area with alpha",
         vp8x[:20] + b"\x10\x00\x00\x00" + (65534).to_bytes(3, "little") + (65536).to_bytes(3, "little"),
         (65535, 65537)),
        ("VP8X maximum canvas width", vp8x[:24] + b"\xff\xff\xff\x00\x00\x00", (1 << 24, 1)),
    ]
    sample = tmp / "dimension-header"
    for name, data, expected in dimension_cases:
        sample.write_bytes(data)
        actual = dims_of(sample)
        if actual != expected:
            bad.append(f"{name}: expected dimensions {expected}, got {actual}")
    if bad:
        print("selfcheck FAIL:")
        for b in bad:
            print(" ", b)
        return 1
    print("lint-images selfcheck ok:", len(cases) + len(dimension_cases), "cases")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selfcheck"]:
        raise SystemExit(selfcheck())
    raise SystemExit(main(sys.argv[1:]))
