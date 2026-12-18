"""Offline gate and integration tests. No drop, model, webhook or database calls."""

import importlib, json, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "state"))
import reply_gate_runner as g
import reply_gate_audit as audit
import reply_learn as learn
import cold_hunt_helper as cold


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        base = Path(tmp.name)
        scripts = base / "scripts"
        scripts.mkdir()
        for name in ("grok_drop", "cos_redraft"):
            shutil.copyfile(Path.home() / f"Repos/x-creation/scripts/{name}.py", scripts / (name + ".py"))
        for opts in (["--check"], []):
            subprocess.run(
                ["git", "apply", *opts, ROOT / "docs/plans/x-creation-reply-v3-lock.patch"],
                cwd=base,
                check=True,
            )
        sys.path.insert(0, str(scripts))
        with patch.dict(
            sys.modules, {k: object() for k in ("cos_redraft_pool", "db", "antigravity", "x_reply_eval")}
        ):
            cls.drop = importlib.import_module("grok_drop")
            cls.redraft = importlib.import_module("cos_redraft")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for k, v in [("STORE", self.root / "receipts"), ("AUDIT", self.root / "audit")]:
            self.enterContext(patch.object(g, k, v))
        self.calls = []
        self.enterContext(patch.object(g, "pi_json", self.fake))
        self.c = dict(
            tweet_id="1234567890123456789",
            text="we built a calendar for remote teams",
            author="maker",
            replies=0,
            created_at="2026-12-17T01:00:00Z",
        )
        self.d = dict(
            tweet_id=self.c["tweet_id"],
            draft="does it show local holidays too?",
            type="question",
            facts=[],
            note="tone: no replies",
            thoughts_explored=3,
            pick_why="direct calendar question",
        )
        self.doc = dict(schema="grok.cold.v1", bot="vps-cos", items=[dict(self.c, draft=self.d["draft"])])

    def fake(self, prompt, data):
        if "steer" in data:
            return self.d
        stage = "B" if "context" in data else "C"
        self.calls.append(stage)
        if stage == "C":
            self.assertEqual(set(data), {"parent", "draft"})
        return dict(
            checks={
                k: dict(status="PASS", reason="ok", evidence="local holidays") for k in g.gh.CHECKS[stage]
            },
            weakest_phrase="too?",
        )

    def send(self):
        self.drop.check_schema(json.dumps(self.doc).encode())

    def certify(self):
        self.assertTrue(g.run([self.d], [self.c], {}, g.STORE))
        self.item = g.bind(self.d, self.c, {})
        self.doc["items"][0]["note"] = g.stamp(self.item)
        self.path = g.STORE / (g.gh.reply_hash(self.item) + ".json")

    def test_patch_drop(self):
        self.assertRaises(self.drop.Refused, self.send)
        self.certify()
        self.send()
        self.doc["items"][0]["draft"] += "!"
        self.assertRaises(self.drop.Refused, self.send)
        self.doc["bot"] = "external"
        self.send()

    def test_patch_redraft(self):
        row = dict(self.c, kind="cold", current_text="rejected", quoted=None)
        sent = []

        def local(env, dropper):
            self.doc = env
            self.send()
            sent.append(env)
            return True, "ok"

        with patch.object(self.redraft, "_open_candidate", return_value=(row, None)), patch.object(
            self.redraft, "_drop", local
        ):

            def call():
                return self.redraft.redraft_reply(
                    row["tweet_id"], rules_dir=ROOT / "rules", log_path=self.root / "log"
                )[0]

            self.assertTrue(call())
            self.assertEqual(self.calls, ["B", "C"])
            self.d["draft"] = "how does it handle edge cases?"
            self.assertFalse(call())
            self.assertEqual(len(sent), 1)

    def test_bad_receipts(self):
        self.certify()
        r = json.loads(self.path.read_text())
        for change in (
            dict(model="wrong"),
            dict(at=0),
            dict(A="FAIL"),
            dict(C=dict(r["C"], weakest_phrase="absent")),
            dict(B={"checks": {}}),
        ):
            self.path.write_text(json.dumps({**r, **change}))
            self.assertRaises(self.drop.Refused, self.send)
        self.path.unlink()
        self.assertRaises(self.drop.Refused, self.send)
        target = self.root / "copy"
        target.write_text(json.dumps(r))
        self.path.symlink_to(target)
        self.assertRaises(self.drop.Refused, self.send)

    def test_mechanics(self):
        for text in ["saves three hours", "how does it handle edge cases?", "x" * 281]:
            self.assertRaises(ValueError, g.run, [dict(self.d, draft=text)], [self.c], {}, g.STORE)
        self.assertRaises(
            ValueError,
            g.run,
            [dict(self.d, note="tone: read")],
            [dict(self.c, replies=1)],
            {self.c["tweet_id"]: dict(replies=[dict(text=self.d["draft"])])},
            g.STORE,
        )
        self.assertFalse(self.calls)

    def test_grounded_choice_and_tone_binding(self):
        c = dict(self.c, text="we built support for local calendars or remote calendars", replies=1)
        d = dict(
            self.d,
            draft="does it sync local calendars or does it only sync remote calendars?",
            note="tone: read",
        )
        tones = {c["tweet_id"]: dict(replies=[dict(text="looks great")])}
        item = g.bind(d, c, tones)
        g.gate_a([item], [c], tones)
        tones[c["tweet_id"]]["replies"][0]["text"] = "a different reply"
        self.assertRaises(ValueError, g.bind, item, c, tones)
        self.assertRaises(ValueError, g.bind, dict(d, graph_pack_hash="f" * 64), c, tones)

    def test_gate_cli(self):
        self.certify()
        cp = self.root / "c.json"
        dp = self.root / "d.json"
        tp = self.root / "tones.json"
        cp.write_text(json.dumps(dict(candidates=[self.c])))
        dp.write_text(json.dumps(dict(items=[self.d])))
        tp.write_text("{}")
        subprocess.run(
            [
                sys.executable,
                "-B",
                g.RULES / "lint-replies.py",
                dp,
                cp,
                "--tone-file",
                tp,
                "--gate-dir",
                g.STORE,
            ],
            check=True,
        )
        subprocess.run(
            [g.RULES / "gate-replies.sh", dp, cp, "--tone-file", tp, "--gate-dir", g.STORE], check=True
        )
        subprocess.run(
            [
                sys.executable,
                "-B",
                ROOT / "state/reply_gate_runner.py",
                "--drafts",
                dp,
                "--candidates",
                cp,
                "--tone-file",
                tp,
                "--gate-dir",
                g.STORE,
                "--dry-run",
            ],
            check=True,
        )

    def test_graph(self):
        graph = json.loads((g.RULES / "graph/knowledge-graph.json").read_text())
        self.assertTrue(
            all(
                n["bucket"] in ("OFF_DASHBOARD_MANUAL", "EDITED_SUBSTANTIVE") and n["verified"]
                for n in graph["nodes"]
                if n["type"] == "voice_sample"
            )
        )
        pack = g.query(
            dict(self.c, text="AI apps and X reach", quoted=dict(text="Astra"), lane="claude"),
            [dict(text="T3")],
        )["context_pack"]
        self.assertTrue({"codex", "claude", "t3"} <= set(pack["topics"]))
        self.assertTrue(set(pack["facts"]).isdisjoint({"F05", "F06", "F22", "F23", "F28"}))
        self.assertEqual(len(pack["voice"]), 3)

    def test_hash_binding(self):
        self.certify()
        for k in g.gh.FIELDS:
            mutated = dict(self.item)
            mutated[k] = (
                ["F01"] if k == "facts" else ("1" * 64 if k.endswith("hash") else mutated[k] + "1")
            )
            self.assertRaises((OSError, ValueError), g.gh.verify, g.STORE, mutated)

    def test_push_dry_and_audit(self):
        cp = self.root / "c.json"
        dp = self.root / "d.json"
        cp.write_text(json.dumps(dict(candidates=[self.c])))
        dp.write_text(json.dumps(dict(items=[self.d])))
        self.assertEqual(cold.push_cold(str(cp), str(dp), dry_run=True), 1)
        self.certify()
        self.assertEqual(cold.push_cold(str(cp), str(dp), dry_run=True), 0)
        row = dict(
            self.c,
            kind="cold",
            draft_model="grok:vps-cos",
            draft_text=self.d["draft"],
            draft_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        self.assertEqual(list(audit.audit([row], g.records(), 0, g.STORE)), [])
        row["draft_text"] += "!"
        self.assertEqual(list(audit.audit([row], g.records(), 0, g.STORE)), [self.c["tweet_id"]])

    def test_learning(self):
        self.assertEqual(
            learn.classify("@a @b hey, there! https://t.co/a", ["other", "hey there"])[1], ""
        )
        self.assertEqual(
            learn.classify(
                "one two three four five six seven eight nine ten",
                ["one two three four five six seven eight nine ten!"],
            )[1],
            "",
        )
        self.assertEqual(
            learn.classify("same thought but I prefer native apps", ["same thought"])[1],
            "but I prefer native apps",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
