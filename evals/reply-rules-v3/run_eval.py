"""Frozen historical replay. No production receipts or audit writes."""
import concurrent.futures, json, sys
from pathlib import Path
import datetime as dt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "state"))
import reply_gate_runner as runner


def replay(row):
    tid = row["tweet_id"]
    # Placeholder IDs and timestamps satisfy the offline fixture shape only.
    samples = [dict(text=t, id=str(i), direct=True) for i,t in enumerate(row.get("thread", []), 1)]
    c = dict(tweet_id=tid, text=row["text"], author=row["author"], replies=len(samples))
    tones = {tid: runner.capture(c, dict(replies=samples, replies_on_post=len(samples)),
                                 "search", dt.datetime.now(dt.timezone.utc).isoformat())}
    item = dict(tweet_id=tid, draft=row["draft"], facts=row["facts"],
                type="question" if "?" in row["draft"] else "one-liner",
                note="tone: read" if samples else "tone: no replies",
                thoughts_explored=3, pick_why="historical replay")
    result = dict(A="skip", B="skip", C="skip", reason="", reviews={})
    stage = "A"
    try:
        # Historical thread text is for replay only. Never call certify or run.
        item = runner.bind(item, c, tones)
        runner.gate_a([item], [c], tones)
        result["A"] = "PASS"
        for stage in ("B", "C"):
            data = runner.review(stage, runner.payload(stage, item, c, tones))
            result["reviews"][stage] = data
            runner.gh.validate(stage, data, item["draft"])
            result[stage] = "PASS"
    except Exception as e:
        result[stage] = "FAIL"
        failures = [line for line in str(e).splitlines() if line.startswith("FAIL")]
        result["reason"] = (" ".join(failures) or str(e))[:800]
        if stage != "A" and stage not in result["reviews"]:
            raise
    print(tid, stage, result[stage], result["reason"][:110], flush=True)
    return result


if __name__ == "__main__":
    output = {}
    for group, filename in (("dev", "cases.json"), ("holdout", "holdout.json")):
        cases = json.loads((HERE / filename).read_text())
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            results = list(pool.map(replay, cases))
        output[group] = results
        for label in ("FAIL", "PASS"):
            pairs = [r for c,r in zip(cases,results) if c["expect"] == label]
            print(group, label, sum((r["C"] == "PASS") == (label == "PASS") for r in pairs), len(pairs))
    (HERE / "results.json").write_text(json.dumps(output, indent=2) + "\n")
