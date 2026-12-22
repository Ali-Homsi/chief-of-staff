# Simplify transaction wrappers in `db.py` and `ideas.py` (Ali approved)

Ali approved stripping out the synthetic `sqlite3.set_authorizer` savepoint/probe scaffolding and returning `scripts/db.py` and `scripts/ideas.py` to clean, idiomatic `x-creation` code while keeping every real bug fix (schema 58, v7 missing `candidates.posted_tweet_id` repair, `BEGIN IMMEDIATE`, `PRAGMA count_changes=ON` row drain, upfront row normalization, `is_reply IS NOT 1` veto, `isolation_level=None`, and Python 3.12+ `autocommit=True/False` support).

Two disjoint file tasks. One fresh Pi DeepSeek V4.1 Flash implementer per file. No tests, selfchecks, commits, pushes, CHANGELOG edits, live DB or browser access.

## S1 · `scripts/db.py`

1. **Imports:** Remove `import itertools` (no longer needed).
2. **`init(conn)` v57 and v58 migration blocks (`scripts/db.py:2235-2285`):**
   - Keep the real F4 fix (`if not _has_col(conn, "candidates", "posted_tweet_id"): ALTER TABLE ...` before `CREATE INDEX IF NOT EXISTS idx_cand_posted_tweet`).
   - Keep clean `managed = getattr(conn, "autocommit", None) is False` handling (`BEGIN IMMEDIATE` + `conn.execute("COMMIT")` / `conn.execute("ROLLBACK")` for non-managed, `conn.commit()` / `conn.rollback()` for managed). Remove the extra `if conn.in_transaction: raise ...` authorizer-ignore check if not needed (or keep it — keeping a 1-line check is harmless; simplest is standard `if managed: conn.commit() elif conn.in_transaction: conn.execute("COMMIT")`).
