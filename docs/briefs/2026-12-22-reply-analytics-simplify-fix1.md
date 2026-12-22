# Final polish after simplification (ADV-Final #1, #2, #3)

Three small real transaction fixes from ADV-Final (R-Final-DB PASS, R-Final-Job PASS; zero authorizer issues).

Two disjoint file tasks. One fresh Pi DeepSeek V4.1 Flash fixer per file. No tests, selfchecks, commits, pushes, CHANGELOG edits, live DB or browser access.

## SF1 · `scripts/db.py` (ADV-Final #1, #3)

1. **`init(conn)` v57 and v58 migration blocks (`scripts/db.py:2234-2281`, ADV-Final #3):**
   In BOTH `if v < 57:` and `if v < 58:`, release any stale managed read snapshot before acquiring the `BEGIN IMMEDIATE` write lock, and restore a managed transaction on rollback if lost:
   ```python
   managed = getattr(conn, "autocommit", None) is False
   if managed and conn.in_transaction:
       conn.execute("COMMIT")
   conn.execute("BEGIN IMMEDIATE")
   try:
       ...  # existing version re-read + DDL + PRAGMA user_version = 57 / 58
       if managed:
           conn.commit()
       elif conn.in_transaction:
           conn.execute("COMMIT")
   except BaseException:
       if managed:
           if conn.in_transaction:
               conn.rollback()
           else:
               conn.execute("BEGIN")
       elif conn.in_transaction:
           conn.execute("ROLLBACK")
       raise
   ```
2. **`save_reply_analytics` (`scripts/db.py:2697-2777`, ADV-Final #1):**
   Guard against a lost transaction in `managed` (`autocommit=False`) mode (e.g. after an earlier `RAISE(ROLLBACK)`):
   ```python
   if managed:
       if not conn.in_transaction:
           conn.execute("BEGIN IMMEDIATE")
   elif not conn.in_transaction:
       conn.execute("BEGIN IMMEDIATE")
       started_tx = True
   else:
       conn.execute("SAVEPOINT sp_reply_batch")
       use_sp = True
   ```
   And in `except BaseException:`:
   ```python
   if managed:
       if conn.in_transaction:
           conn.rollback()
       else:
           conn.execute("BEGIN")
   elif started_tx and conn.in_transaction:
       conn.execute("ROLLBACK")
   elif use_sp and conn.in_transaction:
       conn.execute("ROLLBACK TO SAVEPOINT sp_reply_batch")
       conn.execute("RELEASE SAVEPOINT sp_reply_batch")
   raise
   ```
3. **Offline fixture in `_reply_analytics_selfcheck()` (append after F17 Fixture K):**
   - **SF1 concurrent managed-mode v57 upgrade fixture (`if sys.version_info >= (3, 12):`):** Build a WAL scratch DB stamped `PRAGMA user_version = 57` with `reply_analytics` and `idx_cand_posted_tweet` already present (committed and closed). Open managed connection A (`sqlite3.connect(path, autocommit=False)`) and read `PRAGMA user_version` (`== 57`, holding a deferred WAL read snapshot). Open connection B (`connect(path)`) which runs `init(B)` and commits v58, then close B. Now call `init(A)`: assert it succeeds without `SQLITE_BUSY_SNAPSHOT`, `A.execute("PRAGMA user_version").fetchone()[0] == 58`, and `A.in_transaction` is True. Close A in `finally`.

## SF2 · `scripts/ideas.py` (ADV-Final #1, #2)

1. **`bookmarks_job` analytics block (`scripts/ideas.py:1334-1365`):**
   - Assign `saved_ana` ONLY after explicit `COMMIT` succeeds and reset `saved_ana = 0` / `saved_reply = 0` in their `except` handlers (ADV-Final #2).
   - Start `BEGIN IMMEDIATE` whenever `not conn.in_transaction` (including managed mode after a prior `RAISE(ROLLBACK)`), and in both `except` handlers restore `conn.execute("BEGIN")` if `managed and not conn.in_transaction` (ADV-Final #1):
     ```python
     if isinstance(ana_rows, list) and ana_rows:
         managed = getattr(conn, "autocommit", None) is False
         try:
             if not conn.in_transaction:
                 conn.execute("BEGIN IMMEDIATE")
             n_ana = db.save_post_analytics(conn, ana_rows, now)
             if not managed and conn.in_transaction:
                 conn.execute("COMMIT")
             saved_ana = n_ana
         except Exception as exc:   # analytics must never cost the bookmarks save
             saved_ana = 0
             ana_note = type(exc).__name__
             if managed:
                 if conn.in_transaction:
                     conn.rollback()
                 else:
                     conn.execute("BEGIN")
             elif conn.in_transaction:
                 conn.execute("ROLLBACK")
         try:
             saved_reply = db.save_reply_analytics(conn, ana_rows, now)
         except Exception as exc:   # reply analytics must never cost bookmarks or originals
             saved_reply = 0
             reply_note = type(exc).__name__
             if managed:
                 if conn.in_transaction:
                     conn.rollback()
                 else:
                     conn.execute("BEGIN")
             elif conn.in_transaction:
                 conn.execute("ROLLBACK")
     ```
2. **Offline fixtures in `_bookmarks_selfcheck()` (append after `j2_autocommit_false.db`, before `# B16 separation`):**
   - **SF2 Fixture 1 (`j2_managed_raise_rollback.db`, `if sys.version_info >= (3, 12):`, ADV-Final #1):** Initialized scratch DB with 1 original + 2 synced replies, `BEFORE INSERT ON post_analytics` trigger executing `RAISE(ROLLBACK, 'post failure')`, and `BEFORE INSERT ON reply_analytics WHEN NEW.tweet_id = <reply2>` trigger executing `RAISE(ABORT, 'reply failure')`. Reopen with `sqlite3.connect(path, autocommit=False, timeout=30)` (`row_factory = sqlite3.Row`) + observer `db.connect(path)`. Run `bookmarks_job`; assert `r["status"] == "ok"`, `r["analytics"] == {"answers": 3, "saved": 0, "note": "IntegrityError", "reply_note": "IntegrityError"}`, `conn.in_transaction` is True, and observer sees 0 `post_analytics` rows, **0 `reply_analytics` rows**, and 1 `runs` row `"ok"` with non-null `finished_at`. Close both in `finally`.
   - **SF2 Fixture 2 (`j2_deferred_fk_commit_fail.db`, `if sys.version_info >= (3, 12):`, ADV-Final #2):** Initialized scratch DB with 1 original, parent table `sf2_p(id INT PRIMARY KEY)`, child table `sf2_c(pid INT REFERENCES sf2_p(id) DEFERRABLE INITIALLY DEFERRED)`, and `AFTER INSERT ON post_analytics` trigger inserting `(999)` into `sf2_c`. Reopen with `sqlite3.connect(path, autocommit=True, timeout=30)` (`row_factory = sqlite3.Row`), run `PRAGMA foreign_keys = ON`, run `bookmarks_job` with the 1 original. Assert `r["status"] == "ok"`, `r["analytics"] == {"answers": 1, "saved": 0, "note": "IntegrityError"}`, `not conn.in_transaction`, and 0 `post_analytics` rows. Close in `finally`.
