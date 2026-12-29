"""Frozen historical replay. No production receipts or audit writes."""
import concurrent.futures, json, sys
from itertools import islice
from pathlib import Path
from threading import Lock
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


def _replay_group(cases, run_case=replay):
    """Replay with bounded dispatch and return verdicts in fixture order."""
    workers = 5
    rows = iter(cases)
    pending = {}
    results = []
    dispatch_lock = Lock()
    failed = False

    def run(row):
        nonlocal failed
        # A worker may dequeue a replacement before the scheduler can cancel it.
        with dispatch_lock:
            if failed:
                return None
        try:
            return run_case(row)
        except BaseException:
            # Publish failure before the executor marks the future complete.
            with dispatch_lock:
                failed = True
            raise

    pool = concurrent.futures.ThreadPoolExecutor(workers)
    try:
        while True:
            for row in islice(rows, workers - len(pending)):
                with dispatch_lock:
                    if failed:
                        break
                    pending[pool.submit(run, row)] = len(results)
                    results.append(None)
            if not pending:
                return results
            done, _ = concurrent.futures.wait(
                pending, return_when=concurrent.futures.FIRST_COMPLETED,
            )
            for future in done:
                results[pending.pop(future)] = future.result()
    finally:
        pool.shutdown(wait=True, cancel_futures=True)


def selfcheck():
    """Exercise replay dispatch offline with controlled future completions."""
    from unittest.mock import patch

    jobs = {}
    submitted = []
    completed = []
    failure = RuntimeError("review unavailable")
    fail = False
    dequeue_after_failure = False
    wait = concurrent.futures.wait

    def run_case(case):
        completed.append(case)
        if fail and case == 3:
            raise failure
        return {"case": case, "C": "FAIL" if case == 4 else "PASS"}

    class FakePool:
        def __init__(self, max_workers):
            assert max_workers == 5

        def submit(self, run, case):
            submitted.append(case)
            future = concurrent.futures.Future()
            jobs[future] = (run, case)
            assert len(jobs) <= 5
            return future

        def shutdown(self, *, wait, cancel_futures):
            assert wait and cancel_futures
            for future in jobs:
                future.cancel()

    def complete(future):
        run, case = jobs.pop(future)
        started = future.set_running_or_notify_cancel()
        assert started
        try:
            result = run(case)
        except RuntimeError as error:
            future.set_exception(error)
        else:
            future.set_result(result)

    def finish(pending, *, return_when):
        if dequeue_after_failure and completed == [4]:
            # The scheduler has refilled case 4's slot. Fail case 3 and let its
            # worker dequeue the replacement before the scheduler sees the failure.
            replacement = next(reversed(jobs))
            assert jobs[replacement][1] == 5
            failing = next(future for future, (_, case) in jobs.items() if case == 3)
            complete(failing)
            complete(replacement)
        elif not any(future.done() for future in pending):
            complete(next(reversed(jobs)))
        finished = wait(pending, return_when=return_when)
        if fail and not dequeue_after_failure and completed == [4]:
            # A second completion can arrive after wait takes its snapshot.
            complete(next(reversed(jobs)))
        return finished

    cases = list(range(8))
    with (
        patch.object(concurrent.futures, "ThreadPoolExecutor", FakePool),
        patch.object(concurrent.futures, "wait", finish),
    ):
        assert _replay_group([], run_case) == []
        assert submitted == []
        results = _replay_group(cases, run_case)
        assert submitted == cases and completed[0] == 4
        assert [result["case"] for result in results] == cases
        assert results[4]["C"] == "FAIL"

        fail = True
        for dequeue_after_failure, expected_submitted in (
            (False, cases[:5]),
            (True, cases[:6]),
        ):
            jobs.clear()
            submitted.clear()
            completed.clear()
            try:
                _replay_group(cases, run_case)
            except RuntimeError as error:
                assert error is failure
            else:
                raise AssertionError("replay exception was swallowed")
            assert submitted == expected_submitted and completed == [4, 3]
            assert len(jobs) == 3 and all(future.cancelled() for future in jobs)


if __name__ == "__main__":
    output = {}
    for group, filename in (("dev", "cases.json"), ("holdout", "holdout.json")):
        cases = json.loads((HERE / filename).read_text())
        results = _replay_group(cases)
        output[group] = results
        for label in ("FAIL", "PASS"):
            pairs = [r for c,r in zip(cases,results) if c["expect"] == label]
            print(group, label, sum((r["C"] == "PASS") == (label == "PASS") for r in pairs), len(pairs))
    (HERE / "results.json").write_text(json.dumps(output, indent=2) + "\n")
