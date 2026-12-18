"""Offline gate and integration tests. No drop, model, webhook or database calls."""

import datetime as dt, sqlite3, os, inspect
from unittest.mock import Mock
import importlib, json, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "state"))
import reply_gate_runner as g
import reply_gate_audit as audit
import reply_learn as learn
import cold_hunt_helper as cold
import check_retrieval
import reply_graph as graph


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        base = Path(tmp.name)
        scripts = base / "scripts"
        scripts.mkdir()
        for name in ("grok_drop", "cos_redraft", "grok_import", "grok_export"):
            shutil.copyfile(Path.home() / f"Repos/x-creation/scripts/{name}.py", scripts / (name + ".py"))
        for opts in (["--check"], []):
            subprocess.run(
                ["git", "apply", *opts, ROOT / "docs/plans/x-creation-reply-v3-lock.patch"],
                cwd=base,
                env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(base.parent)),
                check=True,
            )
        sys.path.insert(0, str(scripts))
        with patch.dict(
            sys.modules, {k: Mock() for k in ("media", "cos_redraft_pool", "db", "antigravity", "x_reply_eval")}
        ):
            sys.modules["db"].DB_PATH = base / "stub.db"
            cls.drop = importlib.import_module("grok_drop")
            cls.redraft = importlib.import_module("cos_redraft")
            cls.imp = importlib.import_module("grok_import")
            cls.exporter = importlib.import_module("grok_export")
            cls.imp.xr.id_advice.return_value = None
            cls.imp.db.utc_iso.side_effect = lambda now: now.isoformat()
            cls.imp.db.get_setting.side_effect = lambda conn, key, fallback: fallback

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for k, v in [("STORE", self.root / "receipts"), ("AUDIT", self.root / "audit")]:
            self.enterContext(patch.object(g, k, v))
        self.enterContext(patch.object(self.drop, "_TARGET_DB", self.root / "targets.db"))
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
        self.tones = self.evidence(self.c)
        self.doc = dict(schema="grok.cold.v1", bot="vps-cos", items=[dict(self.c, draft=self.d["draft"])])

    def evidence(self, c, replies=None, age=0):
        at = dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=age)
        return {c["tweet_id"]: g.capture(c, dict(replies=replies or [], replies_on_post=c["replies"]),
                                          "search", at.isoformat())}

    def fake(self, prompt, data):
        if "steer" in data:
            return self.d
        stage = "B" if "context" in data else "C"
        self.calls.append(stage)
        if stage == "C":
            self.assertEqual(set(data), {"parent", "draft"})
        return dict(
            checks={
                k: dict(status="PASS", reason=f"{k} directly addresses the local calendar feature", evidence="local holidays") for k in g.gh.CHECKS[stage]
            },
            weakest_phrase="local holidays",
        )

    def send(self):
        self.drop.check_schema(json.dumps(self.doc).encode())

    def certify(self):
        self.assertTrue(g.run([self.d], [self.c], self.tones, g.STORE))
        self.item = g.bind(self.d, self.c, self.tones)
        self.doc["items"][0]["note"] = self.d["note"]
        self.path = g.STORE / (g.gh.reply_hash(self.item) + ".json")

    def test_patch_drop(self):
        self.assertRaises(self.drop.Refused, self.send)
        self.certify()
        self.send()
        self.doc["items"][0]["draft"] += "!"
        self.assertRaises(self.drop.Refused, self.send)
        for name in ("external", "grok", "x-poster", ""):
            self.doc.update(bot=name, ingress="verified_ssh", _CERTS={})
            self.assertRaises(self.drop.Refused, self.send)

    def test_patch_redraft(self):
        row = dict(self.c, kind="cold", current_text="rejected", quoted=None)
        sent = []
        self.certify()
        row["current_text"] = self.d["draft"]
        self.d["draft"] = "can teams share local holidays too?"
        self.calls.clear()

        def local(env, dropper):
            self.doc = env
            self.send()
            sent.append(env)
            return True, "ok"

        with patch.object(self.drop, "_matches_target", return_value=True), patch.object(
            self.redraft, "_open_candidate", return_value=(row, None)
        ), patch.object(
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

    def test_own_requires_five_versions(self):
        path = self.root / "own.json"
        for cmd in ([sys.executable, "-B", g.RULES / "lint-replies.py"], [g.RULES / "gate-replies.sh"]):
            for versions in (None, 4, 5):
                row = dict(self.d, kind="own")
                if versions is not None:
                    row["versions_n"] = versions
                path.write_text(json.dumps([row]))
                result = subprocess.run([*cmd, path], text=True, capture_output=True)
                self.assertEqual(result.returncode == 0, versions == 5, result)
                if versions != 5:
                    self.assertIn("versions_n >= 5", result.stdout)

    def test_mechanics(self):
        for text in ["saves three hours", "how does it handle edge cases?", "x" * 281]:
            self.assertRaises(ValueError, g.run, [dict(self.d, draft=text)], [self.c], self.tones, g.STORE)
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
        tones = self.evidence(c, [dict(id="55", direct=True, text="looks great")])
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
        tp.write_text(json.dumps(self.tones))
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
                n["bucket"] in ("OFF_DASHBOARD_MANUAL", "EDITED_SUBSTANTIVE") and n["verified"] == (n["provenance"] != "cardless_unconfirmed")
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
        tp = self.root / "tones.json"
        tp.write_text(json.dumps(self.tones))
        self.assertEqual(cold.push_cold(str(cp), str(dp), dry_run=True, tone_path=tp), 1)
        self.certify()
        self.assertEqual(cold.push_cold(str(cp), str(dp), dry_run=True, tone_path=tp), 0)
        row = dict(
            self.c,
            kind="cold",
            draft_model="grok:external", certification=g.gh.reply_hash(self.item),
            draft_text=self.d["draft"],
            draft_at=dt.datetime.now(dt.timezone.utc).isoformat(),
        )
        self.assertEqual(list(audit.audit([row], g.records(), 0, g.STORE)), [])
        row["draft_text"] += "!"
        self.assertEqual(list(audit.audit([row], g.records(), 0, g.STORE)), [self.c["tweet_id"]])

    def test_real_file_import(self):
        db = sqlite3.connect(self.drop._TARGET_DB)
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE grok_files(sha PRIMARY KEY,name,area,bot,batch_id,received_at,status,reason,n_ok,n_dup,n_bad);
            CREATE TABLE grok_items(area,ext_id,file_sha,status,reason,row_ref,at);
            CREATE TABLE candidates(tweet_id PRIMARY KEY,kind,source,mode,author_id,author,author_name,
             author_avatar,author_followers,text,url,created_at,expires_at,views,likes,replies,media,links,
             quoted,card,in_reply_to_tweet_id,root_text,query,score,status,first_seen_at,last_seen_at,run_id,grok_item);
            CREATE TABLE drafts(id INTEGER PRIMARY KEY,tweet_id,created_at,model,prompt_sha,text,checks_failed,steer);
        """)
        schemas = cold.load_schemas()
        self.doc.update(bot="pretend", batch_id="batch", ingress="verified_ssh")
        self.doc["items"][0]["followers"] = 42
        def submit():
            path = self.root / "20261218T100000Z-abcdef01.json"
            path.write_text(json.dumps(self.doc))
            path.chmod(0o600)
            return self.imp.import_file(db, path, schemas, dt.datetime.now(dt.timezone.utc), None)
        self.assertEqual(submit()["status"], "rejected")
        self.certify()
        outcome = submit()
        self.assertEqual(outcome["status"], "imported", outcome)
        self.assertEqual(db.execute("SELECT certification FROM cold_provenance").fetchone()[0],
                         g.gh.reply_hash(self.item))
        self.doc["items"] = [dict(redraft=True, tweet_id=self.c["tweet_id"], draft="a different thought", id="rd1")]
        self.assertEqual(submit()["status"], "rejected")
        db.commit()
        with patch("pwd.getpwuid", return_value=Mock(pw_name="grok-ssh")):
            self.send()
            outcome = submit()
            self.assertEqual(outcome["status"], "imported", outcome)
        self.assertEqual(db.execute("SELECT ingress FROM cold_provenance WHERE draft_id=2").fetchone()[0],
                         "verified_ssh")

    def test_cross_schema_redrafts(self):
        tid = self.c["tweet_id"]
        db = sqlite3.connect(self.drop._TARGET_DB)
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE candidates(tweet_id PRIMARY KEY, kind, status);
            CREATE TABLE drafts(id INTEGER PRIMARY KEY, tweet_id, created_at, model, prompt_sha,
                                text, checks_failed, steer);
            CREATE TABLE grok_files(sha PRIMARY KEY,name,area,bot,batch_id,received_at,status,reason,n_ok,n_dup,n_bad);
            CREATE TABLE grok_items(area,ext_id,file_sha,status,reason,row_ref,at);
        """)
        g.certify(self.d, dict(self.c, redraft=True), self.tones, g.STORE)
        for area, target, ssh in [("replies", "cold", False), ("cold", "own_reply", False),
                                  ("cold", "own_reply", True)]:
            with self.subTest(area=area, ssh=ssh), patch(
                "pwd.getpwuid", return_value=Mock(pw_name="grok-ssh" if ssh else "local")
            ):
                db.execute("INSERT OR REPLACE INTO candidates VALUES (?, ?, 'new')", (tid, target))
                db.commit()
                item = dict(tweet_id=tid, draft=self.d["draft"], redraft=True, id=f"cross{int(ssh)}")
                self.doc.update(schema=f"grok.{area}.v1", batch_id="batch", items=[item])
                if area == "cold" and not ssh:
                    self.assertIn(tid, g.verify_envelope(self.doc))
                self.assertRaises(self.drop.Refused, self.send)
                path = self.root / "20261218T100000Z-abcdef01.json"
                path.write_text(json.dumps(self.doc))
                path.chmod(0o600)
                result = self.imp.import_file(db, path, cold.load_schemas(), dt.datetime.now(dt.timezone.utc), None)
                self.assertEqual(result["status"], "rejected", result)
                self.assertIn("candidate kind mismatch", result["reason"])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM drafts").fetchone()[0], 0)

    def test_regeneration(self):
        self.certify()
        row = dict(self.c, kind="cold", current_text=self.d["draft"], quoted=None)
        feedback = []
        def generate(prompt, data):
            if "steer" not in data:
                return self.fake(prompt, data)
            feedback.append(list(data["attempts"]))
            return dict(self.d, draft=["how does it handle edge cases?", "is there a calendar export?",
                                       "can teams share local holidays too?"][len(feedback)-1])
        with patch.object(self.redraft, "_open_candidate", return_value=(row, None)), patch.object(
                self.redraft, "_drop", return_value=(True, "ok")) as drop, patch.object(g,"pi_json",generate):
            ok, reason = self.redraft.redraft_reply(row["tweet_id"], steer="try another angle",
                    rules_dir=ROOT / "rules", log_path=self.root / "log")
            self.assertTrue(ok, reason)
            self.assertIn("generic model", feedback[1][0]["finding"])
            self.assertIn("B:", feedback[2][1]["finding"])
            self.assertEqual(drop.call_args.args[0]["items"][0]["note"], "try another angle")

    def test_schema_and_provenance(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE candidates(tweet_id TEXT PRIMARY KEY, kind TEXT, status TEXT);
            CREATE TABLE drafts(id INTEGER PRIMARY KEY, tweet_id TEXT, created_at TEXT, model TEXT,
                                prompt_sha TEXT, text TEXT, checks_failed TEXT, steer TEXT);
        """)
        tid = self.c["tweet_id"]
        db.execute("INSERT INTO candidates VALUES (?, 'cold', 'new')", (tid,))
        item = dict(tweet_id=tid, draft="uncertified", redraft=True, note="human instruction")
        env = dict(bot="external", ingress="verified_ssh", _CERTS={tid:None})
        now = dt.datetime.now(dt.timezone.utc)
        for area in ("replies", "cold"):
            status, reason, _ = self.imp.convert_item(db, area, env, item, now, None)
            self.assertEqual(status, "rejected")
            self.assertIn("kind" if area == "replies" else "certification", reason)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM drafts").fetchone()[0], 0)
        with patch.object(self.drop, "_matches_target", return_value=False):
            self.doc.update(schema="grok.replies.v1", items=[item])
            self.assertRaises(self.drop.Refused, self.send)
        c = dict(self.c, redraft=True)
        g.certify(self.d, c, self.tones, g.STORE)
        item["draft"] = self.d["draft"]
        env[self.imp._CERTS] = g.verify_envelope(dict(items=[item]))
        # A sweep can start before certification. Audit the exact insertion time.
        self.assertEqual(self.imp.convert_item(db, "cold", env, item, now, None)[0], "accepted")
        self.assertEqual(db.execute("SELECT steer FROM drafts").fetchone()[0], "human instruction")
        with patch.object(self.exporter, "open_ro", return_value=db):
            cards = self.exporter.cold_audit(None, now.isoformat())
        self.assertEqual(cards[0]["certification"], env[self.imp._CERTS][tid])
        self.assertGreater(dt.datetime.fromisoformat(cards[0]["draft_at"]), now)
        self.assertEqual(list(audit.audit(cards, g.records(), 0, g.STORE)), [])

    def test_revocation(self):
        tid = self.c["tweet_id"]
        for stage in ("A", "B", "C"):
            self.certify()
            h = g.gh.reply_hash(self.item)
            card = dict(kind="cold", tweet_id=tid, draft_model="spoof", certification=h,
                        draft_text=self.d["draft"], draft_at=dt.datetime.now(dt.timezone.utc).isoformat())
            original = g.review
            def reject(k, payload):
                if k == stage:
                    raise ValueError("unsuitable response")
                return original(k, payload)
            d = dict(self.d, thoughts_explored=1) if stage == "A" else self.d
            with patch.object(g, "review", reject):
                self.assertRaises(ValueError, g.certify, d, self.c, self.tones, g.STORE)
            event = list(g.records())[-1]
            self.assertEqual((event["stage"], event["reply_hash"]), (stage,h))
            self.assertRaises(ValueError, g.verify_envelope, self.doc)
            self.assertRaises(ValueError, g.verify_push, [self.d], {tid:self.c}, self.tones, g.STORE)
            self.assertEqual(list(audit.audit([card], g.records(), 0, g.STORE)), [tid])
            during = dict(card, draft_at=dt.datetime.now(dt.timezone.utc).isoformat())
            self.certify()
            with self.subTest(revoked_at_import=stage):
                self.assertEqual(list(audit.audit([during], g.records(), 0, g.STORE)), [tid])
            g.verify_envelope(self.doc)
            self.assertEqual(list(audit.audit([card], g.records(), 0, g.STORE)), [])

    def test_unbound_failure_revokes_prior(self):
        self.certify()
        self.assertRaises(ValueError, g.certify, self.d, self.c, {}, g.STORE)
        self.assertEqual(list(g.records())[-1]["reply_hash"], g.gh.reply_hash(self.item))
        self.assertRaises(ValueError, g.verify_envelope, self.doc)

    def test_fillers(self):
        separated = "this actually looks sick .. Astra is actually changing the gaming scene forever"
        item = g.bind(dict(self.d, draft=separated), self.c, self.tones)
        g.gate_a([item], [self.c], self.tones)
        for stage in ("B","C"):
            self.assertIn("rhythm_warning", g.payload(stage, item, self.c, self.tones))
        self.assertRaises(ValueError, g.gate_a, [dict(item, draft="this actually really helps")],
                          [self.c], self.tones)

    def test_tone(self):
        tid = self.c["tweet_id"]
        for tones in ({}, {tid:dict(replies=[])}, self.evidence(self.c, age=43201),
                      self.evidence(dict(self.c,text="other"))):
            self.assertRaises(ValueError, g.bind, self.d, self.c, tones)
        c = dict(self.c, replies=1)
        for row in [dict(text="fake"), dict(text="fake", id=tid, direct=True)]:
            self.assertRaises(ValueError, g.bind, self.d, c, self.evidence(c,[row]))
        hand = self.root / "hand"
        self.assertIn("needs", cold.record_hand_tone(tid, "nice tone", hand, 1))
        evidence = dict(candidate=c, reader="Ali", replies=[dict(text="great", id="123", direct=True)])
        cold.record_hand_tone(tid, "short praise", hand, 1, evidence=evidence)
        g.bind(self.d, c, json.loads(hand.read_text()))

    def test_hand_testimony(self):
        tid = self.c["tweet_id"]
        c = dict(self.c, replies=1)
        sample = dict(text="great work", id="123", direct=True)
        hand = self.root / "hand"
        for delta in [dict(reader="x"), dict(direction="a b"), dict(replies=[dict(sample, text="x")]),
                      dict(replies=[sample, dict(sample, id="124")])]:
            entry = dict(reader="Ali", direction="short praise", replies=[sample], replies_on_post=1)
            entry.update(delta)
            result = cold.record_hand_tone(tid, entry["direction"], hand, 1, evidence=dict(entry, candidate=c))
            self.assertIn("invalid evidence", result)
            self.assertFalse(hand.exists())
            signed = g.capture(c, entry, "authorized_hand_read", dt.datetime.now(dt.timezone.utc).isoformat())
            self.assertRaises(ValueError, g.check_tone, c, {tid:signed})

    def test_duplicate_explanations(self):
        for stage in ("B", "C"):
            payload = dict(parent=self.c["text"], draft=self.d["draft"])
            if stage == "B":
                payload["context"] = {}
            review = self.fake("", payload)
            g.gh.validate(stage, review, self.d["draft"])
            for check in list(review["checks"].values())[:2]:
                check["reason"] = "Every requirement has been fully satisfied."
            with self.assertRaisesRegex(ValueError, "repeated explanation"):
                g.gh.validate(stage, review, self.d["draft"])

    def test_signed_and_safe(self):
        self.assertNotIn("reviewer", inspect.signature(g.certify).parameters)
        key = self.root / "test.key"
        key.write_bytes(os.urandom(32))
        key.chmod(0o600)
        with patch.dict(os.environ, REPLY_GATE_KEY_FILE=str(key)):
            self.tones = self.evidence(self.c)
            self.certify()
            self.send()
            rec = g.gh.read(self.path)
            rec.pop("hmac")
            g.gh.write(self.path, rec)
            self.assertRaises(ValueError, g.gh.verify, g.STORE, self.item)
            event = json.loads(g.AUDIT.read_text())
            event["status"] = "FAIL"
            g.AUDIT.write_text(json.dumps(event))
            self.assertRaises(ValueError, list, g.records())
            key.chmod(0o644)
            self.assertRaises(ValueError, g.gh.signed, "audit", {})
        alias = self.root / "alias"
        alias.symlink_to(g.STORE, target_is_directory=True)
        self.assertRaises(OSError, g.gh.read, alias / self.path.name)
        self.assertRaises(OSError, g.gh.write, alias / "new", {})
        self.assertFalse((g.STORE / "new").exists())

    def test_weak_evidence(self):
        for delta in [dict(evidence="a"), dict(reason="looks good"), dict(reason="")]:
            review = self.fake("", {"context":{}})
            review["checks"][g.gh.CHECKS["B"][0]].update(delta)
            self.assertRaises(ValueError, g.gh.validate, "B", review, self.d["draft"])

    def test_backfill(self):
        nodes = json.loads(learn.GRAPH.read_text())["nodes"]
        by_id = {n["id"]:n for n in nodes}
        self.assertIn("without getting judged for low views", by_id["voice:2133886343105175698"]["text"])
        self.assertIn("API key", by_id["voice:2120228188261355917"]["text"])
        for tid in ("2133886343105175698","2133884544654901528","2127520452885258647"):
            self.assertEqual(by_id["stance:"+tid]["status"], "active")
        for tid in ("2126955289291162055","2127038018364018763"):
            self.assertTrue(any(n.get("parent")==tid and n.get("scope")=="global" for n in nodes))
        self.assertTrue(any(n.get("parent") == "2132504012784386559" and n.get("scope") == "topic"
                            and n["topics"] == ["deepseek"] for n in nodes))
        self.assertTrue(learn.CREDENTIAL.search("token=" + "a"*25))
        self.assertFalse(learn.CREDENTIAL.search("leak your API key"))
        self.assertTrue(learn.classify("without getting judged for low views", ["views are rising"])[1].endswith("views"))
        self.assertEqual(dict(learn.parent_texts(dict(parents={"1":dict(text="parent")},
                         threads={"1":[dict(id="2",text="child")]}))), {"1":"parent","2":"child"})

    def test_retrieval_recall(self):
        self.assertEqual(len(list(check_retrieval.measure())), 29)
        for text in ("named each bot of", "in those directions", "go in", "talk to", "test with"):
            self.assertTrue(graph.fragment(text), text)
        self.assertFalse(graph.fragment("which model did you try?"))

    def test_live_review_shapes(self):
        base = Path(__file__).parent
        results = json.loads((base / "results.json").read_text())
        for group, filename in (("dev", "cases.json"), ("holdout", "holdout.json")):
            cases = json.loads((base / filename).read_text())
            for case, result in zip(cases, results[group], strict=True):
                for stage, review in result["reviews"].items():
                    if result[stage] == "PASS":
                        g.gh.validate(stage, review, case["draft"])

    def test_budget(self):
        path = self.root / "stress.json"
        rules = [dict(type="rule", status="active", topics=["global"], scope="global", text="🚀"*i)
                 for i in range(1,201)]
        path.write_text(json.dumps(dict(nodes=rules,edges=[])))
        result = g.query(self.c, path=path)
        self.assertLessEqual(len(graph.active_context(result).encode()),7500)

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
