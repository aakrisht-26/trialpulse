# Progress log: Step 14, Neon, the gap read and go-live

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Unattended run of 2026-11-10 (afternoon): doc fixes, nightly runs, backups, parity 5a, screenshots, the Step 17 plan

Aakrisht possibly away; each item independent, the most conservative reversible choice taken where he would be asked (recorded under each item). Read-only on Neon, nothing deployed, no scheduled task registered, no change to app/, daily.yml or GitHub secrets.

### 1. Doc fixes

The README and this file said the daily job and the API were live since 2026-11-09; the first run on Neon (a manual dispatch of `daily.yml`, run 3) and the API's go-live were on 2026-11-08, so both read 2026-11-08 now. `docs/deploy.md` Part 2 names the repository `aakrisht-26/trialpulse`, branch `main`, `app/Home.py`, Python 3.12, the secret line `API_URL = "https://trialpulse-api.onrender.com"`, and a scored and an unserved id for the check; Part 3 states the real state (API live, the measurement in ADR 0065, `daily.yml` enabled since 2026-11-08) instead of "keep daily.yml disabled" (`705497e` (now `040243a`)).

### 2. The nightly runs since go-live

`gh run list --workflow daily.yml`: 6 runs since 2026-11-08, all succeeded (2 manual dispatches, 4 scheduled). `monitoring.pipeline_runs` on Neon, read in a read-only session:

| GitHub run (start, UTC) | Trigger | Neon run | Kind | Data date | Records fetched | Versions added | Quarantined | Rescored | Duration |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 11-08 12:33 | dispatch | 3 | full | 2026-11-06 | 6,132 | 3,787 | 0 | 88,667 | 928 s |
| 11-08 12:56 | dispatch | none (no-op: 2026-11-06 already succeeded) | | | | | | | |
| 11-09 01:08 | schedule | none (no-op, the same data date) | | | | | | | |
| 11-09 07:01 | schedule | none (no-op, the same data date) | | | | | | | |
| 11-10 03:43 | schedule | 4 | daily | 2026-11-09 | 6,111 | 1,325 | 0 | 1,904 | 132 s |
| 11-10 07:37 | schedule | none (no-op: 2026-11-09 already succeeded) | | | | | | | |

Run 2 is the rebootstrap at the seed (2026-11-08, 338 s). No run has an error, and no "Daily live run failed" issue exists, open or closed. **Neon: 283.5 MB**, under the 700 MB line by 416.5 MB.

