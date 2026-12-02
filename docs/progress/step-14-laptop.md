# Progress log: Step 14, phases A and B on the laptop

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Step 14, phase B on the laptop (2026-11-06)

Aakrisht approved phase A on 2026-11-06, the Docker repair included, and set five items in order: `SPONSOR_ID_KEY`, an independent check of items 3 and 4, the full replay (option A), the Neon estimate redone from the rows as built, and a timed 10 MB copy on Neon. Neon is migrated and the real bootstrap run only after his decisions.

**Housekeeping he asked for.** The renamed Docker folder (`docker-secrets-engine.stale-20261104`) could not be deleted: Windows refuses with error 1920 ("the file cannot be accessed by the system") under Remove-Item, rmdir, fsutil and Python alike. The cause is not established; I will try again after his next restart. Nothing depends on it. `data/warehouse_schema3.duckdb` is kept until the replay passes (item 3).

### Item 1: `SPONSOR_ID_KEY`

Generated as 32 random bytes (256 bits) from Python's `secrets`, written straight into `.env` by a script that neither read nor printed any value. `Secrets().sponsor_id_key` loads it. He backs it up; nothing to commit (`.env` is ignored).

### Item 2: the independent check of items 3 and 4

One reviewer, read-only, against ADRs 0038 and 0042, with 33 deliberate faults (mutants) in a scratch clone outside the repository; the repository was left clean. It ran no census, replay, build or network call. Its verdict: both recorded results stand and nothing is fatal, but nine gaps were fixable. I checked each against the code; all nine hold.

| Finding | Held? | Dealt with |
| --- | --- | --- |
| F1. The replay built offline(F) from the records the live path kept, not those sent, so a record ingest wrongly dropped would vanish from both sides and pass (ADR 0038 defines F by the feed) | Yes. The recorded segment is unaffected: 1,186 sent after the start, 1,186 kept | F is every version posted by the start plus every record sent through the day; a record sent after the start but not kept fails the replay (`c37c7fd` (now `6aaf59b`)) |
| F2. Six mutants of the replay's core survived its tests: F without the pre-start versions, F of the wrong records, the checkpoint read not as a full run, the verdict ignoring features, a NaN-lenient comparison, the feed without its day bound | Yes | New tests drive `run_replay` with the job, the live read and the offline path stood in for, and test the live read, the day bound and NaN against a value (`c37c7fd` (now `6aaf59b`)) |
| F3. The census reads the API's raw values through `API_V2_PATHS`, the table the conversion uses, so a wrong path would be counted as registry changes, with no bound | Yes | Registry causes in one column above 2% of the unchanged trials (and above 100 trials) fail the census; the largest real share is 0.94% (sponsor names). A test checks every shared path on records API v2 returned (`ae57c89` (now `6682107`)) |
| F4. A missing raw_versions row, core-file sponsor name or interventions config row gave a registry cause in three rules, not `NO_RAW` | Yes | Each now gives `NO_RAW`, which fails (`ae57c89` (now `6682107`)) |
| F5. No test had a date, precision or age difference | Yes | Tests in both directions (`ae57c89` (now `6682107`)) |
| F6. A differing trial missing on the second read was set aside and never failed | Yes. 0 in the real run | Missing fails; a trial whose record changed since the pull is still set aside and counted (`ae57c89` (now `6682107`)) |
| F7. With records equal to the API's total, a repeated id could hide a record never pulled | Yes. 0 repeated and 0 unreadable in the real run | A repeated id or an unreadable record fails the census (`ae57c89` (now `6682107`)) |
| F8. A replay without `--checkpoint` reported a pass, and a checkpoint that scored nothing passed | Yes | The replay refuses without a checkpoint, and a checkpoint with nothing scored is a difference (`c37c7fd` (now `6aaf59b`)) |
| F9. Before the cutoff, the bootstrap was held on whatever columns Step 13's file had, which could be none | Yes | Before the cutoff it requires every column but drivers (`c37c7fd` (now `6aaf59b`)) |
| F10. "Every unchanged trial" of ADR 0042: the census covers open or UNKNOWN interventional records only, while the daily pull also converts closed ones | Wording; the scope was flagged in item 3 | Stated here as a scope limit of the census: closed records (terminal statuses, ACTUAL enrollment, why-stopped text) are checked only by the conversion tests and the replay, which feeds them from the warehouse. Adding them to a census at the Neon bootstrap is his choice |
| F11. "1,531 differ in a field a served feature reads" includes 122 trials whose compact row is unchanged | Wording | Corrected: 1,531 trials differ in a source field of the compact row; 1,409 of them have a feature hash apart, and 122 an equal one (title text changed, the title phase the same) |
| F12. "58 served features" against ADR 0038's 54; the seeded 50 is a seeded draw from that day's unchanged trials | Wording | Corrected: the replay compares 58 columns, every non-text feature column of the registry that the offline frame holds. M4's 54 features are among them (the model file's 54 names are all registry columns, and its 55th input is the interval, which no frame holds); the other 4 are computed but not used by M4. The reviewer's reading (interval and index columns) did not hold. The seeded 50 is reproducible for a given set of unchanged trials, not the same 50 trials on another day |

After the fixes, the same 17 surviving mutants (the reviewer's 12 plus my 5 for the new checks) were run against the new tests: 17 of 17 killed. Two of the reviewer's Postgres mutants were inconclusive (its 1,500 s timeout); the one on held columns is among the 17. The full suite with Postgres required: 1,504 passed, none skipped (626.6 s, log `data/logs/suite_phaseB_20261106.log`).

**Decision made without asking (flagged):** the bound of F3 is 2% of the unchanged trials and at least 100 trials. It only adds a failure; the census of 2026-11-04 passes under it.

### Item 3: parity layer 2, the full replay (option A)

Two feeds from 2026-08-28 through 2026-09-25, run one after the other and unattended, from `c37c7fd` (now `6aaf59b`) with the charger in throughout (battery status 2 at each start and end): the feed with run 2026-09-02 missed first, then the feed with no missed run, so the local state left behind is the full feed's. Each starts with the bootstrap dated 2026-08-28 (held to Step 13's file of that date on every column but drivers) and runs the daily job on every weekday, 4 of them full runs. Logs `data/logs/replay_full_missed1_20261106.log` and `replay_full_missed0_20261106.log`; counts in `data/replay_parity/replay_2026-08-28_2026-09-25_missed1.json` and `_missed0.json`.

| Checkpoint | Feed | Trials scored | Population differences | Feature differences (58 columns) | Accepted loss (rows with a feature apart) |
| --- | --- | --- | --- | --- | --- |
| 2026-08-31 (full run) | both | 88,977 | 0 | 0 | 0 |
| 2026-09-01 | both | 87,914 | 0 | 0 | 0 |
| 2026-09-03 (after the missed run) | missed | 87,975 | 0 | 0 | 99 |
| 2026-09-08 | full | 88,085 | 0 | 0 | 0 |
| 2026-09-14 (full run) | missed / full | 88,333 | 0 | 0 | 87 / 0 |
| 2026-09-25 (the cutoff) | missed / full | 88,895 | 0 | 0 | 86 / 0 |

- **Both feeds pass.** Every record sent with a post date after the start was kept (21,821 and 21,945), none was kept without being sent, and no column of the live frame is missing offline.
- **The full feed sent all 21,945 versions posted in the window** (none superseded on its day in these four weeks). With run 2026-09-02 missed, 124 versions were never sent: a trial updated on 2026-09-02 and again before the next run shows only its later version, as a real delta pull would. Those hidden versions put 86 to 99 rows apart between offline on every version and offline on the feed: the accepted loss of ADR 0038, counted and never failed.
- **On 2026-09-25 the live path scores 88,895 trials**, the count of Step 13 at the cutoff, and its state holds 222,706 trials, the count of the bootstrap at the cutoff.
- **Times:** 71.1 and 73.4 minutes per feed (about 2 hours 25 minutes with both), within the estimate of 63 to 71 minutes a feed for the first and 2 minutes past it for the second. Bootstrap 650 and 664 s; full runs 350 to 395 s; other runs 47 to 71 s; a checkpoint's offline side 2 to 6 minutes, growing with the feed.

As instructed, `data/warehouse_schema3.duckdb` (4.1 GB) was deleted after both passed.

### Item 4: the Neon estimate at 12 months, from the rows as built

