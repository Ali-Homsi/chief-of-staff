"""Deterministic routing and context retrieval."""

import argparse, hashlib, json, re
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules/replies"
GRAPH = RULES / "graph/knowledge-graph.json"
ALIASES = {
    "codex": "codex|astra",
    "claude": "claude|opus[0-9.]*|sonnet|anthropic",
    "grok": "grok|xai",
    "t3": "t3|t3code",
    "deepseek": "deepseek|commandcode",
    "pura": "pura",
    "limits": "quota|limits?|subscriptions?|pricing|credits?",
    "agents": "agents?|bottleneck|orchestration|mcp|subagents?",
    "models": "llms?|models?|gpt|gemini|openai",
    "coding": "coding|code|programming|developer tools|dx",
    "systems": "compilers?|databases?|operating systems?",
    "verification": "tests?|debugging|verification|testing",
    "reach": "impressions?|followers?|ocr|reach|views?|shadowban",
    "content": "posts?|replies|twitter|tweets?",
    "mobile": "swift|ios|iphone|android|mobile",
    "review": "asc|app store|apple|dev build|rejection|rejected|testflight",
    "growth": "marketing|ads|distribution|tiktok|slideshow",
    "products": "saas|apps?|startup|launch",
    "games": "games?|gaming|webgpu",
    "work": "job|hiring|career|laid off|layoffs",
    "benchmarks": "benchmarks?|leaderboard|swe-bench",
    "hosting": "vps|servers?|hosting",
}
LINKS = {
    "codex": "models",
    "claude": "models",
    "grok": "models",
    "deepseek": "models",
    "t3": "coding",
    "pura": "mobile",
    "review": "mobile",
    "verification": "coding",
    "benchmarks": "models",
    "reach": "content",
    "systems": "coding",
}
LEAVES = [
    "news-or-benchmark",
    "builder-demo-or-launch",
    "opinion-or-debate",
    "pain-or-question",
    "milestone-or-personal",
]