Two observations, no action taken: API v2's data date stayed at 2026-11-06 through the weekend and moved to 2026-11-09 on Monday, so the weekend's runs were no-ops by design (ADR 0045: the date of a run is API v2's dataTimestamp). And GitHub started the scheduled runs 3.6 to 7.1 hours after their cron times (21:30 and 00:30 UTC), so the job really runs between about 01:00 and 08:00 UTC (06:30 to 13:30 India time); the backup's schedule (item 3) avoids that span too.

### 3. Weekly backups

Built `trialpulse.live.backup` (`aff9415` (now `04a952b`)) and `scripts/backup_weekly.ps1`, from ADR 0045's rule (a weekly scheduled task on the laptop, backups in `data/`, never published):

- **Backup:** one `REPEATABLE READ, READ ONLY` transaction on Neon, so the 18 tables of `live`, `serving` and `monitoring` are one consistent snapshot. Each table goes out as Postgres's COPY text format in primary-key order, gzipped, under fixed session settings (UTC, ISO dates, hex bytea, shortest exact floats), so the same rows always give the same bytes. Its rows are checked against `count(*)` in the snapshot. Its SHA-256 is taken from the stream and again from the file read back after the connection closes. Only then does a manifest make the folder a backup. 8 backups are kept (`live.backup_keep`), and a backup is never overwritten.
- **Restore:** only into the laptop's Postgres (localhost or 127.0.0.1, as ADR 0062), into a fresh `trialpulse_restore` database. That database is migrated to the backup's Alembic revision and loaded with COPY, foreign keys first, with the identity sequences moved past the loaded ids. Every table is then dumped again in the backup's form, and its rows and digest must equal the manifest's.
- **Tests:** 11 on local scratch databases (every table backed up, a restore equal value for value with tabs, newlines and bytea, a damaged file caught, a file differing from the stream not kept, no overwrite, 8 kept, no restore outside localhost, the restore prefix, the load order, no connection string printed).
- **Run on 2026-11-10 at 13:03 UTC:** 18 tables, 747,781 rows, **68.3 MB on disk, 51 s** (the snapshot 50 s); peak private memory 1,220 MiB. **Restore check: equal** on all 18 tables and 747,781 rows, in 9.7 s. Logs `data/logs/backup_neon_20261110.log`, `backup_restore_20261110.log`.
- **The task script, run once by hand:** it refused cleanly (today's backup exists, exit code 2), and its log is plain text.
- **The scheduled task is not registered.** The commands that register, show, run and remove it are in `docs/deploy.md`, Part 4: Sundays at 19:00 India time (13:30 UTC), with `StartWhenAvailable`.

**Decisions made on my own:**
- (a) COPY text in place of Parquet. Parquet loses exactness on jsonb, arrays, numeric and bytea, while COPY text restores byte for byte. The alternative was the retention module's Parquet export.
- (b) ADR 0072's keep-alive is not used. The connection is held only inside the snapshot transaction, where it is never idle (each chunk is written as the next is read) and where the keep-alive must not ping. The read-back runs with the connection closed. The alternative was one transaction per table, with the keep-alive between them, at the cost of a consistent snapshot.
- (c) Sunday 19:00 India time, chosen as above. The alternatives were a weekday evening or an early morning, which falls in the job's real span.
- (d) A same-day second backup is refused rather than given a suffix.

### 4. Parity layer 5a: equal but for the last bit of 15 risks, which the runner's platform explains

Built `trialpulse.live.parity_5a` (`1893baa` (now `58b84b1`), 5 tests). It reads Neon in one read-only snapshot: the latest run's date D, the 5,112 live versions since go-live, and the rows served on D. It builds a 5a warehouse in `data/parity_5a/`: the rebootstrap's combined pinned and gap rows through the seed, plus the live versions through ADR 0037's export adapter, with their keyed sponsor ids mapped back to the sponsor keys whose HMAC they are, and their intervention types as interventions rows. It then runs Step 13's `score()` dated D and compares the rows Neon served on D, in the serving tables' compact form. Run on 2026-11-10 (332 s; peak private memory 7,597 MiB; `data/parity_5a/parity_5a.json`):

| What | Result |
| --- | --- |
| D | 2026-11-09 (run 4, a daily run: 1,904 trials rescored; the other served rows keep 2026-11-06, run 3's full run, and are not compared) |
| Live rows in the 5a warehouse | 5,112 versions of 4,836 trials (957 new since the seed); 4,984 with a sponsor id mapped back to its key, 51 without a sponsor identity, 77 with an id first seen live; 9,800 intervention rows |
| Population | 1,904 scored and 70 unscored on Neon, all on the offline side too; 0 scored on one side and unscored on the other |
| Landmark indexes, flags, model, the four driver arrays, the unscored rows' index and reason | **Equal on every row** |
| `risk_12m` | 1,898 equal, **6 differ**, by at most 6.9e-18 |
| `risk_24m` | 1,895 equal, **9 differ**, by at most 1.4e-17 |
| Content hashes (apart, ADR 0037) | 733 and 21 equal, 1,171 and 49 differ: the offline side holds canonical hashes for trials whose newest version is a pinned or gap row, the live side feature hashes |

**The cause of the 15 differences, tested** (counts only, `data/logs/parity_5a_batch_20261110.log`):
- Scoring only the live batch of 1,904 offline gives the same 15, so batch size is not the cause.
- Run 4 computed its risks on GitHub's Linux runner. The same `predict()` inputs, captured on the laptop and run in a local Linux container (`python:3.12-slim`, the locked packages of `uv.lock`), reproduce Neon's risks **bit for bit on all 1,904 trials**. Windows differs from both on exactly those 15 values.
- So the difference is the platforms' floating-point math (at most 1.4e-17, below a millionth of the 4 decimals the score files keep), not the live path. At the reference check (item D of 2026-11-08) both sides ran on the laptop, and the difference was 0.0.

By the bar as written (equal on every column), 5a on the laptop **does not pass**; on the runner's platform it is equal on every column. Nothing was changed to make it pass. **Decision for Aakrisht:** accept a platform tolerance for risks in layer 5a (for example 1e-15), or run 5a's offline scoring in a Linux container as here.

### 5. Step 16's screenshots and the post-deploy check (nothing deployed)

- **a. The dashboard, locally, on the live API.** `.streamlit/secrets.toml` holds `API_URL = "https://trialpulse-api.onrender.com"`; `.gitignore` keeps it out of git (checked with `git check-ignore`). `app/` is unchanged. `uv run streamlit run app/Home.py` on port 8501.
- **Playwright** joins the `dev` dependency group (1.65.0; justification: the screenshots and the deployed-app check need a real browser; it drives the installed Chrome, so no browser is downloaded). It is not in the API's or the dashboard's runtime.
- **b. Screenshots** (`scripts/dashboard_screenshots.py`, device scale factor 2, each saved as a 256-colour PNG so every file stays under the repository's 500 KB limit): `docs/figures/dashboard_overview.png`, `dashboard_portfolio.png` (Pfizer, class INDUSTRY, 176 open trials; its name is shown under ADR 0059), `dashboard_trial_detail.png` (NCT06447662: scored, not flagged, one timeline point and its registry updates), `dashboard_trial_detail_flagged.png` (NCT05160922, with the "Outside the validated range" badge), `dashboard_landscape.png`, `dashboard_why_trials_stop.png`, `dashboard_model_health.png`. Each page was waited out, then checked for the notice and the attribution (with the data-as-of date 2026-11-09), and for personal titles (Dr, Prof, MD, PhD: none); I looked at the images too. The first take cut the long pages before the footer, because Streamlit scrolls inside its own area; the window is now sized to the content.
- **c. `scripts/check_dashboard.py --url <app url>`**: opens all 7 page checks, waits within the dashboard's 3-minute budget (and wakes a sleeping Community Cloud app with its own button), and fails a page without the notice, the attribution's data-as-of date, its own content, or with an error box or a traceback; Trial detail is checked for a scored trial (default NCT06447662) and for the plain not-found message of NCT00000000. 7 tests on stubbed pages. Against the local dashboard on the live API: **7 of 7 pages passed**, exit code 0.
- **d.** `docs/deploy.md` Part 2 gains "After the dashboard is deployed": the check command and its expected output, the README change (the dashboard link replaces "not deployed yet", and `test_readme.py` requires it, in one commit), and how Step 16 is closed in this file. No dashboard link was added to the README.

**A correction to item 1:** the scored trial named in `docs/deploy.md` was NCT02957968, which the API now serves without a score (a reason code); it is NCT06447662 now, here and in the check's default.

**Decisions made on my own:** (a) Playwright drives the installed Chrome (`channel="chrome"`) instead of downloading Playwright's own browser (alternative: `playwright install chromium`, about 150 MB); (b) the screenshots are palette PNGs to stay under the 500 KB hook (alternative: raising the hook's limit for docs/figures/); (c) a committed screenshot script, so the figures can be retaken from the deployed app (alternative: a one-off scratch script); (d) Portfolio is checked without a date, since it calls the API only after a search.

### 6. The Step 17 plan (a proposal; nothing built)

`docs/step17_plan.md`, from Section 14, Step 17 and ADRs 0032, 0039, 0040 and 0053. It covers the six parts (the weekly drift report, grading of matured predictions, the replay 2023-01-01 to 2024-06-30, retraining and the promotion gate on the laptop, the Model health page's sections, the alert path), with options and a recommendation for each decision that has tradeoffs, what runs where, the Neon cost of each new table (about 1.5 MB in all, inside the 7.5 MB margin under the 700 MB line), time estimates per part, and nine numbered decisions for Aakrisht. Two facts shape it: Neon holds no features, so drift must run where features are computed (the weekly full run); and the replay with drivers would take about 8 hours, so the plan splits it into quarterly chunks of scores without drivers (about 15 to 20 minutes each).

### Close-out

The full suite caught one thing: `tests/live/test_retention.py`'s guard of ADR 0069 (every reader of `live.study_versions` is one of the daily job's four, but the retention and the laptop replay) found parity 5a's read. The guard was right about a real gap: after a monthly retention, Neon no longer holds the live versions older than 6 months, so 5a would have scored an incomplete history. Parity 5a now joins the retention's exports in `data/live_exports/` to Neon's rows, once each (`with_exported`, tested), and the guard exempts `parity_5a.py` beside `replay_parity.py` as a laptop check, with the reason in its docstring; the daily job's four readers are held as before. **Decision made on my own:** this exemption (alternative: a fifth store function for the laptop's read, which the guard would then list). No retention has run yet, so today's 5a result is unchanged.

## Go-live, and the API's client key behind Render (2026-11-10)

Verified by Aakrisht: `daily.yml` enabled on 2026-11-08, when run 3 (full) succeeded on GitHub (a manual dispatch) in 927 s (6,132 records, 3,787 versions, 0 quarantined, 88,667 rescored, data as of 2026-11-06), and a second dispatch the same day wrote no row. The API went live on Render the same day, at https://trialpulse-api.onrender.com, deployed from `6ceaf9e` (now `5e5e2c5`). The per-client rate limit of ADR 0049 did not hold there: 70 requests in 23 s, 70 answers of 200.

| Item | What | Evidence | Commit |
| --- | --- | --- | --- |
| 1. The measuring script | `scripts/measure_forwarded.py` counts a dropped connection or a timeout by its error class instead of crashing, prints counts per status and error, and can forge Cloudflare's headers (`--forge-cf`) | A test of the counted errors | `eb57d63` (now `655bf2a`) |
| 2. The diagnostic | One log line per `/v1/` request behind `api.forwarded_diagnostic` (off by default): the number of X-Forwarded-For entries, whether CF-Connecting-IP and True-Client-IP are present, the position from the end equal to CF-Connecting-IP, and whether each value stayed the same; never an address or a hash of one | Tests that the line holds no address and appears only when turned on; deployed and live on Render | `41df250` (now `3dc5220`) |
| 3. The cause, read in Render's log | Plain run: 3 entries, CF-Connecting-IP the first and the same on every request, the last two entries changing between requests. Forged X-Forwarded-For: 4 entries, CF-Connecting-IP unchanged. Forged CF-Connecting-IP: 70 of 70 refused by Cloudflare (403, error code 1000) | ADR 0065, section "Measured (2026-11-10)" | |
| 3. The key | `api.client_ip_header: cf-connecting-ip`, the X-Forwarded-For rule as fallback; the diagnostic turned off. Rejected: `trusted_proxies: 2` (its hop changed per request), `trusted_proxies: 3` (rests on an undocumented hop count), True-Client-IP (documented as spoofable; a forged one was not refused) | Tests of the key (one client, a forged X-Forwarded-For, another network, no header); the full suite 1,594 passed with Postgres required; CI green; live on Render | `c3ee5c0` (now `b2f19b5`), `fa7d056` (now `418dd64`) |
| 4. Measured on the deployed fix | Plain, 130 requests: 88 x 200 then 42 x 429. Forged, 130 requests: 95 x 200, 34 x 429. The phone on mobile data got the JSON while the laptop's run held its bucket empty (543 x 429) | ADR 0065; logs `data/logs/phone_test_20261110.log` | `d1d5b92` (now `c9712e4`) and this record |
| 5. The dashboard's budget | Per page on a cold cache: Overview 1, Portfolio 1 per search plus 1 per page, Trial detail 2, Landscape 2 plus 1 per other area, Why trials stop 1, Model health 0 more. Shared answers cost at most 4 requests per 15 minutes; about 10 viewers can start in the same minute. Decided by Aakrisht: no change to the limit | ADR 0065 | this record |
| 6. The README | The API's live link and the Render host in the diagram; the dashboard still not deployed; the README test now requires the API link and still refuses a dashboard or Spaces link | `tests/test_readme.py` | this record |

**A note on the first symptom.** ADR 0049's limit is a token bucket of 60 with one request a second after it, so 70 requests in about 20 s never reach a 429 even with a stable key; my first run after the fix showed 70 x 200 for that reason. The measurements above send 130 requests, and the cause rests on the header shapes, not on the first symptom.

**Decisions made without asking (flagged):** CF-Connecting-IP read only when present, with ADR 0049's rule as fallback (local runs and tests have no Cloudflare); the diagnostic's code kept, off by default, for a later change of host; the phone test run against a laptop run that kept the bucket empty for 3 minutes instead of one request after a run, because the bucket refills one request a second.

## Step 14, the gap read and the rebootstrap (2026-11-08, evening)

Aakrisht at the laptop (charger in). His decision on the 6 reclassed trials: option (a), ADR 0075 amended. Then items A to E of the afternoon's prompt, in order, stopping at the first failure. `daily.yml` disabled, no deployment, no secret changed, nothing from either dataset sent anywhere but the live state (ADR 0040).

### Before item A

- **The CI wait, fixed.** The two background waits of the last runs never ended: `gh run list --commit <short sha>` matches the full 40-character head SHA only, so the loop read an empty list forever. Both were already stopped. No script in the repository waits on CI; from now on every wait uses `git rev-parse HEAD`, gives up after 30 minutes with a message, and treats a failed run as a stop.
- **ADR 0075 amended** (`0dc3afa` (now `8e11e16`)): a sponsor class change under the same raw name is a registry change made without a new version, named by the census's own cause (`census.CLASS_CHANGED`, "registry: the class changed under the same name", ADR 0042), counted apart from the renames; 0 unexplained is still required; the share bound counts trials with either change. Pinned rows keep their class (INDIV: no stored name or key); the release's rows go through the same conversion, so the personal-title check (ADRs 0012 and 0022) and the display allowlist (ADR 0059) apply to them as to every row. Tests: the classifier's case, the cause named as the census names it and not failing, and the counts (renamed and reclassed trials, their gap rows) on the synthetic pair.
- **`--per-minute` on the daily job and the display load** (`4135e9c` (now `0d32507`)): a lower API v2 rate than `live.requests_per_minute`, refused above it (3 tests), so the laptop runs keep to 30 requests a minute without a scratch wrapper.

### A. The overlap check under the amended ADR 0075: passes

`uv run python -m trialpulse.gap.compare --skip-build` from `0dc3afa` (now `8e11e16`) (the adapter and the build are unchanged since the release was built from `1e333f8` (now `9ce3b47`), so their outputs were reused): 70 s. Log `data/logs/gap_compare_adr0075_amended_20261108.log`, counts in data/gap/overlap.json.

| Condition | Value | Holds |
| --- | --- | --- |
| 1. Every sponsor difference a registry change, 0 unexplained | 7,437 versions: 7,424 renames to another name, 2 of case or punctuation, 11 class changes under the same name; **0 unexplained** | Yes |
| 2. Trials with such a change at most 2% | 4,477 of 610,078 (4,471 renamed, 6 reclassed): 0.734% | Yes |
| 3. Other feature columns at least 99.9%, 0 bugs | 4,444,395 of 4,445,303 (99.980%), 0 bugs | Yes |

**The reclassed trial with gap rows** (1 of the 6; counts only, `data/logs/gap_class_privacy_20261108.log`): its first gap version shows the new key, as API v2 would on its next update. **Stored key: yes** (class INDUSTRY in the release, the personal-title check passes). **Shown name: yes** (the name holds an organization word of ADR 0059's list, so it is shown whatever the number of trials it leads). The other 5 have no gap rows and keep their pinned INDIV rows.

### B. The gap store

data/gap/store.duckdb (124 MB): **31,459 versions of 23,678 trials** posted 2026-09-28 to 2026-11-03, 91,961 texts, 65,009 intervention rows; 0 versions on or before the cutoff. data/warehouse.duckdb unchanged (last written 2026-11-04); no tracked file changed; `tests/eval/test_results.py` 23 passed (the record test of ADR 0031 included).

### C. Parity layer 5b

`uv run python -m trialpulse.gap.parity` (385 s; the first try crashed on an import because I edited `live/daily.py` while it ran, and was rerun on the committed tree). API pull of 2026-11-06 (28,750 records). Counts in data/gap/parity_5b.json, log `data/logs/gap_parity_5b_20261108.log`.

| What | Measured | Analog of ADR 0041 scaled to this gap (40 days) |
| --- | --- | --- |
| Gap versions API v2 never showed | **8,125** of 31,459 (4,053 trials): 445 failed review, 7,680 superseded by a later post date | 10,596 |
| The trials' latest public versions | 22,262 shown by the pull; 778 replaced by a record posted after the release; 292 by a later record within the release; 2 with no API record | |
| Field differences on the 22,262 versions both hold | 65 content hashes differ: sponsor name and key 27 (renames, all with another raw name), official title 2 (no change of the phase stated), summary 15, eligibility 21 | |
| Served trials whose features differ on the release date | 88,420 of 88,420: every one on `open_interventional_trials`, the registry-wide count of open trials, which the hidden versions move. Per trial feature: sponsor prior ended 4,951, version counts 2,282, sponsor prior stopped 288, start slip 71, 35 or fewer on each other feature | 2,944 scored rows (the analog counted per trial features only) |
| Population | 3 trials only on the full history, 32 only on the API-shaped feed; of the trials on both, 3 differ in the reversal flag and 3 in the reason code | |

**The seed (ADR 0074, decision 5):** every API record posted 2026-09-28 to 2026-11-03 is in the release; the 1,225 records of 2026-11-04 are not (the release's own date). **Seed 2026-11-03**; the first daily pull starts at 2026-10-31, with 0 records the release lacks before it.

### D. The local rehearsal at the seed 2026-11-03 (`--target local`)

Logs `data/logs/gap_rehearsal_local_20261108.log`, `gap_rehearsal_local_bcde_20261108.log`, `gap_rehearsal_local_daily_20261108.log`. Peak memory from a wrapper that reads the process's peak counters.

| Item | Result |
| --- | --- |
| a. combine | 4,476,001 versions (31,459 from the gap, 23,678 trials), 2,915,766 texts, 9,466,456 intervention rows: 36 s, peak private 6,766 MiB |
| a. reference | 88,426 scored, 2,752 unscored (beyond 120 months 2,240, reversal 512), 18,845 flagged: 328 s (drivers 279), peak private 7,593 MiB. SHA-256: scores `2978063ee5048629315ae408b190dae3beb6311a7f5033f4cd6806d05c1a25c4`, unscored `d0cf54c79d35fad7caf3727302778a744f6b146d67e442119a86ec5ca4beb0ee` |
| a. rebootstrap `--rebuild` | 718 s (scores 374, seed 300, prepare 30, write 10); peak private 8,002 MiB. Held to the reference files: 88,426 and 2,752 rows in both, every column equal (risks with maximum difference 0.0, drivers, flags, indexes, model, content hash). Written: 224,241 state rows and markers, 88,426 latest and history rows, 2,752 not scored, the sponsor file, 3,942 reason counts; 168.5 MB sent |
| b. reference check | **Equal**: the live path equals the reference on every trial, risk and driver, and on the content hash of every served row: 363 s, peak private 2,560 MiB |
| c. loads | Reason counts and the model statement (seconds each); display rows at 30 requests a minute in 7.6 minutes: 222,704 records, 90,918 served trials with a row, 10,883 sponsors named and 4,657 hidden by the allowlist, 260 served trials without a display row |
| d. first catch-up daily run | Succeeded for API v2's data date 2026-11-06 (a full run): pull from 2026-10-31 (the seed minus 3 days), 7 pages, 6,132 records, 0 quarantined, 3,787 versions added (2,751 new versions, 706 new trials, 330 closed trials, 2,345 overlap records already held); 88,667 trials rescored. **520 s**: ingest (pull and conversion) 144, sponsor pass 8, publication 362, compaction 1; peak private 2,663 MiB. The champion came from the registry with the workflow's own command (`live.registry --alias champion`), its files equal to the laptop's and its decisions file equal to Step 13's |
| e. second daily run the same day | **No-op**: "noop for 2026-11-06", 5.5 s; a row count and an MD5 of every row of all 18 tables in `live`, `serving` and `monitoring`, before and after: **0 tables changed** (the first run changed 13) |
| f. storage | Local database 267.8 MB after the first run (tables 258.6 MB): state 106.2, latest 39.5, markers 34.3, display 33.0 and sponsors 3.7, history 24.3, sponsor file 13.4, everything else 4.2 |

**Neon's size, projected.** The estimate of 2026-11-07 (683.9 MB) rebased on the parts measured now, each kept at the larger of the two: state +1.6, history +0.5, markers +0.4, display rows +6.1 (36.7 MB against 30.6; 3.7% of the rows dead after the run, and longer rows), not scored and reasons +0.1, latest and the sponsor file kept at the estimate. **About 692.5 MB at month 12, under the 700 MB line by 7.5 MB, 30.8% headroom against 1 GB.** The display growth is the part to watch.

### E. The Neon runbook

Neon holds the bootstrap at the cutoff of 2026-11-07 (run 1). Every command below runs on the laptop in PowerShell from `E:\trialpulse`, one at a time, stopping at the first that does not give its expected output. The daily job is never run on Neon in this step.

| Step | Command | Expected | Local time |
| --- | --- | --- | --- |
| a. Rebootstrap at the seed | `uv run python -m trialpulse.gap.rebootstrap bootstrap --seed 2026-11-03 --target neon --rebuild` | Exit 0; held to the reference files with 0 differences; 224,241 state rows, 88,426 scored, 2,752 unscored, 3,942 reason counts | 718 s, plus about 135 s for the write at 10 Mbit/s |
| b. Reference check | `uv run python -m trialpulse.gap.rebootstrap check --seed 2026-11-03 --target neon` | "reference check: the live path equals the reference on every trial, risk and driver", 0 content hashes apart | 363 s |
| c. Loads | `uv run python -m trialpulse.live.reasons --target neon`, then `uv run python -m trialpulse.live.statement --target neon`, then `uv run python -m trialpulse.live.display --target neon --per-minute 30` | 3,942 reason counts; the statement; about 90,900 display rows and 10,900 named sponsors | seconds, seconds, 7.6 minutes |
| d. The API role | As `trialpulse_api` (API_DATABASE_URL, never printed): a read of `serving.trial_scores_latest` answers 88,426; an UPDATE of `serving.data_status`, an INSERT into `serving.reason_counts`, and reads of `live.trial_state` and `monitoring.pipeline_runs` are refused | The rebuild TRUNCATEs, which keeps grants. If a grant is missing, a grant-only step restores ADR 0049's grants with the current password kept; `api_role` is never rerun | seconds |
| e. Storage | Database size and every table's size | Under 700 MB | seconds |

**The undo,** if b is not equal: `uv run python -m trialpulse.live.bootstrap --target neon --rebuild` (the bootstrap at the pinned cutoff, 740 s on 2026-11-07), then `uv run python -m trialpulse.live.dayzero --target neon`, which must report equal again; then stop.

### E. The run on Neon (2026-11-08): every step as expected

Neon held run 1 (the bootstrap at the cutoff of 2026-11-07, 88,895 served trials, 259.1 MB) before. Logs `data/logs/gap_rebootstrap_neon_20261108.log` and `gap_neon_loads_20261108.log` (counts only).

| Step | Result |
| --- | --- |
| a. Rebootstrap at the seed (`--rebuild`) | Succeeded as run 2 in **850 s** (scores 436, seed 306, prepare 30, the write **59.5 s** for 168.2 MB); peak private 7,982 MiB. Held to the reference files: 88,426 and 2,752 rows in both, 0 columns apart. 224,241 state rows, 3,942 reason counts (32,144 early stops) |
| b. Reference check | **Equal**: 0 differences, the content hash equal on all 91,178 served rows; 475 s, peak private 2,573 MiB. The undo was not needed |
| c. Loads | 3,942 reason counts, labeled through 2026-09-25; the model statement (sha256 `6806e31b02c66683`); display rows at 30 requests a minute in 9.1 minutes: 222,704 records, 90,918 served trials with a row, 10,883 sponsors named, 4,657 hidden, 260 served trials without a row (the local counts exactly) |
| d. The API role | As `trialpulse_api` through API_DATABASE_URL (never printed): the read of `serving.trial_scores_latest` answers 88,426 rows; an UPDATE of `serving.data_status` and an INSERT into `serving.reason_counts` are refused (SQLSTATE 25006, the role's read-only transactions), and reads of `live.trial_state` and `monitoring.pipeline_runs` are refused (42501, no privilege). TRUNCATE kept the grants: no restore, `api_role` not rerun, the password unchanged |
| e. Storage | **260.2 MB** (tables 251.9): state 105.0, latest 39.6, markers 33.9, display 31.5 and sponsors 3.7, history 23.3, sponsor file 13.4, everything else 1.4. Under the 700 MB line by 439.8 MB; the projection at month 12 is about 692.5 MB (part D) |

Not run on Neon, as ordered: the daily job. Neon now holds the state at the seed 2026-11-03; its first daily run (the catch-up, from 2026-10-31) waits for go-live, with `daily.yml` still disabled and no secret changed.

### Decisions made without asking (flagged)

1. **`--skip-build` for item A:** the release's adapter and build code are unchanged since the build of `1e333f8` (now `9ce3b47`) (an empty diff), and only the overlap stage changed.
2. **The share bound of the amended condition 2 counts renamed and reclassed trials together** (4,477), not the renamed only (4,471), the stricter reading and the census's (ADR 0071 bounds every registry change of a column).
3. **The yes or no for the reclassed trial** reads its name and class in the release's latest gap version and ADR 0059's rule; the live display row comes from API v2 and passes the same rule.
4. **`--per-minute`** on the daily job and the display load, instead of a scratch wrapper, so the run is the committed command.
5. **The daily runs on local Postgres took the champion from the registry** with the workflow's own command into data/gap/bundle/ (the laptop's champion folder lacks the decisions file, which the runner gets from the registry): the four model files and the decisions file equal the laptop's, the model version the same.
6. **The no-op shown on the data:** a row count and MD5 of every table before and after the second run, beside the job's own "noop".
7. **The Neon projection** rebases the estimate of 2026-11-07 on the parts measured now, each at the larger value.

## Step 14, the gap read under ADR 0075 (2026-11-08, afternoon): stopped at item A

Aakrisht at the laptop (charger in). His decisions of 2026-11-08: ADR 0075 (sponsor renames counted by cause in the overlap check, three conditions), ADR 0074 accepted as written, the Render choices approved, the Step 15 verify line fixed, and the gap source cited. Then items A to E in order, stopping at the first failure. No Neon access of any kind in this run, no deployment, `daily.yml` untouched, no secret changed.

### Done before item A

- **ADR 0075** (`docs/adr/0075-the-overlap-check-counts-sponsor-renames-by-cause.md`, Accepted) and its line in SPEC.md's amendments; ADR 0074's status set to Accepted, with its amendment line; SPEC.md's Step 15 verify line now maps `-p 8000:10000` (`1e333f8` (now `9ce3b47`)).
- **`gap.compare`** (`1e333f8` (now `9ce3b47`)): `classify_sponsor` reads the two releases' raw lead sponsor names for the same version (a changed name is a registry rename made without a new version; the same name, a name on one side, another Unicode form or no raw row is unexplained); `sponsor_renames` counts them, the renamed trials and their gap rows; `verdict` holds the three conditions; the overlap also reports the agreement on the feature columns other than the sponsor's. 15 tests in `tests/gap/test_compare.py` (6 new cases of the classifier, the counts, the agreement without the sponsor, the verdict).
- **The gap source cited** in the README and the data card: `anamnesis-data/clinical_trials_history` at v2026.11.04 (commit `2b7c8b0e4c00`), published by Anamnesis Data, its card's citation, the same CC BY-NC 4.0 terms; no contact address (`ed5f3a0` (now `34426b4`)).
- **The seed date of ADR 0074 as code** (`3d89db6` (now `eaa47ff`)): `rebootstrap.seed_date` takes the latest tail day on which the API pull holds no record the release lacks, and parity 5b writes it with the lacking records posted before the first daily pull would start (2 tests).

### Item A: the overlap check under ADR 0075: FAILED (condition 1)

`uv run python -m trialpulse.gap.compare` from `1e333f8` (now `9ce3b47`), clean tree (843 s: adapt 83, build 547, overlap 211). The release rebuilt as before: 4,476,761 versions of 610,078 trials, 0 quarantined. Log `data/logs/gap_compare_adr0075_20261108.log`, counts in data/gap/overlap.json. The command exited 4 (stopped) and wrote no gap store.

| Condition of ADR 0075 | Value | Holds |
| --- | --- | --- |
| 1. Every sponsor difference a registry rename, 0 unexplained | 7,426 renames (7,424 another name, 2 case or punctuation); **11 unexplained**: the class changed under the same name | **No** |
| 2. Renamed trials at most 2% of the release's trials | 4,471 of 610,078 (0.733%) | Yes |
| 3. Other feature columns agree on at least 99.9%, 0 bugs | 4,444,395 of 4,445,303 (99.980%), 0 bugs | Yes |

The other counts are those of the overnight run: 4,444,541 keys in both, 1 pinned only, 761 release only; the agreement on all feature columns, sponsor included, 99.8131%. Of the 4,471 renamed trials, 93 have gap rows, and all 93 show another sponsor key at their first gap version than at their last pinned one; over every trial with gap rows, 246 do (the other 153 changed sponsor with a new version).

**The 11 unexplained versions, read-only** (`data/logs/gap_sponsor_class11_20261108.log`, counts only): 11 versions of 6 trials, every one with the same raw sponsor name in both releases and the class INDIV in the pinned revision against INDUSTRY in the release. So the pinned rows treat the sponsor as an individual (no name and no key, ADR 0012) and the release's rows give it a key. The class differs on every version of those 6 trials both hold (11 in all), on their latest pinned version too, posted between 2018 and 2026; 1 of the 6 has gap rows. This is the registry changing a record without a new version, as the renames are, but it is a change of class, not of name, and ADR 0075's first condition admits renames only. The rule was not widened.

**Not run:** items B (the gap store), C (parity 5b), D (the local rehearsal) and E (the Neon runbook and the Neon run). Nothing pinned, registered or on Neon was touched.

### Decision for Aakrisht

1. **How to treat the 6 trials whose sponsor class changed under the same name:**
   - **(a) Recommended:** amend ADR 0075's first condition to admit a class change under the same name as a registry change made without a new version, counted apart from the renames (it is the census's own cause "registry: the class changed under the same name", ADR 0042). Pinned rows keep the INDIV class (no stored name or key); the 1 trial with gap rows shows the change at its first gap version, as the live path would on its next update, and ADR 0059's allowlist still decides whether the name is shown.
   - **(b)** Keep the condition as written and leave the 6 trials' gap rows out of the gap store (the store lacks them; the first daily run brings their latest record from API v2), counted in the store's info.
   - **(c)** Gap (a) of ADR 0041: no gap rows at all.

## Step 14, the overnight run of 2026-11-08: ADR 0073, the gap read, the rebootstrap rehearsal, deployment prepared

Unattended run on the laptop (charger in). No Neon write, no deployment, `daily.yml` untouched, no secret changed. Each track below is a checkpoint, committed when it finished.

### Track 1: ADR 0073 (accepted by Aakrisht on 2026-11-08), done

- **ADR 0073** (`docs/adr/0073-the-gap-release-read-under-the-pinned-rules.md`), in SPEC.md's amendments: the eight unlisted columns as built; failed-review versions keep the pinned rule (dated at their reset notice) on pinned and gap rows; an intervention without a name (missing or empty) is left out on both paths.
- **Adapter** (`gap/adapter.py`): a version with an empty post date and a reset notice is now kept at its reset notice and counted; neither date, or a public version with a reset notice, is still refused. Merged registrations kept and counted: 106 versions of 31 trials in the release (2 after the cutoff); 104 versions of 29 trials in the pinned warehouse, with 29 outcome rows, 80 landmark rows and 6 test-origin evaluation rows.
- **Nameless interventions:** `distinct_intervention_types` and `intervention_lists_sql` leave out a pair whose name is missing or empty; the census compares raw pairs without such entries and counts the records listing one. Tests on both paths, the SQL twin and the census.
  - The pinned config has 0 such entries (0 missing, 0 empty, 0 blank of 9,401,447 rows): the warehouse is unchanged and was not rebuilt. The slow test `tests/features/test_intervention_lists_on_the_warehouse.py` passes.
  - The gap's API pull: 1 of 28,750 records lists one.
  - Neon, read-only session (`default_transaction_read_only`): one run (the bootstrap), 0 rows in `live.study_versions`, 0 `live.trial_state` rows posted after the cutoff. No API-derived intervention type is stored.
  - Census rerun in full (API v2 data of 2026-11-06, 1,178 s): **passes**, 144,627 unchanged trials, 0 failing differences, 0 condition-4 breaks. 2 unchanged records list a nameless intervention and neither differs in intervention types. The census of 2026-11-04 had 2 differences labeled "registry: the interventions changed"; that cause is gone, so they were these entries, not registry changes.
- **Failed-review versions, measured read-only** (warehouse schema 4 and the Step 4 cohort), in the ADR and in the data card's limitations (item 8):

| Measure | Count |
| --- | --- |
| Failed-review versions the pinned revision holds | 22,797 (12,904 trials), all dated at their reset notice |
| Status differs from the previous version | 2,928 (2,920 by the submitted status) |
| Terminal status | 20,525 (15,275 COMPLETED, 5,250 TERMINATED, 0 WITHDRAWN); 2,822 entered that status |
| Version 0 or first version / a trial's last pinned version | 0 / 1,284 |
| Cohort outcomes dated by one | 615 of 47,772 early stops, 1,751 of 335,253 completions |
| Landmark rows of these trials / on or after their first failed review | 66,147 / 298 of 1,448,969 |
| Test-origin evaluation rows on or after a failed review (2018, 2019, 2020) | 0, 0, 23 |
| Test-origin rows whose outcome one dates, within 12 months | 0, 81, 231 |

  The registered results are unchanged; Step 17's retrain revisits the rule under its own ADR.
- **Decision made on my own:** the data card's numbers must appear in the documents it summarizes (`tests/test_cards.py`); `docs/data_audit.md` is generated, so ADR 0073 was added to the data card's source list in that test instead of hand-editing the audit. Alternative: a generated "part 3" of the data audit.

Logs: `data/logs/failed_review_measure_20261108.log`, `data/logs/census_20261108.log`, `data/logs/track1_tests_20261108.log`.

### Track 2: the gap read, items 4 to 6: STOPPED at item 4 (agreement 99.8131%, below 99.9%)

`uv run python -m trialpulse.gap.compare` (762 s): the release adapted under ADR 0073 (74 s), its canonical rows built by the pinned warehouse's own build into data/gap/release/warehouse.duckdb (488 s; 4,476,761 versions of 610,078 trials, 0 quarantined), then the overlap check against the pinned warehouse. Counts in data/gap/overlap.json and data/logs/gap_compare_20261108.log.

| Overlap, versions posted by the cutoff | Count |
| --- | --- |
| Keys in either / both | 4,445,303 / 4,444,541 |
| Pinned only (not in the release) / release only (not in the pinned revision) | 1 / 761 |
| Content hash equal | 4,384,623 of 4,444,541 |
| Agree on every column a served feature reads (titles by phase, status by the submitted status) | 4,436,993 |
| **Agreement** | **99.8131%** (bar: 99.9%) |
| Bugs (same raw value, another canonical value) | 0 |

Differences by column and cause (all traced to raw values; none a bug):

| Column | Versions | Cause |
| --- | --- | --- |
| `sponsor_key` | 7,437 (4,477 trials) | the release holds another sponsor name |
| `lead_sponsor_name` | 7,606 | the same |
| `sponsor_is_individual` | 11 | the same |
| `overall_status`, `last_known_status` | 13,912 | the registry's UNKNOWN label only (the submitted status is equal; agrees) |
| `effective_date_type` | 22,797 | the failed-review versions: the release has no post-date type for them (no feature reads it) |
| `organization_class` / `lead_sponsor_class` / `healthy_volunteers` | 103 / 80 / 40 | the release changed the raw value |
| Titles | 1,293 official, 653 brief | text only; **no title states another phase** |
| Summary, eligibility, why stopped | 14,480 / 13,727 / 22 | text; no served feature reads them |

**Why it is below the bar: sponsor names.** Without the sponsor columns, agreement is 99.980% (146 versions differ in another feature column). Checked read-only (counts only):

- 7,226 of the 7,437 differing keys are another name in letters; 195 differ with non-ASCII characters, 11 by the individual rule, 5 by accents only. They span every post year from 2005.
- 4,452 of the 4,477 trials differ on their **latest** pinned version too, so the release did not invent per-version names: it holds another name across the history.
- In the kept API pull, 103 of these trials have a record: **API v2's current sponsor key equals the release's in 102 and the pinned revision's in 0** (1 neither).
- So the registry renamed these sponsors without a new version, and the newer scrape shows the new name on every version. It is the same kind of change as the census's "registry: another name" (1,395 open trials), but across closed trials too.
- 94 of the 4,477 trials have gap rows; for those, pinned rows and gap rows would carry two names.

**What stopped:** per the instruction, Tracks 2 and 3. The gap store (item 5), parity layer 5b (item 6) and the local rebootstrap rehearsal were **not run**. Nothing pinned or registered was touched; the release warehouse sits apart under data/gap/release/.

**Built and tested, not run on real rows** (synthetic tests only):

- `gap/compare.py`: the overlap check and the gap store (5 tests).
- `gap/parity.py`: parity layer 5b (hidden versions by cause, records the release lacks by post date, field differences, served features on two feeds, the analog scaled to the gap's 40 days: 10,596 hidden versions and 2,944 scored rows) (5 tests).
- `gap/rebootstrap.py`: combine, reference, bootstrap and check steps (ADR 0074, Proposed) (5 tests), with `score(interventions=...)`, `bootstrap.Inputs.interventions` and `reasons_warehouse`, and `labeled_through` kept apart from the bootstrap's date (1 Postgres test).

**Decision for Aakrisht (the stop).** How to read the overlap:

- **(a) Recommended:** treat sponsor renames as the census treats them, counted by cause and not failed (the API confirms the release in 102 of 103), and judge the overlap on the other feature columns (99.980%, above the bar). The rebootstrap then keeps the pinned names on pinned rows; the 94 trials with gap rows show a sponsor change at their first gap version, as the live path would show it on their next update. Needs an ADR amending the gap read's item 4.
- **(b)** Same as (a), but also take the release's names onto the pinned rows of the 4,477 trials in the live state only (never the warehouse or the registered results), so the state matches API v2 from day one.
- **(c)** Fall back to Gap (a) of ADR 0041: no gap rows, the state stays at the cutoff, and the first daily run catches up from API v2 alone.

### Decisions waiting for Aakrisht (overnight run of 2026-11-08)

1. **How to read the overlap check** (Track 2): (a) sponsor renames counted by cause, not failed, judged on the other feature columns at 99.980% (recommended; needs an ADR amending the gap read's item 4); (b) as (a), with the release's names on the pinned rows of the 4,477 trials in the live state only; (c) Gap (a) of ADR 0041.
2. **ADR 0074 (Proposed):** the rebootstrap from pinned plus gap rows, its reference files and its reference check; the seed date to be chosen from parity layer 5b.
3. **The choices made on my own** in each track below (listed there), above all the region `virginia` and `autoDeployTrigger: checksPass` in render.yaml.

### Track 3: the rebootstrap rehearsal: NOT RUN (depends on Track 2)

The code is built and tested on synthetic data (above); the local rehearsal (rebootstrap, reference check, loads, the first catch-up run, the no-op run, storage) waits for the decision on Track 2. ADR 0074 (Proposed) records the design. No Neon runbook is written, since it would rest on a rehearsal that did not run.

### Track 4: deployment prepared, not deployed: done

Nothing was deployed and no account was touched. Sources: Render's documentation (web services, Docker, Blueprint specification, health checks, free instances, environment variables) and Streamlit's (deploy, app dependencies, file organization, secrets management, multipage apps), read on 2026-11-08 and cited in `docs/deploy.md`.

- **The API on Render** (ADR 0065):
  - `render.yaml`: one free web service, `trialpulse-api`, runtime docker from `./Dockerfile.api` (context `.`), region `virginia` (Neon is in AWS us-east-1; the region is fixed at creation), branch `main`, `healthCheckPath: /health`, `autoDeployTrigger: checksPass`, `PORT` 10000 and `API_DATABASE_URL` with `sync: false` (Render asks for it once at Blueprint creation; no value in the file).
  - `Dockerfile.api`: the default `PORT` is now 10000 (Render's default) instead of 7860 (the Hugging Face plan); it still binds `0.0.0.0:${PORT}`.
  - `tests/api/test_render.py` (4 tests): the Blueprint's service, health check and port, no URL or password in the file, and a `.dockerignore` allowlist that can never let `data/` or `.env` into the build context.
  - **Local image check:** `docker build -f Dockerfile.api -t trialpulse-api .` succeeded. Inside the image, `/app` holds `config`, `pyproject.toml`, `src`, `uv.lock` (147 files): no `data/`, no `.env`, and no `.env`, `.duckdb` or `.parquet` file anywhere outside site-packages. Run against the local Postgres with the API's local role (`api_role --target local`, its URL written to a scratch file, never printed, deleted after): `/health` 200, `/docs` 200, `/v1/trials/<a scored trial>/risk` 200 with both risks, 5 drivers per horizon, the flag and `trialpulse-m4/1`. The local container's port mapping is `-p 8000:10000`.
  - **The X-Forwarded-For measurement:** `scripts/measure_forwarded.py` (2 tests) sends 70 requests to `/v1/model` plain, then with forged entries, and counts answers by status; `docs/deploy.md` says how to read it (the rate limit runs before the cache, so the measurement is black-box and needs no code change on the service).
- **The dashboard on Streamlit Community Cloud:** entry `app/Home.py`, Python 3.12, the secret `API_URL`. `app/requirements.txt` already holds only `httpx`, `plotly` and `streamlit` at `uv.lock`'s versions (held by `tests/app/test_imports.py`); Community Cloud reads the entry point's folder before the repository's root, so it wins over the root's `uv.lock`. **Local check** against the local API (port 8501): Overview, Portfolio, Trial detail (score card, drivers, timeline), Landscape, Why trials stop and Model health all loaded, each with the notice and the attribution. With the API stopped, a new trial showed "The API service is starting (it sleeps when idle); retrying in 5 seconds.", and after about 3 minutes "The API did not answer within about 3 minutes..." with a "Try again" button, no traceback.
- **`docs/deploy.md`:** the click-by-click runbook for Render and Community Cloud with placeholders only, where each secret goes, and what to check after each step.

Decisions made on my own: region `virginia` (from the Neon host's region token, read without printing the URL); `autoDeployTrigger: checksPass` rather than `commit`; the default port moved to 10000. Note: SPEC.md's Step 15 verify line (`docker run --rm -p 8000:8000 ...`) predates ADR 0065; with the image's port it is `-p 8000:10000`.

## Step 14, the gap read of ADR 0041 (2026-11-07): stopped at item 3, the schema comparison

Laptop only; Neon untouched; `daily.yml` disabled; no deployment. Code in `src/trialpulse/gap/` (pull, release, adapter), each refusing under GitHub Actions, and kept out of every workflow's imports (`tests/test_workflows.py`). Everything read sits under `data/gap/` and `data/raw/history/<commit>/`, gitignored.

### Item 1: the API v2 pull from the cutoff

`uv run python -m trialpulse.gap.pull`, through the daily job's own client, delta filter and conversion, at 30 requests a minute: records with LastUpdatePostDate from **2026-09-22** (the cutoff minus 3 days) through API v2's data date **2026-11-06**. **28,750 records** (one per trial, as a delta pull gives), equal to API v2's count, in **29 pages**; post dates from 2026-09-22 to 2026-11-06. All 28,750 converted; **0 quarantined**. The pull took 64.4 s; the conversion and files 1,295 s in all, about 20 minutes for 28,750 records. Kept under `data/gap/api/2026-11-06/`: the records as pulled, scrubbed of investigators and contacts as the job scrubs them, their canonical rows and texts, the compact rows, the quarantine (empty) and a summary. Nothing was written to a database.

**Flag for go-live:** the conversion ran at about 23 records a second. A normal day (about 1,100 records) takes under a minute, but the first live run after the rebootstrap pulls its whole tail at once, and its conversion should be timed before it is scheduled.

### Item 2: the newer release, pinned

- Latest tag of `anamnesis-data/clinical_trials_history`: **v2026.11.04**, at commit **2b7c8b0e4c000df4bc438d64e148220f92c0e6d1** (also the head of `main`). Recorded in `config/project.yaml` (`gap_read`); `trialpulse.gap.release` refuses if the tag no longer resolves to that commit.
- **The card at that commit:** license CC BY-NC 4.0; access gated on the same two conditions (cite the dataset and attribute the data to ClinicalTrials.gov; no commercial use without a separate license). The pinned revision's card says the same. Only the publisher's name, the contact and the citation's author and address changed. **Nothing that affects TrialPulse;** the README and data-card citation should name the new publisher when they are next edited (deferred).
- Downloaded at the commit with HF_TOKEN from `.env`: `core` (9 files, 1,006.4 MB) and `interventions` (20 files, 91.4 MB), in 64 s, into `data/raw/history/2b7c8b0e.../`. The new release holds 4,476,761 versions of 610,078 trials; its newest post date is 2026-11-03.

### Item 3: the adapter, and why the run stopped here

`trialpulse.gap.adapter` maps the new layout to the pinned columns, reading the pinned schema from the pinned files, and refuses any difference it does not list. Every change the card lists is handled, with tests on synthetic Parquet files (11 tests):

| Change the card lists | Handling | On the real release |
| --- | --- | --- |
| `interventions` keyed by `ord`, repeated pairs as separate rows, entries without a name kept | One row per distinct (name, type) with its first entry's description, as the pinned config held; entries without a name left out and counted (the pinned config held none); ADR 0067's rule then gives what it gave before | 223,820 entries repeat a pair; 412 have no name |
| Empty post date for versions that failed review, `reset_notice_post_date` new | Left out of the version clock and counted; a version with neither date, or a public version with a reset notice, is refused | 24,002 versions of 13,524 trials; none breaks the rule |
| The new column | `reset_notice_post_date`, read as above and dropped | |
| Rich text now Markdown | Passes unchanged: `normalize_text` reads Markdown as it reads API v2's (tested against the HTML original's canonical form) | |

With that handling, the adapted SELECTs give exactly the pinned schemas (96 core columns; the 5 of interventions): 4,452,759 core rows and 9,468,230 intervention rows.

**The full schema comparison found differences the card does not list** (its breaking-change list starts at `v2026.09.28`; the pinned revision is `v2026.09.26`). As instructed, the run stopped here, before the overlap check:

| Difference not on the card's list | Facts |
| --- | --- |
| New core columns `status_verified_date_precision` and `document_no_sap` | No TrialPulse code names either. `status_verified_date`, which the lapse rule reads, is DATE in both |
| New core columns `is_obsolete` and `obsolete_by` | The card's notes describe them (registrations merged into another): 106 versions of 31 trials. The pinned revision kept those rows unflagged |
| Six core columns retyped from INTEGER: `version_holder` (DATE), `expanded_access_status_for_nct_id` (VARCHAR), `unposted_responsible_party` (VARCHAR), `first_mcp_post_date` (DATE), `first_mcp_post_date_type` (VARCHAR), `estimated_results_first_submit_date` (DATE) | Every value was NULL in the pinned revision (hence INTEGER). No TrialPulse code names any of them. Five are still all NULL; `unposted_responsible_party` now holds 64,094 values |

The adapter as committed handles these too (dropped, or NULL of the pinned type) so that its tests and its layout check could run on the real files, but nothing past the layout check was run on them.

**A second finding that needs a decision before the overlap check means anything: failed-review versions.** The pinned revision held **22,797** of the 24,002 failed-review versions, each dated at its reset notice (22,797 of 22,797 equal to the new `reset_notice_post_date`, from 2020-01-14 to 2026-09-25); 1,284 of them are their trial's last pinned version. So the warehouse, the cohort, the features of Steps 7 to 13 and the bootstrap on Neon counted them as public versions posted on that date. The new release says they were never public. Apart from them, the keys line up: the new release's public versions posted by the cutoff are the pinned versions less these 22,797, with 1 pinned key absent from the new release and 1 new key absent from the pinned one.

### Decisions for Aakrisht

1. **The eight unlisted columns.** Recommended: approve the handling as built (the two unread new columns and the merge flag dropped; the six retyped columns NULL of the pinned type), since no TrialPulse code reads any of them and the overlap check will compare every column that does. Alternative: stop the gap read and fall back to Gap (a) of ADR 0041.
2. **Failed-review versions** (needs an ADR either way, as it touches the version clock of Section 6):
   - **(a) Keep the pinned semantics:** the adapter dates a failed-review version at its reset notice, as the pinned revision did. The overlap check can then expect equality on those 22,797, the gap rows add the 445 failed reviews whose notice came after the cutoff, and the rebootstrapped state stays consistent with the data the champion was trained and checked on. Recommended for this read.
   - **(b) Follow the card:** leave them out, as instructed for this run. The overlap check then reports 22,797 pinned versions as a cause of difference, and a state seeded from pinned plus gap rows mixes the two rules unless the pinned rows are read again too; `n_versions` and version-0 values move for up to 13,524 trials against the model's training data.
   - Either way, API v2 never shows a failed-review version, so the live path cannot count one after go-live; that skew exists already and is worth recording.
3. **Unnamed interventions:** the adapter leaves out the 412 entries without a name, as the pinned config did; API v2's path counts them (ADR 0067's rule keeps a pair without a name). Recommended: keep the pinned rule for the gap rows, and record the API-side difference for the parity check.

Items 4 to 7 (the overlap check, the gap store, parity layer 5b, the rebootstrap plan) wait for these decisions.

## Step 14, phase B on Neon (2026-11-07)

Aakrisht's decisions of 2026-11-07: the census's 2% bound approved; storage options 1, 3 and 4, each as an ADR with its safeguard, and the estimate redone with them in place; the Neon probe committed under `scripts/` and run from there, W1 if the full write projects under 10 minutes, otherwise stop. Then on Neon, in order: migrate, the real bootstrap with the day-0 check, the reason counts, model statement and display rows, the API's role, the GitHub secrets with the decisions registered and one dispatch of `timing.yml`, and Neon's storage against the estimate. `daily.yml` stays disabled; no gap read, no deployment.

### The storage options, built

| ADR | What | Safeguard and its test | Commit |
| --- | --- | --- | --- |
| 0068 | After a full run has published, the daily job runs VACUUM FULL on `serving.trial_scores_latest` and `live.sponsor_file` | Only in the job, after a full run, under the lease (renewed before each table). Tests: a full run compacts both (new files) while its run row is `running` and after publication; a run that is not full, or that lost its lease, compacts nothing | `310745d` (now `57503a8`) |
| 0069 | Versions kept 6 months on Neon, history 12; monthly by hand on the laptop | Export and verify before any delete (unchanged). Tests: every read the daily job makes of `live.study_versions` gives the same answer before and after a 6-month retention; a source scan finds only those four readers | `bf3234c` (now `cf7a09a`) |
| 0070 | Display rows of served trials only; the job prunes after publication, the bulk command keeps served trials | Test: with an unserved trial planted under a named sponsor and an area, no GET route shows its title, its id appears only in its own timeline, and its risk is 404 (a fault that drops the API's served filter fails it). The dashboard reaches only the API (`tests/app/test_imports.py`) | `310745d` (now `57503a8`) |
| 0071 | The census's registry bound (approved), recorded | Its tests landed in `ae57c89` (now `6682107`) | `f8a75d2` (now `8d997e4`) |

SPEC.md's Amendments gain the four lines. Also built: `uv run python -m trialpulse.live.registry --attach-decisions`, which logs Step 13's result file to the champion's run only if its SHA-256 is the one the day-0 check validated (`fe8d035` (now `de621f3`)). The full suite with Postgres required: 1,511 passed (626 s), and the 2 tests of that command.

### The estimate with the options in place: 683.9 MB, under the 700 MB line

Recomputed from the same measured tables (`data/logs/neon_estimate_options_20261107.json`), with three inputs measured anew:

- **Versions (option 3), on real data.** The warehouse's versions of the 432 days before the cutoff stand in for the year: 346,871 versions (167.3 MB at 482 B a row). A monthly retention at 6 months keeps 212,519 rows just after a run and 233,354 just before the next: **112.5 MB at worst, saving 54.8 MB.** My first figure for this option (94.1 MB) was wrong: the retention keeps each trial's newest row whatever its age, which the daily job reads, and 48,724 such rows are older than the window.
- **Display rows (option 4), pulled.** The bulk pull of API v2 (30 requests a minute) kept for the 91,599 served trials of the replay's last day: 89,419 display rows (27.1 MB) and 10,774 named sponsors (3.5 MB), **30.6 MB against 75.9 MB**. 2,180 served trials had no live-status record on API v2 on 2026-11-07 (their records moved since 2026-09-25), so no display row.
- **Markers.** VACUUM FULL of the markers after the replay gave 33.9 MB, their fresh size: their four weeks of "growth" were dead rows (2.2 MB, held as such), not growth. The first estimate counted them as growth in every period (34.9 MB); growth is now 6 bytes a marker and 150 bytes a new trial (5.0 MB).

| Schema | Parts, MB | Total, MB |
| --- | --- | --- |
| `live` | State 104.6, growth 9.1; versions 112.5; outcome events 21.2; sponsor file 13.9; quarantine 1.2 | 262.5 |
| `serving` | Latest 39.6; history 23.8 at the cutoff, growth 123.0, four promotions 101.1 (worst case); markers 33.9, dead rows 2.2, growth 5.0; display 33.3 with growth, updates 1.8; not scored, reason counts, data status 1.1; stop reasons 4.5 | 369.4 |
| `monitoring` | Score files 16.2; runs 1.8; aggregates 1.4 | 19.5 |
| Catalogs | 32.5 (the Step 14 sizing's figure; 9.5 measured locally) | 32.5 |
| **Total** | | **683.9** (31.6% headroom) |

Under the line by 16 MB. During a full run, until its compaction, the two compacted tables hold about 53 MB more (about 737 MB at month 12, still 26% under the cap). The estimate stays cautious in four places: four promotions that each add a row per trial, catalogs at 32.5 MB, the go-live gap at the daily pace, no seasonality. A missed monthly retention adds about 12 MB.

### The Neon probe: blocked

The probe is committed as `scripts/neon_copy_probe.py` (`139d833` (now `a87b411`)). It did not run: the `NEON_DATABASE_URL` line in `.env` has an empty value (its length is 0; `.env` was last saved 2026-11-06 22:00), so the `Secrets` class reads it as unset. Since every Neon step waits on the probe's result (W1 or stop), nothing on Neon was touched, no GitHub secret was set, the decisions were not attached and `timing.yml` was not dispatched.

### Decisions of 2026-11-07 on the storage report

1. `step13_checks.json` is attached to the champion's existing MLflow run (`b82c99e3`), not registered as a new model version; the command that checks its SHA-256 stays (`live.registry --attach-decisions`). No ADR: it changes no decided behaviour.
2. ADR 0059's count of 5 trials led counts served trials only, as ADR 0070 already states.
3. `/v1/trials/{nct_id}/timeline` answers by id for a trial that is not served, with no title (ADR 0070's consequences).
4. The retention of ADR 0069 runs by hand on the laptop at the start of each month. No reminder is built; the planning chat sets one up at go-live.

### The run on Neon (2026-11-07): stopped at item 4, the day-0 check

| Item | Result |
| --- | --- |
| 1. The copy probe (`scripts/neon_copy_probe.py`) | Round trip 231 ms. 10.0 MB copied in 14.0 s, then 8.0 s (5.7 and 10.0 Mbit/s); the 167.6 MB bootstrap write projects at 235 s and 134 s, under 10 minutes, so **W1** (one transaction). Probe table dropped. Log `data/logs/neon_copy_probe_20261107.log` |
| 2. Migration | Neon from no revision to **0006, the Alembic head**. Run through `trialpulse.live.migrate.upgrade` with the URL read from `Secrets` (the command's own function; its hidden prompt cannot be answered from this shell) |
| 3. The bootstrap at the cutoff (`bootstrap --target neon`) | Succeeded in **739.5 s** (scores 301.4, seed 326.1, prepare 32.3, the W1 write **63.0 s**); peak private memory **7,949 MiB** (working set 5,568). Held to Step 13's file on every column, drivers included: 88,895 scored and 2,704 unscored trials, 0 differences. Written: 222,706 state rows, 88,895 latest and history rows, 2,704 not scored, the sponsor file, 3,942 reason-count rows. Log `data/logs/bootstrap_neon_20261107.log` (counts only) |
| 4. The day-0 check (`dayzero --target neon`) | **Failed before comparing anything:** `AdminShutdown` ("terminating connection due to administrator command") on its first query after scoring |

**The cause, measured.** Neon ends a connection that has sent nothing for about 5 minutes, autocommit or not, which fits the Free plan's suspend of an idle compute (ADR 0058 covered only sessions idle inside a transaction). The day-0 check reads the live state, then scores for about 5 minutes on the laptop with its connection silent, then reads the served hashes on the same connection. A probe confirmed it: an autocommit connection that sent nothing for 330 s got `AdminShutdown`; one that sent `SELECT 1` every 60 s for 330 s still answered (`data/logs/neon_idle_probe_20261107.log`).

**The daily job has the same exposure.** Its full runs took 360 to 395 s in the replay, most of it scoring and drivers between two statements on the job's own connection; on Neon such a run would lose its connection before it renews its lease and publishes. Nothing in CI catches this: the tests lower `idle_in_transaction_session_timeout`, which never fires on a connection outside a transaction.

**Options (his to choose; ADR 0058 would be refined either way):**

- **A. A keep-alive on the job's connection (recommended).** While a stage computes, a background thread sends `SELECT 1` every 60 seconds on the same connection (psycopg serializes use of a connection). It applies to the daily job, the day-0 check and the retention command. The compute stays awake only while a job runs. Tested locally by lowering `idle_session_timeout`, which ends idle sessions outside transactions as the suspend does.
- **B. A fresh connection after every long computation.** The job reconnects before each write and before renewing its lease. No extra thread, but every stage boundary changes, and the lease logic is reached from more places.
- **C. Neon's suspend setting.** As I understand Neon's plans, the Free plan does not let the suspend be turned off (not checked in the console today), so this likely needs a paid plan.

Nothing after item 4 ran: no reason counts, statement or display rows, no API role, no GitHub secrets, no attachment of the decisions file, no `timing.yml` dispatch, no storage measure. Neon holds the bootstrap's state (run 1, dated the cutoff) and nothing else. `daily.yml` stays disabled.

**Also built:** `live.api_role --env-file .env` writes `API_DATABASE_URL` into the file (its line replaced, every other line kept) and prints neither the URL nor the password, as item 6 asks; tested, not yet run on Neon.

### The run on Neon, continued after ADR 0072 (2026-11-07)

Aakrisht chose option A (ADR 0072, refining ADR 0058): a keep-alive span sends `SELECT 1` on a held connection every `live.keepalive_seconds` (60) while a command computes, pulls or waits; the ADR lists every wrapped span by command and stage (`361c238` (now `5c61678`), ADR `6d943d6` (now `d687338`)). `live.migrate --from-env` reads NEON_DATABASE_URL without printing it (`4b00435` (now `054a10f`)); Neon's migration to 0006 earlier the same day went through `migrate.upgrade` directly, before the option existed.

| Item | Result |
| --- | --- |
| 4. The day-0 check, rerun | **Equal.** 88,895 scored and 2,704 unscored trials on both sides, none on one side only, every column equal (risks with a largest difference of 0.0, all drivers, all reasons), `differences: []`; the live path's 91,599 content hashes equal the served rows on Neon. (The content-hash columns against Step 13's files differ on every row by design: those files hold offline hashes, which the check sets aside, as in phase A.) Log `data/logs/dayzero_neon_keepalive_20261107.log` |
| 5. Reason counts, statement, display | 3,942 reason counts (32,144 early stops, labeled through 2026-09-25); the model statement (sha256 `6806e31b02c66683`); display rows by the bulk command at 30 requests a minute (9.5 minutes): 222,704 records pulled, **89,419** served trials with a row, **10,774** sponsors named and 4,584 hidden by the allowlist, 2,180 served trials without a live-status record on API v2 today (their rows come with their next record) |
| 6. The API's role | `api_role --target neon --env-file .env`: `API_DATABASE_URL` written to `.env` (Neon's pooled host, role `trialpulse_api`), never shown. As that role: `serving.trial_scores_latest` read (88,895 rows); an UPDATE of `serving.data_status` and an INSERT into `serving.reason_counts` refused (`ReadOnlySqlTransaction`); reads of `live.trial_state` and `monitoring.pipeline_runs` refused (`InsufficientPrivilege`) |
| 7. GitHub secrets | Set from `.env`, values piped: NEON_DATABASE_URL, SPONSOR_ID_KEY, MLFLOW_TRACKING_URI, MLFLOW_TRACKING_USERNAME, MLFLOW_TRACKING_PASSWORD, the five the workflows name. No HF_TOKEN |
| 8. The decisions file | Attached to run `b82c99e3` (version 1 of `trialpulse-m4`); fetched back through the registry, its SHA-256 equals the validated file (`dae12abb...cbe9a928`) |
| 9. `timing.yml` | Run 42380002626 on `6d943d6` (now `d687338`): success in 73 s. Runner: 4 vCPUs (AMD EPYC 7763). 5,000 generated rows: predictions 1.8 s, drivers 45.5 s (9.1 ms a row), both 47.4 s. API v2 answered from the runner (data date 2026-11-06, 610,756 records). A full run's 88,895 rows would take about 13.5 minutes of drivers, inside the 60-minute alarm, and far past Neon's 5-minute cut without the keep-alive |
| 10. Neon storage | Database **259.1 MB**: tables of `live`, `serving` and `monitoring` 250.9 MB, catalogs 8.7 MB. By table: state 104.0, latest 39.8, markers 33.7, display 31.5, history 23.5, sponsor file 13.2, sponsors 3.7, reason counts 0.8, not scored 0.4, the rest under 0.1 each |

**Storage against the estimate.** The estimate's parts for this same day-0 state add to 246.8 MB; Neon holds 250.9 MB of tables, 4.1 MB more, nearly all in the display rows (35.1 MB against 30.6 measured locally after VACUUM FULL). Catalogs are 8.7 MB against the 32.5 MB the estimate allows. The 12-month estimate stays **683.9 MB**, under the 700 MB line; with the measured catalogs and display it would be about 664 MB.

**Found and fixed: the runner's bundle named itself by its trees' digest.** The champion's registered `meta.json` was logged before the registration wrote its version into the laptop's copy, so a bundle fetched from the registry loaded as `d7a9493c8533`, while every stored score on Neon carries `trialpulse-m4/1`. The first daily run on a runner would have taken the champion for a new model and rescored every trial (88,895 new history rows). `live.registry` now fetches the alias's own version and writes `trialpulse-m4/<version>` into the fetched `meta.json`, refusing one that names another version (ADR 0045: the model version comes from the registry at load). Fetched again, the bundle loads as `trialpulse-m4/1`. The timing run used the earlier fetch; the version does not enter its timings.

**Noted, not changed:** `serving.data_status` has no data-as-of date or model version yet; the bootstrap writes neither, and the first daily run sets both. The API's answers would carry a null data-as-of date before then (it is not deployed).

`daily.yml` stays disabled; no gap read and no deployment.