**Method.** Sizes are measured on local Postgres 16 in two states: the bootstrap at the cutoff (phase A's state, with the display rows of the 222,706 live-state trials pulled from API v2: 217,282 rows, 75.9 MB), and the state after the full replay, four weeks of real daily runs on the same code. Growth per four weeks is what those runs added: 21,945 versions (482 B a row with its indexes), 28,045 history rows (284 B), 6,664 outcome events, 1,247 net new live-state trials, and the markers' growth. It is scaled to 432 days: 67 days from the cutoff to go-live, as in the Step 14 sizing, then 12 months. The arithmetic is in `data/logs/neon_estimate_20261107.json`, from `sizes_cutoff_20261106.json`, `sizes_replay_end_20261107.json` and `growth_replay_20261107.json`.

| Schema | Parts, MB | Total, MB |
| --- | --- | --- |
| `live` | State 104.6 at the cutoff, growth 9.1; versions 163.3; outcome events 21.2; sponsor file 26.6 (two copies as built) and growth 0.7; quarantine 1.2 | 326.7 |
| `serving` | Latest 79.2 (39.7 fresh, doubled by the full runs' rewrites); history 23.8 at the cutoff, growth 123.0, four promotions 101.1 (worst case); markers 33.9, growth 34.9; display rows 82.6 with growth and 4.6 for updates; not scored, reason counts, data status 1.1; stop reasons 4.5 | 488.6 |
| `monitoring` | Score files 16.2 (1.14 MB a month as built); runs 1.8; aggregates 1.4 | 19.5 |
| Catalogs | 32.5 (the Step 14 sizing's figure; 9.5 measured locally) | 32.5 |
| **Total** | | **867.3** |

**Still over the 700 MB line** (167 MB over; 13% headroom against 1 GB), and by more than phase A's rough 717 to 769 MB. What moved it: versions are 482 B a row as built (360 B of row, 109 B of index) against the sizing's 226 B, the latest table doubles under full runs (79.2 MB against 39.7 fresh), the sponsor file holds two copies, and score files are 1.14 MB a month against 0.62. The markers' growth counts their bloat as growth every period, which overstates it. The estimate is cautious in three places: no seasonality, the first live run's gap rows counted at the daily pace, and four promotions that each add a row per trial.

**Options, with their savings** (measured where the item says so; the rest from measured row sizes):

| Option | Saves, MB | Total after, MB | Cost |
| --- | --- | --- | --- |
| 1. `VACUUM FULL` of `serving.trial_scores_latest` and `live.sponsor_file` after each full run | 53.0 (measured locally: 79.2 to 39.6, and 26.6 to 13.2) | 814.3 | An exclusive lock on each table for the rewrite, once a week; the API's cache covers reads. Lock time on Neon not measured |
| 2. On a promotion, history rows only where the score moves by 0.01 or more (Section 12's rule) | up to 101.1 | down to 766.2 | The real saving depends on how far a new model moves scores, unknown until a promotion; likely much less than the bound |
| 3. Retention of `live.study_versions` at 6 months instead of 12 (ADR 0045, export to the laptop first) | 94.1 | 773.2 | An ADR amending ADR 0045's 12 months; versions stay on the laptop for the retrain |
| 3b. The same for history rows, the cutoff's rows kept | 70.9 | 796.4 | The dashboard's risk line would show only the last 6 months beyond its first point |
| 4. Display rows for served trials only (91,599 of 217,282) | 43.7 | 823.6 | Must be checked against every endpoint that names a trial outside the served set before it is chosen |

Combinations: 1 + 3 gives 720.2 MB (still over); **1 + 3 + 4 gives 676.5 MB** (32% headroom); 1 + 3 + 3b gives 649.3 MB; 1 + 3 + 3b + 4 gives 605.6 MB. My recommendation is 1 + 3 + 4, which keeps every history row: option 1 is measured and needs no change to the data, option 3 only moves rows the laptop already keeps, and option 4 drops names no page shows, if the check confirms that. All three are his to decide; each needs code, and options 3 and 4 an ADR.

### Item 5: a timed 10 MB copy on Neon

**Blocked.** `NEON_DATABASE_URL` is not set in `.env` (checked through the `Secrets` class, printing nothing). The probe is written and has not touched Neon: it refuses any host but Neon's direct one, writes 10 MB of synthetic random rows (no dataset row, ADR 0040) into a throwaway table, times two copies, drops the table, checks it is gone and prints timings only. It runs with one command once he sets the direct URL; nothing else on Neon is changed.

**W1 or W2.** Without the measurement, my recommendation stays W1 (one transaction, as built and tested), on one condition: the probe projects the 167.6 MB write at under 10 minutes. The transaction is active for the whole copy, so Neon's 5-minute limit on sessions idle in a transaction (ADR 0058) does not apply; the risk of W1 is a dropped connection during a long copy, which leaves nothing written and is simply run again. If the projection is past 10 minutes, W2.

### Phase B report: the three checks of SPEC.md Section 4

**1. Met, with evidence?** Item 1 done (`SPONSOR_ID_KEY` in `.env`, 256 bits, never printed). Item 2 done: nine fixable findings, all held, all fixed with tests (`ae57c89` (now `6682107`), `c37c7fd` (now `6aaf59b`)); three wording findings corrected here; 17 of 17 mutants killed; full suite 1,504 passed with Postgres required. Item 3 met: both feeds pass with no difference at any of 10 checkpoints. Item 4 done: 867.3 MB, over the line, with options and measured savings. Item 5 blocked (above).

**2. Decisions made without asking:** the census's registry-share bound (2% and 100 trials, item 2); feed order (the missed feed first, so the state left is the full feed's); the estimate's 67-day gap, kept from the Step 14 sizing; counting catalogs at the sizing's 32.5 MB rather than the 9.5 MB measured locally; running `VACUUM FULL` on the local replay tables to measure option 1 (data unchanged, the local database only).

**3. Blocked, skipped or deferred:** item 5 (needs `NEON_DATABASE_URL`, the direct URL); the Docker folder (error 1920, retry after a restart); Neon untouched, as ordered; no API v2 call and no internal endpoint call in this phase. The local database now holds the replay's state at 2026-09-25, not the cutoff bootstrap; the real bootstrap waits for his decisions.

**Verify (PowerShell):**

```powershell
uv run pytest -q -m "slow or not slow"
uv run python -m trialpulse.live.replay_parity --start 2026-08-28 --end 2026-09-25 --miss 2026-09-02 --checkpoint 2026-08-31 --checkpoint 2026-09-01 --checkpoint 2026-09-03 --checkpoint 2026-09-14 --checkpoint 2026-09-25
uv run python -m trialpulse.live.replay_parity --start 2026-08-28 --end 2026-09-25 --checkpoint 2026-08-31 --checkpoint 2026-09-01 --checkpoint 2026-09-08 --checkpoint 2026-09-14 --checkpoint 2026-09-25
```

Each replay takes about 75 minutes and 8 GB with the charger in, and replaces the local database's live state.

## Step 14, phase A on the laptop (2026-11-04)

Aakrisht's phase A, item by item, on this laptop and the local Postgres only (nothing on Neon). His two decisions came first: the seeded test database draws its risks from integers, and the stubs were recorded again once (`b7edd2a` (now `1bf2be1`); the stub test passes here and in CI, 1,410 passed on Linux); the bootstrap writes in one transaction with every row prepared first (W1), timed on the local Postgres first, and if the write to Neon would take more than about 2 minutes, the work stops for him before any switch to W2.

### Phase A report: the three checks of SPEC.md Section 4

**1. Were the acceptance criteria met, with evidence?**

| Item | Asked | Result | Evidence |
| --- | --- | --- | --- |
| 1 | The contract changes of guidance items 10 and 13 with their ADRs, the rebuild, and a guard showing every cohort and feature output unchanged and no registered number moved | **Met** | ADRs 0066 and 0067; two builds, the second "Identical: yes"; the guard finds nothing outside the allowlist (judged by key since its check); the cohort, its UNKNOWN variant, the features and their variant each "Identical: yes", and 93 output files byte-identical but one generated header; every test that holds a registered number passes. Everything else the rebuild changes is listed in the item |
| 2 | The bootstrap streamed as planned, a test that it equals `seed` on a sample, a rehearsal into local Postgres at the cutoff with its time and peak memory, and the day-0 check | **Met** | The 5% sample test passes; on the final code the bootstrap took 647.9 s with a peak of 7,978 MiB (the write 7.7 s), held to Step 13's files on every column, drivers included; the day-0 check finds the live path equal to Step 13 on all 88,895 scored and 2,704 unscored trials (311 s). Logs `data/logs/bootstrap_final_20261105.log` and `dayzero_final_20261105.log` |
| 3 | The census of ADR 0042 on every unchanged trial, with the seeded 50 and its four conditions | **Met** | 145,535 unchanged trials: 1,531 differ in a field a served feature reads, each with a registry-side cause; 0 bugs, 0 titles stating another phase, 0 API texts keeping an HTML comment, 0 breaks of condition 4; the seeded 50 pass |
| 4 | Parity layer 2, the replay through local Postgres, its time estimated first | **Estimated, and a segment run; the full run waits for his choice** | A full-size segment (the bootstrap at 2026-08-28, a full daily run, one checkpoint) took 19.3 minutes with no difference in the population or any of the 58 served features of 88,977 trials. The full layer 2 is estimated at 2.1 to 2.4 hours, past the hour, so it was not run: options A, B and C are in the item |
| All | The suite, and CI | **Clean** | The full suite on the final code with Postgres required: 1,494 passed, none skipped (597 s); ruff, ruff format and mypy clean through pre-commit on every commit. CI on the pushed head (`e140a08` (now `6465066`), run 41944594833): success, 1,481 passed and 13 skipped (the tests that need `data/`) |

**2. Decisions made without asking, flagged with reasons** (each is in its item):

- Item 1: the canonical intervention types stay out of the feature whitelist and need no migration (ADR 0067); `distill --load-table` rather than a relabel; the build's DuckDB cap of 10 GB and 8 threads; Docker Desktop repaired by renaming a folder instead of a factory reset that would have deleted the local Postgres volume; after the check, the enum trimming rule made exactly DuckDB's on both paths.
- Item 2: the day-0 check compares with Step 13's stored files, not the bootstrap's rows; the stream's DuckDB settings; a throwaway `SPONSOR_ID_KEY` in the process only, since none is set; after the check, the bootstrap refuses before it computes and holds no connection while it scores (a Neon risk the check named).
- Item 3: the population of the 2026-11-01 census (open or UNKNOWN interventional records); raw values compared in substance; a bug fails the census in any column but the texts.
- Item 4: the feed as compact rows from the warehouse; the replay in the main local database; a bootstrap dated before the cutoff held on the columns Step 13's file has.

**3. Blocked, skipped or deferred.**

- **For Aakrisht to decide before the Neon phase:**
  1. The bootstrap's write to Neon passes about 2 minutes (167.6 MB: at least 134 s at 10 Mbps). W1 is kept and W2 not started, per his decision 2. Options A (W1 as built), B (time a 10 MB COPY on Neon first, then A or C) and C (W2); recommended B, then A.
  2. The Neon sizing: the built tables' rows put the 12-month estimate at about 717 to 769 MB, past the 700 MB line of 30% headroom. It must be redone with the measured rows before any Neon work, and if the overrun holds, the choices are his.
  3. Parity layer 2's full run: A (2.1 to 2.4 hours, recommended), B (about an hour) or C (about 45 minutes).
  4. `SPONSOR_ID_KEY`, which he must create before the real bootstrap.
- **Deferred:** the gap of ADR 0041 (after phase A, as he ordered); the bulk display pull after every bootstrap (the local display tables are empty now); copying the decisions file of ADR 0034 into the bundle for the runner (SHA-256 recorded in item 2); `data/warehouse_schema3.duckdb` (4.1 GB), kept until his review; the renamed Docker folder, still to delete.
- **A working agreement broken:** the census's first run passed an hour without a cheaper plan proposed first, and failed (item 3). The rerun took 18.4 minutes.
- **Independent checks:** items 1 and 2 had one each, with every finding verified and dealt with (in their items). Items 3 and 4 have only my own mutation tests (13 of 13 mutants of the census, 8 of 8 of the guard, 7 of 7 of the bootstrap); an independent check of them was not run before this report and is his to ask for (it costs a reviewer agent).
- **Not touched:** Neon, as he ordered. API v2 was called at 30 requests a minute or fewer, and the internal history endpoint never.

**Verify (PowerShell), the phase as a whole.** The items list their own commands; these are the ones that show its results on this laptop.

```powershell
uv run pytest -q -m "slow or not slow"
uv run python -m trialpulse.warehouse.compare --old data/warehouse_schema3.duckdb
uv run python -m trialpulse.warehouse.census
uv run python -m trialpulse.live.replay_parity --start 2026-08-28 --end 2026-08-31 --checkpoint 2026-08-31
uv run python -m trialpulse.live.bootstrap --target local --rebuild
uv run python -m trialpulse.live.dayzero --target local
```

The bootstrap needs `SPONSOR_ID_KEY` in `.env`. The replay replaces the local database's live state, and the bootstrap after it puts the cutoff's back. The replay and the bootstrap take about 20 and 11 minutes and about 8 GB each, with the charger in; the census takes about 20 minutes and 160 requests to API v2.

### Item 1: the warehouse contract changes of guidance items 10 and 13, and the rebuild

**What was built.**

- ADRs 0066 (the content hash covers the submitted status) and 0067 (intervention types join the canonical version schema), with their Amendments lines, committed before the code (`e1cbc95` (now `b4c3a31`)).
- The content hash reads the submitted status of ADR 0014 in the place of `overall_status` and `last_known_status`, which both stay in the row (`0bf80c6` (now `1df9188`)).
- The canonical row gains `intervention_types`: one type per distinct (name, type) pair on exact strings, sorted, empty when none, from the interventions config on the dataset path and from `armsInterventionsModule.interventions` on API v2, validated against the registry's 11 types and covered by the hash; warehouse schema version 4 (`0a8b0db` (now `003a25c`)).
- The guard, `trialpulse.warehouse.compare`: two warehouse files compared table by table and column by column, rows matched by key, with an allowlist, printing counts only (`1a2cc13` (now `3900801`)).
- `trialpulse.nlp.distill --load-table` writes Step 6's `stop_reasons` table back after a rebuild from the labels on disk, labeling nothing: a build replaces the whole file (`2fe7fa1` (now `4e8a345`)).
- The build caps DuckDB at 10 GB and 8 threads (`acb3182` (now `536667e`), `4ca9351` (now `5529304`)): uncapped, a spot reading of the main process's private bytes (Get-Process, during the first attempt) found 15.7 GB on this 16 GB laptop; a 4 GB cap failed in the texts step.

**The rebuild, measured** (charger in, Windows throttling opted out; logs in `data/logs/rebuild_schema4_*.log`):

| Step | Result |
| --- | --- |
| Copy of the old warehouse | `data/warehouse_schema3.duckdb`, 4,099,682,304 bytes |
| Build 1 | 408.4 s; "Identical to the previous build: NO", as expected after a schema change; the python processes together peaked at 22.6 GB committed (the main process and its 8 workers), so the page file took part of it. Measured by a scratch sampler that summed the private bytes of every python.exe process every 10 s; its reading of the main process alone failed and is not used |
| Build 2 | 400.5 s; "Identical to the previous build: yes" |
| `stop_reasons` written back | 35,198 rows, as before |
| Guard, old against new | No difference outside the allowlist. `versions.content_hash` differs on 4,444,542 of 4,444,542 rows (allowed: its input changed) and `intervention_types` is new. Every other column is identical in every matched row: 40 in `versions`, 36 in `raw_versions`, 9 in `trials`, 6 in `stop_reasons`, and all 2,889,754 `texts`, so no dataset text changed under ADR 0042's comment-line rule. `build_info`: the schema version and three new keys for the interventions config. Since the check of this item the guard judges `build_info` by key (only `schema_version` and `interventions.*` may change); rerun with that guard (`e9491a5` (now `454c05c`)), the result is the same (`data/logs/rebuild_schema4_guard_bykey.log`) |
| Cohort, cohort (UNKNOWN variant), features, features (UNKNOWN variant) | Each "Identical to the previous build: yes" (31.1, 28.2, 201.8 and 211.6 s). All 93 output files of the cohort, feature and scoring folders are byte-identical to a snapshot taken before the rebuild, except the variant's generated `features.md`, of which only the source line changed: the schema version (3 to 4), and the ClinicalTrials.gov attribution of ADR 0008, which the generator gained in `1438e75` (now `80fd9e7`) (2026-10-26) after the variant was last built (2026-10-22). With the old source line put back, the file reproduces the snapshot's SHA-256 |
| Registered numbers and the suite | The full suite (`-m "slow or not slow"`): 1,414 passed, 22 skipped, and 2 failed: the EDA report's reproduction test, because `docs/eda.md`'s source line names the warehouse's schema version and checksum. Regenerated through its command, only that line changed and every figure came out identical; the EDA tests then pass (22). Every test that holds a registered number to its record (docs/results.md, docs/results_dev.md, the model card, docs/model_statement.json) passes. The Postgres-backed suites with Postgres required (live, API, dashboard, warehouse, scoring): 406 passed. This full run came before the EDA regeneration, after which only the EDA tests ran; the full suite runs again on the final commit of phase A |

**Everything else the rebuild changes.**

- `docs/data_audit.md`: the source line (schema version 4, the new checksum), a line for the interventions config (19 files, 9,401,447 rows, a list for 3,843,841 versions), `build_info` 34 to 37 rows, and "versions identical to the previous version but for their own dates" 878,496 to 858,638 (19.77% to 19.32%): intervention types are now a loaded column, so 19,858 versions that changed only their interventions no longer count as unchanged.
- `docs/features.md`, the variant's `features.md` and `docs/eda.md`: the source line.
- Every content hash stored outside the warehouse is now a schema-3 hash: every row of Step 13's score files (for example 88,895 of 88,895 at the cutoff and 64,098 of 64,098 on 2019-06-30) and every row of the local serving tables (88,895 latest, 88,895 history, 2,704 not scored). Each stored hash was found among the old warehouse's hashes of that trial. (A first count, joined to the old warehouse's versions, read 88,898 and 64,099: versions of one trial that differ only in their dates share a hash, so the join counted a few rows twice. The figures here are the files' and tables' own row counts.) The bootstrap regenerates the cutoff's scores, dated the cutoff, with the feature hash of ADR 0037 (decision 2) as content_hash (item 2), and Neon starts empty.

**Decisions made without asking (flagged).**

1. The canonical `intervention_types` stays out of the feature whitelist: the design features keep reading the interventions config itself (ADR 0020), so no feature changes, and no Alembic migration is needed, since no Postgres table holds canonical rows (ADR 0037). Both are written into ADR 0067.
2. `distill --load-table` is a new option rather than `--label-all`, which would relabel through the API cache and could rewrite the labels file whose SHA-256 the registered H3 analysis names.
3. The DuckDB cap of 10 GB and 8 threads in the build: a resource setting that does not change the output (the guard and the second build show it).
4. **Docker Desktop was repaired.** After the laptop restarted at 19:36, Docker Desktop's backend crashed on start: it could not move aside a dead socket file from 31 October in `%LOCALAPPDATA%\docker-secrets-engine`, which Windows reports as inaccessible (error 1920), and it offered only Quit or Reset to factory defaults. A reset would have deleted the local Postgres volume, so instead I quit it and renamed that folder to `docker-secrets-engine.stale-20261104` (reversible). Docker Desktop then started, and the local Postgres came up healthy with its data. The renamed folder can be deleted once Windows lets go of the file.

**Files touched.** `b7edd2a..970cf9e` (now `1bf2be1..7919712`), 25 files: `SPEC.md` (two Amendments lines); `docs/adr/0066-the-content-hash-covers-the-submitted-status.md` and `docs/adr/0067-intervention-types-join-the-canonical-version-schema.md` (new); `docs/data_audit.md`, `docs/eda.md`, `docs/features.md`, `docs/progress.md`; `src/trialpulse/contracts/versions.py`, `src/trialpulse/features/registry.py`, `src/trialpulse/live/contract.py`, `src/trialpulse/live/export.py`, `src/trialpulse/live/pull.py`, `src/trialpulse/nlp/distill.py`, `src/trialpulse/warehouse/audit.py`, `src/trialpulse/warehouse/build.py`, `src/trialpulse/warehouse/compare.py` (new); `tests/contracts/test_versions.py`, `tests/features/conftest.py`, `tests/live/test_contract.py`, `tests/nlp/test_distill.py`, `tests/warehouse/conftest.py`, `tests/warehouse/test_build.py`, `tests/warehouse/test_compare.py` (new), `tests/warehouse/test_migrations.py`, `tests/warehouse/test_parity.py`. After the check (`e9491a5` (now `454c05c`), `6baa094` (now `e6e5df7`), `893776f` (now `79442bf`)): `src/trialpulse/warehouse/compare.py`, `src/trialpulse/contracts/versions.py`, `docs/adr/0067-...`, `tests/warehouse/test_compare.py`, `tests/contracts/test_versions.py`, `tests/features/test_intervention_lists_on_the_warehouse.py` (new).

**The check of this item** (an independent agent, read-only, with mutation testing on a scratch clone; 7 findings, none fatal; each verified before acting):

| Finding | What was done |
| --- | --- |
| The guard allowlisted the whole `build_info` table, so a change in any other key (the dataset revision, a row count) would have passed unseen | Fixed (`e9491a5` (now `454c05c`)): the allowlist names keys of a statistics table as `table[pattern]`; the default allows `schema_version` and `interventions.*` only, and any other key that differs, appears or disappears is outside it. Guard rerun: the same result |
| Three mutations of the guard survived its tests (`<>` for `IS DISTINCT FROM`, `EXCEPT` for `EXCEPT ALL`, a whole-row comparison of no column) | Fixed (`e9491a5` (now `454c05c`)): tests for a NULL that becomes a value and for a changed and a repeated row; 8 of 8 mutants of the guard now fail its tests (my own run, scratch) |
| ADR 0067 claimed a dataset-to-API parity test of the 13 features that no test computed | Reworded to say what is tested, and a slow laptop test now holds the canonical lists equal to the lists the feature build reads, for all 4,444,542 versions (3 s; a perturbed copy of 5 lists is caught) (`893776f` (now `79442bf`)) |
| A tab or a line break around an enum was trimmed on the API v2 path (Python's `strip`) but not on the dataset path (DuckDB's `trim`) | Fixed (`6baa094` (now `e6e5df7`)): the Python rule strips exactly what DuckDB's `trim` strips, the Unicode space separators, tested on every code point of the Basic Multilingual Plane. The warehouse build, which uses the SQL rule, is unchanged, so no rebuild; no row of the pinned revision was affected |
| This record lacked its files, its deferred items and how the memory peak was measured | Added |
| The variant's `features.md` change was misdescribed | Corrected above |
| "Schema-4 hashes" for the bootstrap's scores contradicted ADRs 0066 and 0037 | Corrected above |

One more error, mine, which the check repeated by rerunning the same scratch script: the row counts of the stale hashes (88,898 and 64,099), corrected above.

**Blocked or deferred.** Nothing is blocked. Left as they are: Step 13's score files keep their schema-3 hashes (they are Step 13's record; the bootstrap rewrote the local serving tables in item 2); `data/warehouse_schema3.duckdb` (4.1 GB) stays until Aakrisht's review as the guard's old side; the renamed Docker folder is still to delete.

**Verify (PowerShell).**

```powershell
uv run python -m trialpulse.warehouse.build
uv run python -m trialpulse.warehouse.build
uv run python -m trialpulse.nlp.distill --load-table
uv run python -m trialpulse.warehouse.compare --old data/warehouse_schema3.duckdb
uv run python -m trialpulse.cohort.build
uv run python -m trialpulse.cohort.build --unknown-as-stop
uv run python -m trialpulse.features.build
uv run python -m trialpulse.features.build --variant unknown_as_stop
uv run pytest -q -m "slow or not slow"
```

The second build must print "Identical to the previous build: yes", the guard "Differences outside the allowlist: none", and each cohort and feature build "Identical to the previous build: yes".

### Item 2: the bootstrap command, its rehearsal at the cutoff and the day-0 check

**What was built.**

- **`seed` in two parts** (`7727b49` (now `e4a9bc2`)): `seed_trial` makes one trial's wide row, markers and daily states from its own versions, and `sponsor_pass` runs the sponsor file over every trial's daily states one calendar month at a time, from the five fields the pass reads. `seed` is now a wrapper over the two, so its tests keep their meaning. A new test holds the monthly pass to one `advance` call over every state, at four dates of the synthetic registry.
- **The W1 write** (`e5b3084` (now `35517d6`)): `store.start_bootstrap` takes the lease in a transaction of its own; `store.prepare_bootstrap` makes every row with no transaction open (the wide rows, the amendment markers and the cutoff's scores as COPY text made by psycopg's `FileWriter` and sent nowhere, the sponsor file's bytes, the reason counts); `store.load_bootstrap` renews the lease and sends those prepared rows in one transaction, then ends the run as succeeded. `serving.first_rows` gives the rows `publish` writes into empty tables, and `reasons.counts_from_files` lets the bootstrap load the reason counts in its transaction.
- **`daily.score_day`** (`2978284` (now `f2f09f1`)): what a run scores on its date, publishing nothing; `publish_day` calls it and publishes as before. `champion_model` can read the ADR 0034 decisions from Step 13's result file.
- **The command `trialpulse.live.bootstrap`** (`9c595f5` (now `c92af7d`)), streamed as planned: one DuckDB query (2 GB, 4 threads, spilling to `data/duckdb_tmp`) streams the versions in (trial, post date, version) order with their titles and the warehouse's `intervention_types`, 50,000 rows a fetch; each row becomes a compact row (`contract.compact_row`); each trial goes through `seed_trial` as soon as its last version is read; its daily states are kept as tuples of shared values; `sponsor_pass` then runs month by month. Before that it regenerates the cutoff's scores and drivers through Step 13's `score()` on the rebuilt warehouse and refuses to write if any trial, risk, driver or reason differs from Step 13's files of that date (ADR 0040, item 2); after it, the scores' content hashes become the wide rows' feature hashes. It refuses on a GitHub runner, without `SPONSOR_ID_KEY`, at another migration head, and over any live row unless `--rebuild`. A failure is reported by stage, type and SQLSTATE only, as for the daily job.
- **The day-0 check `trialpulse.live.dayzero`** (`c2c47a1` (now `2444150`)), below.

**Tests.** In CI: the streamed seed equals `seed` on the synthetic registry (batches of 1, 37 and 100,000 rows, so batches end inside trials; and on a chosen subset of trials); the refusal under `GITHUB_ACTIONS` and without `SPONSOR_ID_KEY`; on Postgres, the write receives bytes and plain values only and succeeds with every preparing function (`_wide_values`, `file_values`, `copy_payload`, `SponsorFile.to_bytes`, `serving.first_rows`, `compact_drivers`, `history_rows`, `feature_hash`, `compact_row`, `seed_trial`, `sponsor_pass`, `predict`) replaced by one that fails; a broken copy rolls the whole write back and the same prepared rows succeed on a retry; a bootstrap refuses over a served row unless it rebuilds; the copied scores equal what `publish` writes into empty tables; the day-0 check finds no difference against the in-memory engine's scores and finds a moved risk, a changed driver and a missing trial.

**The laptop check of the stream.** `tests/live/test_bootstrap_sample.py` (slow, skipped without `data/`): on the seeded 5% sample (`hash(nct_id || ':bootstrap-sample-2026-11-04') % 20 = 0`: 30,087 trials, 224,871 versions), the streamed result equals `seed` on the same versions read at once by a query of its own (wide rows, markers, and the sponsor file byte for byte), and its sponsor file equals the file of one `advance` call over every state. Passed in 53 s.

**The rehearsal, measured** (2026-11-05, from `c2c47a1` (now `2444150`), into the local Postgres at migration head 0006 with `--rebuild`, charger in, Windows throttling opted out; log `data/logs/bootstrap_rehearsal_20261105.log`). `SPONSOR_ID_KEY` is not set in `.env`, so the rehearsal used a throwaway key (32 random bytes) in that process's environment only, never written to a file; the local sponsor ids are therefore a rehearsal's, and the real bootstrap needs Aakrisht's key (ADR 0044).

| Stage | Seconds | Process memory after the stage (MiB): private, peak private, peak working set |
| --- | --- | --- |
| The cutoff's scores and drivers regenerated through Step 13's `score()` and held to Step 13's files | 307.7 | 1,945; 7,946; 5,672 |
| The streamed seed (4,444,542 versions in 89 batches, 604,583 trials, 4,430,501 daily states) | 289.4 | 3,267; 7,946; 5,672 |
| The wide rows' feature hashes onto the scores, and the reason counts | 0.6 | 3,413; 7,946; 5,672 |
| Every row prepared, no transaction open | 29.2 | 2,542; 7,946; 5,672 |
| **The write, one transaction** | **6.4** | 2,558; 7,946; 5,672 |
| **Total** | **633.9** (10.6 minutes) | **Peak: 7,946 MiB private (commit; 8.3 GB), 5,672 MiB working set**, both reached in the scores stage (the process's own counters, `GetProcessMemoryInfo`) |

Held to Step 13's files before anything was written: 88,895 scored trials on both sides, none on one side only, every column equal (as-of date, true and served landmark index, flag, both risks with a largest difference of 0.0, model name and version, drivers); 2,704 unscored trials, all equal with their reasons. Only the content hashes differ, by design (Step 13's are canonical schema-3 hashes, the bootstrap's the feature hashes of ADR 0037).

Written: 222,706 wide rows (the trials that can still be scored or counted), 222,706 marker rows, 88,895 latest scores, 88,895 history rows (`first_score`), 2,704 unscored trials, the sponsor file (51,785 sponsor keys over 604,352 trials, 1,369 states posted on the cutoff date and queued for the first daily run; 231 trials appear only in that queue), 3,942 reason-count rows (32,144 labeled early stops) and one succeeded bootstrap run.

| Table | Rows | Sent (COPY bytes) | Stored (`pg_total_relation_size`) |
| --- | --- | --- | --- |
| `live.trial_state` | 222,706 | 94,201,091 | 104,570,880 |
| `serving.amendment_markers` | 222,706 | 15,172,038 | 33,849,344 |
| `serving.trial_scores_latest` | 88,895 | 30,117,701 | 39,665,664 |
| `serving.trial_score_history` | 88,895 | 15,138,395 | 23,814,144 |
| `serving.trials_not_scored` | 2,704 | 298,010 | 638,976 |
| `live.sponsor_file` | 1 | 12,669,526 | 13,213,696 |
| `serving.reason_counts` | 3,942 | not counted (plain inserts) | 434,176 |
| **Total** | | **167,596,761** | **216,186,880** |

**The write to Neon passes about 2 minutes: Aakrisht's decision, and no switch to W2.** At 167.6 MB on the wire, the transfer alone takes 134 s at 10 Mbps (140.5 s with the local write's 6.4 s) and 670 s at 2 Mbps (676.8 s). These are lower bounds: a Free-plan Neon compute does the server's work more slowly than the laptop, and TLS, the protocol and the reason-count inserts are outside the 167.6 MB. Any uplink under about 11 Mbps passes 2 minutes. My estimate of 2026-11-04 (about 90 MB, about 1.5 minutes) left out the scores (45.6 MB) and underestimated the wide rows (94 MB, not 61). Per his decision 2, the bootstrap stays W1 and I did not start W2. Nothing in the rest of phase A writes to Neon, so items 3 and 4 went ahead. Options for his decision, which the Neon phase needs:

| | A. W1 as built | B. Measure the real uplink first, then A or C | C. W2: chunked transactions |
| --- | --- | --- | --- |
| What | One transaction, 167.6 MB | Before the Neon bootstrap, one timed COPY of about 10 MB of the prepared rows into a temporary table on Neon, rolled back; A if the full write would stay under about 5 minutes, else C | Wide rows and markers in transactions of about 20,000 rows, the lease renewed in each (ADR 0060); the scores, the sponsor file and the succeeded run last, in one short transaction |
| Risk | A dropped connection rolls everything back and the bootstrap reruns (10.6 minutes here plus the write). Neon's 5-minute limit ends sessions idle in a transaction, not a running COPY (ADR 0058) | One small write to Neon before the bootstrap, which needs his approval | New code and a partly written state between transactions, which the lease and `--rebuild` must handle |
| Cost | None | About a minute, plus his approval to touch Neon | About a day with tests |

Recommendation: B, then A unless the measured uplink makes the write pass about 5 minutes. B's timed COPY measures the uplink and Neon's server work together.

**The day-0 check** (`uv run python -m trialpulse.live.dayzero --target local`, from `c2c47a1` (now `2444150`), 281 s, log `data/logs/dayzero_local_20261105.log`): the daily job's own scoring stage (`daily.score_day`, a full run, nothing published) on the live state the bootstrap wrote, against Step 13's stored files (never the bootstrap's regenerated rows): 88,895 scored and 2,704 unscored trials on both sides, none on one side only; every column equal, both risks with a largest difference of 0.0, all drivers equal, all reasons equal. The live path's 91,599 content hashes equal the served rows the bootstrap wrote. "day-0 check: the live path equals Step 13 on every trial, risk and driver", exit code 0.

**Found by the rehearsal: the Neon sizing of Step 14 used smaller rows than the built tables.** These are fresh tables at the cutoff on local Postgres 16, so no bloat yet:

| Part | Step 14 sizing (12 months) | Measured per row | Measured rows, scaled to the sizing's row counts |
| --- | --- | --- | --- |
| `live.trial_state` | 61.0 MB | 469.8 B (420 B of row, 32 B of index) | 111.1 MB at the sizing's 236,565 rows after a year |
| `serving.amendment_markers` | 12 MB | 152.1 B | 33.9 MB now, more as the arrays grow |
| `serving.trial_score_history` | 153.2 to 174.9 MB for 879,000 to 1,058,000 rows | 268.3 B (184 B of row, 72 B for its two indexes) | 235.8 to 283.9 MB |

Together these add about 155 to 181 MB to the 12-month estimate of 551 to 573 MB, which would put it at about 706 to 754 MB (corrected after the check: I had written 157 to 183 and 708 to 756). The check found more inputs that move it both ways: the scaled history already holds the first live run's rows, which the sizing also counts as a separate 10 MB part, and the 1.4 MB of columns the sized row left out are now in the measured row; but the sponsor file is 13.2 MB a copy (the sizing allows about 6 MB a copy for up to two), the latest table is 446.7 B a row fresh against the 382 B the sizing doubles, the markers are not scaled to the year-end row count, and update bloat on the state and markers is not counted. Its net figure is about 717 to 769 MB: past the 700 MB line of 30% headroom, though under the 1 GB cap. This is a rough scaling, not a new sizing. The sizing must be redone with the measured rows before any Neon work; if it confirms the overrun, the choices are his (for example a narrower history row or index, an earlier retention, or a different headroom through an ADR). I changed nothing.

**Decisions made without asking (flagged).**

1. The day-0 check compares the live path with Step 13's stored files, not with the rows the bootstrap regenerated, so it is not circular.
2. The stream's DuckDB runs at 2 GB and 4 threads with 50,000-row fetches; resource settings that do not change the result (the sample test holds the stream to `seed`).
3. The rehearsal used a throwaway `SPONSOR_ID_KEY`, as the phase's rules allow, because none is set.
4. The reason counts are inserted as plain rows, so their bytes are not in the sent total (about 0.4 MB stored).

**Files touched.** `970cf9e..c2c47a1` (now `7919712..2444150`), 13 files: `src/trialpulse/live/bootstrap.py`, `src/trialpulse/live/dayzero.py` (new); `src/trialpulse/live/daily.py`, `src/trialpulse/live/reasons.py`, `src/trialpulse/live/seed.py`, `src/trialpulse/live/store.py`, `src/trialpulse/scoring/serving.py`; `tests/live/test_bootstrap.py`, `tests/live/test_bootstrap_sample.py`, `tests/live/test_bootstrap_write.py`, `tests/live/test_dayzero.py`, `tests/live/test_seed.py` (new); `tests/live/test_daily.py`.

**Blocked or deferred.** Blocked on Aakrisht: the choice of write for Neon (above), and `SPONSOR_ID_KEY`, which he must create before the real bootstrap (ADR 0044). Deferred to the Neon phase: the sizing, redone with the measured rows and the inputs above; the bulk display pull after the bootstrap (a rebuild empties `serving.trial_display` and `serving.sponsors`, which only `trialpulse.live.display` fills, so the local tables are empty now and need it before any dashboard work); and the decisions file of ADR 0034 with the bundle: the daily job reads `data/scoring/champion/step13_checks.json`, which does not exist yet, and the bundle's registration for the runner must copy Step 13's result file, `data/results/checks/step13_checks.json` (SHA-256 `dae12abb...cbe9a928`, the file the day-0 check validated), byte for byte. The local Postgres now holds the rehearsal's state (bootstrap run 1), not Step 13's serving rows.

**Verify (PowerShell).** The bootstrap needs `SPONSOR_ID_KEY` in `.env` (32 random bytes as hex) and the charger in (about 11 minutes, about 8 GB at its peak).

```powershell
uv run pytest -q tests/live
uv run pytest -q -m slow tests/live/test_bootstrap_sample.py
uv run python -m trialpulse.live.bootstrap --target local --rebuild
uv run python -m trialpulse.live.dayzero --target local
```

The bootstrap must print the held-to-Step-13 counts with no difference but the content hashes, and the day-0 check must end with "day-0 check: the live path equals Step 13 on every trial, risk and driver".

**The check of this item** (an independent agent, read-only, with mutation testing on a scratch clone; 8 findings, none fatal; each verified before acting):

| Finding | What was done |
| --- | --- |
| No test ran the command's own flow (the lease, prepare before the transaction, the one transaction, the failure line, the refusals) | Fixed (`d6e9e84` (now `a250e7b`)): Postgres tests of `run_bootstrap` with Step 13's scoring stood in for; the 7 mutants the check named fail them (my own run) |
| Three mutants survived: no renewal first in the write, a rebuild that keeps other runs' rows, a rebuild that keeps the data-status columns | Fixed (`d6e9e84` (now `a250e7b`)): the rebuild test checks both, and a write whose lease was taken over must stop before its first row |
| A rebuild empties the display tables and nothing said so | The module text and the command's last line now say the display pull follows every bootstrap (`d6e9e84` (now `a250e7b`)); deferred above |
| The day-0 test missed a dropped `flagged` column and an empty unscored side, and made its expected unscored rows with the function under test | Fixed (`2439c00` (now `4a0d206`)) |
| The sizing finding's sum was off, and it missed inputs both ways | Corrected above; the conclusion holds and is firmer |
| The decisions file the runner will read does not exist, and nothing ties it to the one the day-0 check validated | Deferred above, with the file's SHA-256 |
| Wording: the hashes stage, MiB, the queued states | Corrected above |
| The Neon figures are lower bounds | Said above |

One risk the check named but could not test without Neon, a connection left silent for the 5 minutes of the scores stage, is removed: the bootstrap now checks first on a short connection, computes the scores with none held, then takes the lease (`d6e9e84` (now `a250e7b`)). Since that changed the command after its rehearsal, the rehearsal and the day-0 check run again on the final commit of phase A.

### Item 3: the census of ADR 0042 on every unchanged trial

**What was built.** `trialpulse.warehouse.census` (`364b46b` (now `fc069dc`), fixed in `e47b548` (now `39ab466`)): it pulls every open or UNKNOWN interventional record of API v2 at 30 requests a minute, converts each as the live pull does (scrubbed, `canonical_from_api_v2`, the canonical contract) in 6 worker processes, and compares every unchanged trial (the record's last update posted date equals the date of the trial's last version in the warehouse) column by column. Each difference gets its column's rule from ADR 0042. In a field a served feature reads (the sources of the compact row), the raw values must differ: a registry change made without a new version, counted with its cause. They are read again from API v2 by id, and from `raw_versions`, the pinned core files and the interventions config, and compared in substance (HTML entities decoded, enums without their form, dates parsed). The same raw value with another canonical value is a bug. The status goes by the submitted status (ADR 0066), the sponsor by the raw name and class, the titles by the phase they state, the intervention types by the raw pairs. Summary, eligibility and why-stopped texts are counted by cause. Condition 4 is also checked on real records, through both sources' compact rows under a throwaway key. Counts only; records are held in memory only. Tests on the synthetic warehouse against a fake API cover every rule and failure; 13 of 13 mutants fail them.

**The run** (2026-11-05, from `e47b548` (now `39ab466`), charger in; log `data/logs/census_20261105_run2.log`, counts in `data/census/census_2026-11-04.json`): API v2 data as of 2026-11-04, dataset v2026.09.26, 1,102 s.

| | Count |
| --- | --- |
| Records pulled (161 pages; the API counted the same) | 160,194 |
| Unchanged trials | **145,535** |
| Later on the registry, behind the warehouse, not in the warehouse | 10,794; 390; 3,475 |
| Records quarantined on the API path | 0 |
| Unchanged trials with no difference | 134,148 |
| Differing only in the registry's UNKNOWN label, or in fields no feature reads | 9,856 |
| Differing in a field a served feature reads | 1,531 |
| **Failing differences** (a bug, a title phase moved, an unreadable raw value) | **0** |

| Column | Differences, by cause |
| --- | --- |
| Sponsor key (and name) | Another name 1,374; the class changed under the same name 2 (the name also: the same name but for case or punctuation 6) |
| Lead sponsor class; organization class | The value changed 27; 40 |
| Official title; brief title | Case only 113; 78, and letters or digits 2; 1, all with **the same title phase** |
| Intervention types | The interventions changed 2 |
| Overall status and last known status | The registry's UNKNOWN label only, the submitted status equal: 9,866 |
| Brief summary; eligibility (counted, never failed) | 57 (case or punctuation 22, letters or digits 35); 75 (21, 54) |

**The four conditions of ADR 0042.**

1. `normalize_text` drops a Markdown line that is only an HTML comment: 0 differing API texts still hold an HTML comment. On 2026-11-01, 288 fields differed for that reason.
2. Every field a served feature reads matches but for registry changes made without a new version: each of the 1,531 trials has a counted cause, with **0 bugs** (the same raw value giving another canonical value) and **0 titles stating another phase**.
3. Summary and eligibility differences are counted by cause and fail nothing: 57 and 75. The 2026-11-01 census expected about 133 after the comment fix; 132 remain.
4. A difference in a field no feature reads never makes a version, a history row or a `record_change`: the test of `tests/live/test_daily.py:278`, and on real records all 9,856 trials that differ only in such fields have equal feature hashes on both sources (and all 134,148 without a difference). 0 breaks.

**The seeded 50** (a draw of 50 unchanged trials with the project's seed): 2 differ, one by a sponsor rename (a feature field, with its cause) and one by the UNKNOWN label; 0 failing differences; condition 4 holds on all 50. The literal criterion of Step 14, "identical canonical rows", would have stopped on those 2 for registry-side causes, as ADR 0042 foresaw.

**A working agreement broken, reported.** The first run converted every record in one process (about 14 ms a record). It ran 62 minutes and then stopped on an HTTP error the message did not name, losing everything it held. I had estimated about 12 minutes from the 2026-11-01 census, which converted in 6 worker processes, without measuring this command first, and did not propose a cheaper plan before it passed an hour. The likely cause of the error is the second read of the differing records at 500 ids a request, against the 200 the 2026-11-01 census used. The fix converts in 6 worker processes while the pull goes on, reads 200 ids a request, prints progress every 20 pages, and names the path and HTTP status of a failed request (never its query, which holds trial ids). The rerun took 18.4 minutes.

**Decisions made without asking (flagged).**

1. The population is every open or UNKNOWN interventional record of API v2: the population of the 2026-11-01 census, on which ADR 0042 and its estimate of about 12 minutes rest. Closed trials are outside it; their fields go through the same mapping.
2. Raw values are compared in substance, not in their source's form (the dataset's HTML entities, enum spellings and parsed dates against API v2's JSON). Without that, a format difference would pass as a registry change and could hide a bug.
3. A bug fails the census in any column but the texts, not only in fields a feature reads: stricter than condition 2.
4. The seeded 50 are drawn with the project's seed (42), salted `census-50`.

**Files touched.** `src/trialpulse/warehouse/census.py` and `tests/warehouse/test_census.py` (new).

**Blocked or deferred.** Nothing is blocked. ADR 0042 runs the census at the bootstrap; this run is phase A's, and it runs again at the bootstrap of the Neon phase.

**Verify (PowerShell).** About 20 minutes and 160 requests to API v2.

```powershell
uv run pytest -q -m "slow or not slow" tests/warehouse/test_census.py
uv run python -m trialpulse.warehouse.census
```

The census must end with "Census: passes".

### Item 4: parity layer 2, the replay through local Postgres (estimated; the full run waits for Aakrisht)

**What was built.**

- `trialpulse.live.replay_parity` (`7b94b3f` (now `2e40eeb`), fixed in `3337790` (now `3ccf72c`) and `43cfcf6` (now `b4650bd`)). It bootstraps the local Postgres at a start date, then runs the daily job's own code (`daily.run_daily`) on every weekday through an end date, but the missed ones. Its pull is replaced by a feed from the warehouse: for every trial with a version posted in the run's window, its latest version posted by the run's date (of several on one day, the last), made a compact row as the bootstrap makes them. On each checkpoint it compares the live path's features of every scored trial, read from the live tables as a full run reads them, with the offline path (Step 13's code) on the warehouse's versions of the feed F: every version posted by the start, then the records the live path kept. The population and every served feature must be exact. The accepted loss (offline on every version against offline on F) is counted apart. It runs on the laptop and the local Postgres only, and never calls API v2.
- Four openings for it, each a default that leaves today's behaviour as it is (`67d5c29` (now `08069fa`)): `run_daily(fetch=...)` in place of its pull, `day_features` (the feature part of `score_day`), `run_bootstrap(day=...)` dated before the cutoff (the command stays at the cutoff), and `prepare_sources(only_versions=...)`. A test shows that fed the records the API path converts, the job writes what it writes from the API, display rows aside.
- A bootstrap dated before the cutoff is held to Step 13's file of that date on the columns the file has (`3337790` (now `3ccf72c`)): Step 13 wrote drivers into the cutoff's file only, and the first measured run stopped on that after its scores stage. At the cutoff, drivers stay required.

**The segment measured** (2026-11-05, from `3337790` (now `3ccf72c`), charger in; log `data/logs/replay_measure_20261105_run2.log`):

| Part | Seconds |
| --- | --- |
| The bootstrap at 2026-08-28, held to Step 13's file of that date (drivers aside) | 654.4 |
| The daily run of 2026-08-31, a full run (88,977 trials scored with drivers; 1,186 records kept) | 348.9 |
| The checkpoint of 2026-08-31: live features 9.1, offline on the feed 78.0, offline on every version 63.5 | 150.6 |
| **Total** | **1,157 (19.3 minutes)** |

At the checkpoint (a Monday after a weekend, and the month's last day): 88,977 scored trials on both paths, **no difference in the population, none in any of the 58 served features**, and an accepted loss of 0 rows (no version was hidden in this window). The run ends `"passes": true`.

**The estimate of the full layer 2** (ADR 0038: no misses, one run in 30 missed, and the gap of ADR 0041, on dates across a month end, a weekend and a landmark):

- A daily run that is not full was not measured. I estimate 60 to 90 s: about 1,700 trials rescored a day (records that changed and trials that passed a landmark) with drivers at about 13 ms a trial, plus the ingest, the sponsor pass and the writes.
- One feed from 2026-08-28 to the cutoff is 20 run days, 4 of them full (a full run is due every 7 days): 11 minutes of bootstrap, 23 of full runs, 16 to 24 of daily runs, and 5 checkpoints at 2.5 minutes, so **63 to 71 minutes**. Two feeds (no misses, and one run missed) take **2.1 to 2.4 hours**.
- The gap of ADR 0041 needs the later dataset read, which comes after phase A.

That passes about an hour, so it was not run. Options for his decision:

| | A. The full plan | B. Two one-week feeds | C. One two-week feed with a missed run |
| --- | --- | --- | --- |
| Feeds | 2026-08-28 to 2026-09-25, once with every run and once with 2026-09-02 missed | 2026-08-28 to 2026-09-04, the same two ways | 2026-08-28 to 2026-09-11, with 2026-09-02 missed |
| Covers | Both feeds of ADR 0038; 4 weeks of accumulation with 4 full runs; the month end, 4 weekends, landmarks every day | Both feeds; the month end, a weekend, one full run each | A late record after a missed run; the month end, two weekends, two full runs; no feed without a miss |
| Time | 2.1 to 2.4 hours | about 1 hour | about 45 minutes |

Recommendation: A, run unattended with the charger in. It is machine time, and accumulation over weeks is what layer 2 is for: ADR 0038 rejected Parity A because "a bug that shows on day 30 passes". B if he wants it within the hour.

**Decisions made without asking (flagged).**

1. The feed is made from the warehouse's versions as compact rows, as the bootstrap makes them, not as API v2 JSON. The API mapping is layer 4, the census; layer 2 tests what the live path does with its records over time.
2. The replay runs in the main local database and replaces its live state, rather than in a database of its own. The bootstrap at the cutoff, run again on the final commit of phase A, restores it.
3. A checkpoint compares the live features with offline(F) on the live side's keys, as layer 1 does, and compares the two populations apart.

**Files touched.** `src/trialpulse/live/replay_parity.py` and `tests/warehouse/test_replay_parity.py` (new); `src/trialpulse/live/daily.py`, `src/trialpulse/live/bootstrap.py`, `src/trialpulse/features/build.py`; `tests/live/test_daily.py`, `tests/live/test_bootstrap_write.py`.

**Blocked or deferred.** The full layer 2 waits for his choice (A, B or C). The gap of ADR 0041 comes after phase A.

**Verify (PowerShell).** The replay takes about 20 minutes and about 8 GB at its peak; charger in.

```powershell
uv run pytest -q tests/warehouse/test_replay_parity.py tests/live/test_daily.py
uv run python -m trialpulse.live.replay_parity --start 2026-08-28 --end 2026-08-31 --checkpoint 2026-08-31
```

The replay must end with `"passes": true`.

## Laptop work before the deployments (2026-11-04)

Aakrisht's four items, in his order, each committed and pushed on its own.

### 1. The API's error classification (`34ba2af` (now `30bb3be`))

`api/db.py`'s `unreachable()` compared the exact class name of the driver's error with `OperationalError` and `InterfaceError`, so psycopg's `ConnectionTimeout`, a subclass, was answered 500 instead of 503. On Windows a refused connection takes about 2 seconds, so the 2-second connect timeout fires first. It now uses `isinstance`, and a new test builds `ConnectionTimeout`, `OperationalError`, `InterfaceError` and `ProgrammingError` directly, so CI checks it without depending on timing. The search for other checks on an exception's exact class name found one more: `ingest/history.py` matched `GatedRepoError` by name. It now uses `isinstance`, and its test raises the real class. The other uses of `type(exc).__name__` only write messages.

On this laptop `test_a_database_that_does_not_wake_answers_503_with_the_notice` now passes. `test_the_stubs_are_the_apis_answers` still fails here, for a second cause: `tests/api/seed.py` draws risks with `random.betavariate`, which goes through the platform's maths library, so five values differ in their last digit between Windows and Linux (for example 0.04200977414275519 in the stubs against 0.04200977414275518 here, in two area landscapes). The stubs were not re-recorded, as instructed; this needs Aakrisht's decision (below). The API, dashboard and ingest suites: 131 passed, 1 failed (that test).

### 2. Approvals recorded (`af81cb3` (now `299f70a`))

The nine decisions of the fixes session are approved, and the API runs on Render's free web service (ADR 0065, amending Section 13 and Step 15), recorded under "Review of Steps 14 to 16, and its fixes" below.

### 3. Leftover remote branches deleted

Each was an ancestor of `origin/main` before deletion: step-14-cloud `8ec67d8` (now `6065582`), step-14-fixes `8905c07` (now `64fda34`), step-14-last `5ceb3d4` (now `5415d98`), step-14-16-fixes `17d89db` (now `cab3cb0`), step-15-cloud `542d2e3` (now `07b4083`), step-16-cloud `047ecb3` (now `d241546`), readme-cloud `dd9d38a` (now `931ec1e`), readme-fixes `ed710b7` (now `d141ab5`). Only `main` remains on origin.

### 4. The bootstrap measured on real data (nothing built, nothing written to any database)

A seeded 5% sample of trials (`hash(nct_id || ':bootstrap-sample-2026-11-04') % 20 = 0`: 30,087 of 604,583 trials, 224,871 versions, a scale of 19.76 to all 4,444,542 versions), read from the warehouse, converted with the project's own `contract.compact_row`, and seeded at the cutoff with `live.seed.seed`. Charger in, Windows throttling opted out. Scripts in the session scratchpad.

| Phase | Time on the sample | Extrapolated to all versions | Python heap on the sample | Extrapolated |
| --- | --- | --- | --- | --- |
| Read versions, titles and intervention types into dicts | 23.8 s | about 470 s (an upper bound: the text join scans every text whatever the sample) | 972 MB, 4.3 KB a version | about 19 GB |
| Convert to compact rows | 8.3 s (0.037 ms a version) | about 165 s | 465 MB, 2.1 KB a row; 1,225 MB while both are held | about 9.2 GB; about 24 GB while both are held |
| `seed` | 3.3 s (0.015 ms a version) | about 66 s | 26 MB more for its output: 11,084 wide rows, their markers, a 938 KB sponsor file | about 0.5 GB |

The process's peak working set, 4.4 GB, came from DuckDB's 4 GB memory limit during the read, not from `seed`.

**Against the review's estimate of about 6 GB:** the compact rows alone come to about 9.2 GB, because real rows are about 2.1 KB each in Python, and holding the canonical rows while converting them all at once would pass 20 GB. As written, the bootstrap cannot run on this 16 GB laptop. The time is not a problem: about 12 minutes in all.

**Two checks behind the plan, on the same sample:**

- The sponsor pass fed month by month (256 calls of `SponsorFile.advance`, 3.6 s) gives the same sponsor file, byte for byte, as the single call `seed` makes (digest `d77713c1fd1a` both ways, the same 75 states queued for the cutoff day). The pass therefore does not need all states at once in sort order.
- The five fields the pass reads, kept per state as a tuple, cost 88 bytes a state beyond the values they share, about 0.4 GB for the 4.43 million states with repeated strings interned (a dict of the same fields costs 192 bytes, about 0.85 GB).

**The streaming plan.** Compute with no transaction open, then write:

1. One DuckDB query (memory limit 2 GB) streams the versions in `(nct_id, post date, version)` order with the titles and the intervention types joined, fetched 50,000 rows at a time and converted as they come. A trial is finished before the next one starts (the longest has 1,506 versions), so no more than one batch and one trial are held.
2. Each trial goes through the per-trial part of `seed`, unchanged: its wide row (if it keeps one) and its markers are kept, about 0.5 GB for about 222,000 trials; its daily states are kept as interned tuples of the five fields, about 0.4 GB.
3. The sponsor pass then runs month by month over the states in date order, as measured.
4. `seed` becomes a wrapper over the two parts, so its tests keep their meaning, and a new test holds the streamed result equal to `seed` on the synthetic registry. The sample above is the laptop check.

Estimated peak about 3 to 4 GB (2 GB of it DuckDB's limit), and about 13 to 15 minutes. The write is the open question, because nothing may be written to Neon yet. The seeded state is about 90 MB on the wire: about 61 MB of wide rows, 12 MB of markers and about 19 MB of sponsor file (scaled from the sample's 938 KB).

| | W1: one transaction, as ADR 0045 says now | W2: transactions of 20,000 rows |
| --- | --- | --- |
| What | `load_bootstrap` as it is: every row and the file in one transaction, all computed first | Wide rows and markers in transactions of 20,000 rows each (about 6 MB, seconds each at 10 Mbps, under 30 s at 2 Mbps), the lease renewed in each (ADR 0060); the sponsor file and the succeeded bootstrap row last, in one short transaction |
| Atomic | Yes: a failure rolls back and the write is retried from the computed state | No: a partial load is possible, but the daily job refuses to run without the succeeded bootstrap row, and a rerun starts with `rebuild` |
| Duration | About 90 MB in one transaction: about 1.5 minutes at 10 Mbps, about 6 at 2 Mbps. The session is busy, not idle, so the 5-minute idle limit applies only if the client stalls | Every transaction seconds long |
| Cost | No change | An amendment to ADR 0045's "loads in one transaction", and a few dozen lines |

**Recommendation: W1, measured first.** It keeps ADR 0045 and atomicity, and the idle limit is not at risk while the client only sends. Before Neon, the write is timed on the local Postgres at the cutoff's size (with `data/` only), and the laptop's upload to Neon is estimated from it. If the load could pass about 2 minutes, W2 is the fallback. That is Aakrisht's call (decision 2 below).

### Decisions for Aakrisht

1. **The stub test on Windows.** (a) Round the seeded risks in `tests/api/seed.py` (for example to 6 decimals) so the seeded database is the same on every platform, and re-record the stubs once (recommended: the check stays exact). (b) Compare floats in the stub test within a relative tolerance of 1e-12 (no re-recording, but it loosens an exact check). (c) Leave it: CI on Linux passes, and the test fails on Windows only.
2. **The bootstrap's write.** W1 measured first (recommended), or W2.