3. **Replace `_REPLY_SP_SEQ`, `_verify_sp_rollback_only`, `_revert_savepoint_verified`, and `save_reply_analytics` with one clean, idiomatic `save_reply_analytics(conn, rows, now: datetime | None = None) -> int`:**
   - Remove `_REPLY_SP_SEQ`, `_verify_sp_rollback_only`, and `_revert_savepoint_verified`.
   - Normalize and validate all `rows` into `prepared: list[dict]` BEFORE starting any SQLite transaction (prevents any generator/iterator callback from interleaving with SQLite writes; returns `0` immediately if `not prepared`):
     ```python
     def save_reply_analytics(conn, rows, now: datetime | None = None) -> int:
         """One reply_analytics row per (tweet_id, local day) from post_main.py's content parse. rows: dicts
         (non-dict rows skipped) with a tweet_id (5-25 digits) and at least one REPLY_ANALYTICS_FIELDS key as a
         non-negative int, clamped to <= 10**12 (sqlite raises OverflowError on an int >= 2**63, and one bad value
         must never fail the caller's run); non-int values (str, float, bool) and negatives are dropped, missing or
         invalid fields bind as NULL. Other keys ignored, rows with no valid id or no valid metric skipped. A write
         lands only when the id is not a known original (own_tweets.is_reply IS NOT 1) and is either a known reply
         (own_tweets.is_reply = 1) or a posted candidate (candidates.posted_tweet_id with status='posted'). One
         atomic conditional INSERT OR REPLACE per input: a later read the same day overwrites. The whole batch is
         one transaction: commit on success, roll back on any exception, re-raise. Returns rows written."""
         now = now or datetime.now(timezone.utc)
         day, stamp = local_day(now), utc_iso(now)
         prepared: list[dict] = []
         for row in rows:
             if not isinstance(row, dict):
                 continue
             tid = str(row.get("tweet_id") or "")
             if not tid.isdigit() or not 5 <= len(tid) <= 25:
                 continue
             vals = {f: min(row[f], 10**12) for f in REPLY_ANALYTICS_FIELDS
                     if isinstance(row.get(f), int) and not isinstance(row.get(f), bool) and row[f] >= 0}
             if not vals:
                 continue
             params = {"tweet_id": tid, "day": day, "taken_at": stamp}
             for f in REPLY_ANALYTICS_FIELDS:
                 params[f] = vals.get(f)
             prepared.append(params)
         if not prepared:
             return 0
         sql = (
             "INSERT OR REPLACE INTO reply_analytics"
             " (tweet_id, day, taken_at, impressions, likes, bookmarks, reposts, replies,"
             " profile_visits, follows, detail_expands, link_clicks, engagements, shares)"
             " SELECT :tweet_id, :day, :taken_at, :impressions, :likes, :bookmarks, :reposts, :replies,"
             " :profile_visits, :follows, :detail_expands, :link_clicks, :engagements, :shares"
             " WHERE NOT EXISTS ("
             " SELECT 1 FROM own_tweets WHERE tweet_id = :tweet_id AND is_reply IS NOT 1"
             " )"
             " AND ("
             " EXISTS (SELECT 1 FROM own_tweets WHERE tweet_id = :tweet_id AND is_reply = 1)"
             " OR EXISTS ("
             " SELECT 1 FROM candidates WHERE posted_tweet_id = :tweet_id AND status = 'posted'"
             " )"
             ")"
         )
         written = 0
         managed = getattr(conn, "autocommit", None) is False
         started_tx = False
         use_sp = False
         try:
             if not managed and not conn.in_transaction:
                 conn.execute("BEGIN IMMEDIATE")
                 started_tx = True
             elif not managed:
                 conn.execute("SAVEPOINT sp_reply_batch")
                 use_sp = True
             for params in prepared:
                 cur = conn.execute(sql, params)
                 if cur.description is not None:
                     cur.fetchall()
                 if cur.rowcount and cur.rowcount > 0:
                     written += cur.rowcount
             if managed:
                 conn.commit()
             elif started_tx and conn.in_transaction:
                 conn.execute("COMMIT")
             elif use_sp:
                 conn.execute("RELEASE SAVEPOINT sp_reply_batch")
         except BaseException:
             if managed:
                 if conn.in_transaction:
                     conn.rollback()
             elif started_tx and conn.in_transaction:
                 conn.execute("ROLLBACK")
             elif use_sp and conn.in_transaction:
                 conn.execute("ROLLBACK TO SAVEPOINT sp_reply_batch")
                 conn.execute("RELEASE SAVEPOINT sp_reply_batch")
             raise
         return written
     ```
4. **Offline selfchecks in `_reply_analytics_selfcheck()`:**
   - **KEEP** all real fixtures:
     - D1 fresh schema 58, v57 upgrade (objects absent & present), CHECK constraints
     - D2 validation/clamping/bad-input cases (with F1 invalid-ID seeds)
     - D3 identity matrix, original saver contract, clock/overwrite/second-day/reopen, trigger-abort rollback atomicity
     - F4 minimal v7 DB without `candidates.posted_tweet_id` upgrading to v58 and saving a reply
     - F9 `isolation_level=None` trigger-abort rollback atomicity
     - F11 Fixture B (`PRAGMA count_changes=ON` drain)
     - F15 Fixture F (`autocommit=True` on Python 3.12+ visible immediately to observer)
     - F17 Fixture K (v57 upgrade on Python 3.12+ `autocommit=True`)
     - One clean generator-failure fixture (replacing F15 Fixture D): generator yields one eligible reply then raises `RuntimeError("boom")` -> `RuntimeError` propagates, `not conn.in_transaction`, 0 `reply_analytics` rows (proving upfront normalization leaves zero writes!).
   - **REMOVE** the synthetic `set_authorizer` fixtures: F11 Fixture A, F13 Fixture C, F15 Fixtures D (part 2) & E, F17 Fixtures G/H/I/J, F19 Fixtures L/M/N/O.
   - Leave `SCHEMA`, `SCHEMA_VERSION = 58`, `REPLY_ANALYTICS_FIELDS`, `save_post_analytics`, and all D1b `SCHEMA_VERSION` / future-59 assertions completely untouched.

