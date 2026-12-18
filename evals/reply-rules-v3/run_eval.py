"""Historical text replay. Never read by drafting code."""

import concurrent.futures, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "state"))
import reply_gate_runner as runner


def replay(row):
    c = dict(
        tweet_id=row["tweet_id"], text=row["text"], author=row["author"], replies=row.get("replies", 0)
    )
    tones = (
        {c["tweet_id"]: dict(replies=[dict(text=t) for t in row.get("thread", [])])}
        if c["replies"]
        else {}
    )
    d = dict(
        tweet_id=c["tweet_id"],
        draft=row["draft"],
        facts=row["facts"],
        type="question" if "?" in row["draft"] else "one-liner",
        note="tone: read" if tones else "tone: no replies",
        thoughts_explored=3,
        pick_why="historical replay",
    )
    result = dict(A="skip", B="skip", C="skip", reason="")
    stage = "A"
    try:
        item = runner.bind(d, c, tones)
        runner.gate_a([item], [c], tones)
        result["A"] = "PASS"

        def review(k, payload):
            nonlocal stage
            stage = k
            data = runner.review(k, payload)
            runner.gh.validate(k, data, d["draft"])
            result[k] = "PASS"
            return data

        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            runner.certify(item, c, tones, Path(tmp), review)
    except Exception as e:
        result[stage] = "FAIL"
        result["reason"] = (
            " ".join(l for l in str(e).splitlines() if stage != "A" or l.startswith("FAIL"))[:350]
            or type(e).__name__
        )
    result["reason"] = (
        result["reason"].replace(chr(8212), ", ").replace(chr(8211), " to ").replace("--", ", ")
    )
    print(row["author"], result, flush=True)
    return result


if __name__ == "__main__":
    cases = json.loads((HERE / "cases.json").read_text())
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        results = list(pool.map(replay, cases))
    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    for label in ("FAIL", "PASS"):
        group = [r for c, r in zip(cases, results) if c["expect"] == label]
        hits = sum(("FAIL" if "FAIL" in (r["A"], r["B"], r["C"]) else "PASS") == label for r in group)
        print(f"Expected {label} matched {hits}/{len(group)}")