def digest(obj):
    return hashlib.sha256(
        json.dumps(
            obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode()
    ).hexdigest()


def topics(s):
    return [k for k, v in ALIASES.items() if re.search(r"\b(?:" + v + r")\b", s, re.I)]


def route(text):
    for i, pattern in [
        (
            4,
            r"my first (?:sale|customer|dollar)|hit \d|milestone|birthday|vacation|got married|just crossed|now (?:it is )?live on the app store|made history|downloads a day to",
        ),
        (
            1,
            r"built with|our favorite ways to use|\b(?:i|we) (?:just |finally |am |are |have )?(?:built|shipped|made|launch|releas|giving you|created|open.sourc)|introducing my",
        ),
        (
            0,
            r"users are reporting|progress update|benchmark|breaking|leaderboard|just (?:released|launched|announced)|announces|rolls out|now available|is out",
        ),
        (3, r"\?|struggling|stuck|help me|can.t get|how do i|keeps failing"),
    ]:
        if re.search(pattern, text, re.I):
            return LEAVES[i]
    return LEAVES[2]


@lru_cache(maxsize=2)
def index(path, mtime):
    g = json.loads(path.read_text())
    links = {}
    for a, relation, b in g["edges"]:
        if relation in ("IS_PART_OF", "RELATED_TO"):
            links.setdefault(a, set()).add(b)
    return g["nodes"], links


def fragment(text):
    return bool(re.search(r"\b(?:of|in|to|with|for|from|on|at|by|the|and|or)\W*$", text, re.I)
                or re.fullmatch(r"(?:in|of|to|with|for|from|on|at|by)\s+(?:those|these|that|this|the)\s+\w+\W*", text, re.I))


def active_context(result, guide=None):
    if guide is None:
        guide = guidance(result["intent"])
    return guide + "\n" + json.dumps(result, ensure_ascii=False)


def query(c, thread=None, path=GRAPH):
    nodes, links = index(path, path.stat().st_mtime_ns)
    text = c.get("text") or (c.get("parent") or {}).get("text", "")
    intent = route(text or (c.get("quoted") or {}).get("text", ""))
    direct = topics(
        re.sub(
            r"https?://\S+",
            "",
            " ".join(
                [
                    text,
                    (c.get("quoted") or {}).get("text", ""),
                    str(c.get("lane", "")),
                    str(c.get("source", "")),
                    *[
                        r.get("text", "") if isinstance(r, dict) else str(r)
                        for r in (thread or c.get("reply_samples") or c.get("thread_replies") or [])
                    ],
                ]
            ),
        )
    )
    near = set(direct)
    for _ in range(2):
        near.update(set().union(*(links.get(k, set()) for k in list(near))))
    pack = dict(topics=direct, stances=[], rules=[], facts={}, voice=[])
    global_rules = []
    samples = []
    facts = []
    words = set(re.findall(r"\w{4,}", text.lower()))
    if "codex" in direct:
        words.update(("astra", "codex"))
    for n in nodes:
        kind = n["type"]
        if n.get("status") != "active":
            continue
        targets = set(n["topics"])
        match = bool(targets.intersection(direct)) or "parent:" + str(c.get("tweet_id")) in targets
        if kind == "rule":
            if (
                n["scope"] == "global"
                or (n["scope"] == "intent" and intent in targets)
                or (n["scope"] == "topic" and match)
            ):
                bucket = global_rules if n["scope"] == "global" else pack["rules"]
                bucket.append(n["text"])
        elif kind == "stance" and match:
            pack["stances"].append(n["text"])
        elif kind == "fact" and match and not any(n["flags"].values()):
            claim = re.sub(r"\s*\(https?://[^)]*\)", "", n["text"])
            facts.append(
                (
                    len(words.intersection(re.findall(r"\w{4,}", claim.lower()))),
                    len(targets.intersection(direct)),
                    n["id"],
                    claim,
                )
            )
        elif (
            kind == "voice_sample"
            and n.get("verified")
            and n["parent"] != str(c.get("tweet_id"))
            and (targets & near or n["intent"] == intent)
            and len(n["text"]) <= 160
            and " ... " not in n["text"]
            and not fragment(n["text"])
            and not re.search(r"\bi(?:['’]d| would)\b", n["text"], re.I)
        ):
            samples.append(
                (
                    (
                        len(targets.intersection(direct)),
                        n["intent"] == intent,
                        len(targets & near),
                        n["id"],
                    ),
                    n["text"],
                )
            )
    # Include the full serialized wrapper and guidance in the byte budget.
    guide = guidance(intent)

    def result():
        return dict(intent=intent, context_pack=pack, graph_pack_hash=digest(pack))

    def fits():
        raw = active_context(result(), guide).encode()
        # Charge non-ASCII bytes individually so dense Unicode cannot use
        # the prose allowance. Verify tokenization separately in evaluation.
        return len(raw) <= 7500 and len(raw) + 2 * sum(b >= 128 for b in raw) <= 7500

    rules, stances = pack["rules"], pack["stances"]
    pack.update(rules=[], stances=[])
    if not fits():
        raise ValueError("reply guidance exceeds budget")

    def include(field, text):
        pack[field].append(text)
        if not fits():
            pack[field].pop()

    for rule in reversed(rules):
        include("rules", rule)
    for stance in reversed(stances):
        include("stances", stance)
    for _, _, fid, claim in sorted(facts, reverse=True):
        pack["facts"][fid] = claim
        if not fits():
            del pack["facts"][fid]
        elif len(pack["facts"]) >= 2:
            break
    for rule in reversed(global_rules):
        include("rules", rule)
    for sample in dict.fromkeys(t for _, t in sorted(samples, reverse=True)):
        include("voice", sample)
        if len(pack["voice"]) == 3:
            break
    return result()


def guidance(intent):
    return "\n".join(p.read_text() for p in (
        RULES / "REPLY-ROUTER.md", RULES / "REPLY-VOICE.md", RULES / "intents" / (intent + ".md")
    ))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", nargs="?", choices=["query"])
    p.add_argument("candidate", nargs="?")
    p.add_argument("--selfcheck", action="store_true")
    a = p.parse_args()
    if a.selfcheck:
        for i, s in enumerate(["benchmark", "we built", "I disagree", "help me", "birthday"]):
            assert route(s) == LEAVES[i]
        assert query({"text": "Astra"}) == query({"text": "Codex"})
        print("graph PASS")
    else:
        print(json.dumps(query(json.loads(a.candidate)), ensure_ascii=False))
