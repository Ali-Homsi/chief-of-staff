"""Measure the exact active context. Token counts use tiktoken's o200k_base."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "state"))
import reply_graph as graph


def contexts():
    for split, filename in (("dev", "cases.json"), ("holdout", "holdout.json")):
        for i, row in enumerate(json.loads((HERE / filename).read_text()), 1):
            # Match replay, which omits fixture source metadata.
            candidate = dict(tweet_id=row["tweet_id"], text=row["text"])
            yield f"{split} {i}", candidate, row.get("thread", [])
    yield "all topics", dict(text="codex claude grok t3 deepseek pura limits agents models coding "
                                  "databases tests reach posts mobile apple ads apps games job benchmarks vps"), []


def measure():
    nodes = json.loads(graph.GRAPH.read_text())["nodes"]
    for label, candidate, thread in contexts():
        result = graph.query(candidate, thread)
        pack = result["context_pack"]
        topics = set(pack["topics"])
        if label == "all topics":
            assert topics == set(graph.ALIASES)
        targets = topics | {"parent:" + str(candidate.get("tweet_id"))}
        rules, stances, eligible = [], [], set()
        for n in nodes:
            if n["status"] != "active":
                continue
            match = targets.intersection(n["topics"])
            if n["type"] == "rule" and (n["scope"] == "global" or
                    n["scope"] == "topic" and match or
                    n["scope"] == "intent" and result["intent"] in n["topics"]):
                rules.append(n["text"])
            if n["type"] == "stance" and match:
                stances.append(n["text"])
            if n["type"] == "fact" and match and not any(n["flags"].values()):
                eligible.add(n["id"])
        assert sorted(pack["rules"]) == sorted(rules), label
        assert sorted(pack["stances"]) == sorted(stances), label
        assert set(pack["facts"]) <= eligible and len(pack["facts"]) == min(2, len(eligible)), label
        assert 1 <= len(pack["voice"]) <= 3, label
        text = graph.active_context(result)
        assert len(text.encode()) <= 7500, label
        yield label, text, len(rules), len(stances), len(pack["facts"]), len(pack["voice"])


if __name__ == "__main__":
    import tiktoken
    encoding = tiktoken.get_encoding("o200k_base")
    for label, text, *counts in measure():
        size = len(text.encode())
        tokens = len(encoding.encode_ordinary(text))
        assert tokens <= 2500, label
        print(label, size, tokens, (size + 2) // 3, *counts, sep=" | ")