## S2 · `scripts/ideas.py`

1. **Simplify `bookmarks_job` analytics block (`scripts/ideas.py:1290-1695`):**
   - Remove `dirty = False`, `db_file = ""`, `_is_closed`, `_probe_dirty`, `_revert_savepoint_verified`, `_probe_tx_rollback`, `_probe_named_savepoint`, `_run_isolated_saver`, and the `DirtyTransaction` close/reopen recovery block.
   - Replace the analytics save section with clean, idiomatic sibling `try/except` blocks matching the rest of `bookmarks_job`:
     ```python
     ana = scanned.get("analytics") if scanned else None
     ana = ana if isinstance(ana, dict) else {}   # a non-dict analytics value must not raise here
     ana_rows = ana.get("rows")
     saved_ana, ana_note = 0, None
     saved_reply, reply_note = 0, None
     if isinstance(ana_rows, list) and ana_rows:
         managed = getattr(conn, "autocommit", None) is False
         try:
             if not managed and not conn.in_transaction:
                 conn.execute("BEGIN IMMEDIATE")
             saved_ana = db.save_post_analytics(conn, ana_rows, now)
             if not managed and conn.in_transaction:
                 conn.execute("COMMIT")
         except Exception as exc:   # analytics must never cost the bookmarks save
             ana_note = type(exc).__name__
             if managed:
                 if conn.in_transaction:
                     conn.rollback()
             elif conn.in_transaction:
                 conn.execute("ROLLBACK")
         try:
             saved_reply = db.save_reply_analytics(conn, ana_rows, now)
         except Exception as exc:   # reply analytics must never cost bookmarks or originals
             reply_note = type(exc).__name__
             if managed:
                 if conn.in_transaction:
                     conn.rollback()
             elif conn.in_transaction:
                 conn.execute("ROLLBACK")
     detail["analytics"] = {"answers": ana.get("answers"), "saved": saved_ana,
                            **({"note": ana_note} if ana_note else {}),
                            **({"reply_saved": saved_reply} if saved_reply > 0 else {}),
                            **({"reply_note": reply_note} if reply_note else {})}
     ```
   - Remove the `not dirty and` guards from `acc_rows`, `aud`, and both `db.finish_run(...)` calls, restoring the original direct `db.finish_run(conn, run_id, status, detail, error=res["stopped"])` / `say(...)` / `return {"status": status, **detail}` flow cleanly!
2. **Offline selfchecks in `_bookmarks_selfcheck()`:**
   - **KEEP** all real fixtures (and all pre-existing B16/T4 assertions untouched):
     - J1 mixed success (original + synced reply + account + audience + content)
     - J1 posted-before-sync reply (new-only likes)
     - J1 zero replies keeping exact old dict shape
     - J2 raising `save_reply_analytics` after successful original
     - J2 raising `save_post_analytics` after uncommitted partial write (rollback clears leaked `post_analytics` row, reply still saves independently)
     - F16 Fixture C (`j2_autocommit.db`, Python 3.12+ `autocommit=True`)
     - F18 Fixture E (`j2_autocommit_false.db`, Python 3.12+ `autocommit=False`)
     - Note: fix the date base variable of `j2_autocommit.db` (`d_j2ac = d_j2_post + timedelta(days=1)`) and `j2_autocommit_false.db` (`d_j2af = d_j2ac + timedelta(days=1)`) since the removed intermediate fixtures defined `d_j2b2` / `d_j2d`!
   - **REMOVE** all synthetic `set_authorizer` fixtures between the J2 post-exception assertions and `# B16 separation` (F7 runs 1-4, F8 dual deny, F10 runs 1-2, F12 release deny, F14 release deny from start, F16 Fixtures A & B, F18 Fixture D, F20 Fixtures F & G).
   - Keep `# B16 separation` (`assert "playwright" not in sys.modules`, `assert "post_main" not in sys.modules`, `conn.close()`) intact right at the end.
