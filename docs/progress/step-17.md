# Progress log: Step 17, monitoring, retraining and replay

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Step 17: Monitoring, retraining and replay (2026-11-10 to 2026-11-17)

Approved by Aakrisht on 2026-11-10 with nine decisions (docs/step17_plan.md), written as ADRs 0076 to 0081 (Accepted) before each part was built; his decisions of 2026-11-16 added the drift reference at the seed date (ADR 0076 amended), main as production with a network guard in tests, the replay check for the reviewers, and the Neon writes from his hotspot. Read-only on Neon from the laptop since 2026-11-10: port 5432 is blocked on this network.

### Part 0: parity 5a's tolerance (ADR 0038 amended)

Layer 5a compares `risk_12m` and `risk_24m` within 1e-12 (ADR 0034's reproduction tolerance), every other column exactly; the Linux-container reproduction is the evidence (`5d7e27c` (now `e14bf38`), a test that a difference above 1e-12 still fails). Rerun on 2026-11-10: equal, largest risk difference 1.4e-17, 5,112 live versions read from Neon.

### Part 1: grading (ADRs 0077 and 0079)

- `monitor.grading`: for each prediction date and model, each horizon, each landmark index (and all) and each group (all, flagged): counts and the harness's IPCW AUC, Brier score, calibration slope and intercept and lift at 10%, matured or partial-horizon. Trials with a status reversal are left out (Section 6; `d98cb0d` (now `8472e9e`), found during the run).
- Migration 0007: `source` ('live' or 'replay') in the grades' key, `monitoring.drift`, and read-only views in `serving` for the API role. Applied on Neon at 15:04 UTC on 2026-11-10 with no daily run in progress; Neon 283.5 MB before, 275.3 MB on the next full run's measurement (2026-11-14).
- `grade.yml`, monthly (the 2nd at 12:00 UTC), reads Neon's score files and outcome events, never the dataset. A manual dispatch graded the 89,011 predictions of the score file of data date 2026-11-13 into 20 rows. **The forced failure:** run 43899383438 with `fail_on_purpose` opened issue #11 ("Monthly grading failed", error class GradingFailed), closed afterwards with a comment.

### Part 2: the replay (ADR 0078)

- The replay model: M4 with the tuned settings fitted as of 2023-01-01 like a walk-forward origin: 239,921 trials, 1,052,557 landmark rows, 3,027,077 intervals, 35,064 feature rows the main build lacked, 1,536 rounds, fit 566 s (689 s in all); MLflow run c70cbb7c, tagged replay, never registered.
- Scores: all 78 Fridays from 2023-01-06 to 2024-06-28, about 77,000 to 81,000 trials a date, 46 to 162 s a date, resumable quarterly chunks of 20 to 26 minutes.
- Grades (local Postgres; 1,560 rows; status reversals and trials ended by the prediction date left out, after the review): 12-month AUC mean 0.7506 (0.7356 to 0.7583 over the dates), calibration slope 0.869; 24-month AUC 0.7363 (0.7290 to 0.7405), slope 0.842; flagged trials 0.7441 at 12 months; about 60,900 rows a date. Monitoring evidence of the champion's method, never a registered result. The local screenshot was taken before the review's fixes (12-month mean 0.7521 then). **Waiting for Neon:** `uv run python -m trialpulse.monitor.replay grade --target neon`.

### Part 3: the Model health page and its endpoints

`/v1/monitoring/performance`, `/v1/monitoring/drift` and `/v1/monitoring/promotions` read the serving views (`b86e668` (now `d175ab0`)); the page shows replay and live grades apart (the replay labeled as not a registered result), the latest drift week and the promotion decisions. Live on Render since `d6ac893` (now `e51864a`). The local page with every section filled: `docs/figures/dashboard_model_health_step17_local.png`.

### Part 4: drift (ADR 0076, amended 2026-11-16)

- The step ends every full run after publication has committed, inside the keep-alive with no transaction open; a failure is recorded, opens or reuses "Drift step failed" and never fails the run. Evidently's PSI test (threshold 0.1) in the `drift` dependency group, installed only in the daily job's environment (Evidently 0.7.23; it pulls in no dataset client, checked by tests/test_workflows.py).
- **Time added to a full run:** 28.5 s of 579 s in the local full run of 2026-11-16 (run 48, real Evidently); 18.2 s for the step alone on 88,759 trials.
- **The reference, amended:** against the champion's training rows, 17 of 53 features drifted on day one (32%), structure rather than drift. The reference is now the 88,426 trials served on 2026-11-03 (`aa163cf` (now `ee80e4e`)). Two method changes flagged below. Result, the daily job's own step on local Postgres, on the trials served on 2026-11-09: **0 of 52 features drifted**, neither risk, largest PSI 0.044. The first live drift summary is due with the next full run, for data date 2026-11-20 (about 2026-11-21 UTC); the new reference must be on main before it.

### Part 5: the retrain and the gate (ADR 0080)

- One full cycle on 2026-11-16 (`--target local --from-5a`, since Neon is out of reach): data date 2026-11-09, 1,460,970 landmark rows, 4,282,845 intervals, 1,626 rounds, fit 831 s, 1,194 s in all, peak 13.2 GB private memory. Spearman agreement with the champion's risks 0.978 at both horizons. Decision: "not promoted: no window after the champion's training data with matured outcomes yet", logged to MLflow (run 89dad3ee) and local `monitoring.promotions`. **Waiting for Neon:** `uv run python -m trialpulse.monitor.retrain --target neon`.
- The gate's comparison (`efd4415` (now `36778d2`)): once a window exists, a challenger fitted as of the window's first graded date and the champion score the window's latest 3 monthly dates, both graded against the final cohort; tested on synthetic data with known answers (promote at equal AUC and slope 0.990; refuse on AUC 0.486; refuse on slope 0.330). A smoke run on real data with a pretend window took 1,415 s more (about 44 minutes in all).
- The quarterly task's commands are in docs/deploy.md, Part 5; not registered.

### Part 6: alerts (ADR 0081)

One GitHub issue per kind ("Alert: <kind>", opened or reused) from the daily job: watermark lag over 3 days, quarantine over 1% of a run's records, drift on over 20% of features, the latest matured live 12-month AUC below 0.7122 (the lowest registered lower bound). Thresholds in config/project.yaml (`alerts`).

### The review (two reviewers, 2026-11-17)

Two independent reviewers with distinct lenses (numbers and point-in-time; operations, contracts and documents), each with mutation tests in a worktree; every finding verified by me before acting.

| Finding | Verdict | Done |
| --- | --- | --- |
| N1 (high): an open trial censored at the data date itself got no weight in partial-horizon grades and on the horizon's last day (the gate's window end): AUC of stops against completions only | Confirmed (synthetic: 0.9652 against the true 0.9978) | Open trials censored at the end of the data date; a test through `live_outcomes` that fails on the old code (`3bd5b9a` (now `32e7858`)) |
| N2 (medium): the replay and the window kept rows whose trial the final cohort had ended or censored by the prediction date (1,431,639 of 6,181,236 replay rows) | Confirmed (the landmark rows leave them out) | Left out and counted; replay regraded locally: 12-month AUC 0.7521 to 0.7506 (`3bd5b9a` (now `32e7858`)) |
| N3 (low): a live lapse is final in grading, unlike ADR 0014's cohort rule | A difference ADR 0077 states | None |
| N4 and F1 (low): "53 features" in the drift module's text | Confirmed (SPEC.md was already current) | `6485d33` (now `e777751`) |
| F3 (high): the challenger's run did not log meta.json, so a by-hand promotion would break the daily fetch | Confirmed (`retrain.py` logged `meta["files"]` only) | Logged with the bundle; tested (`a231310` (now `9c431c7`)) |
| F4 (medium): an error in the Alerts step failed a successful daily run | Confirmed | `continue-on-error`; `always()` on the step and the job tested (mutant M6 survived before) (`fe4f84c` (now `0b2b231`)) |
| F6 (medium): SPEC.md's Step 17 verify commands name modules and a workflow that do not exist | Confirmed | ADR 0082, proposed for Aakrisht (`6485d33` (now `e777751`)) |
| F2 (medium): the masking of unexpected errors missed IP literals, libpq's server names, keyword passwords, user:password@host, onrender.com | Confirmed | Masked, each form tested (`718bd82` (now `a03b51d`)) |
| F5 (low): the network guard missed psycopg's C sockets and asyncio's Windows loop for IP literals | Confirmed (the reviewer's probe) | Both guarded and tested; UDP and gethostbyname stated as outside (`d80e041` (now `be6a89f`)) |
| M3 (low): migration 0007's grant to the API role is untested | Confirmed; the role's default privileges cover the views too | None |
| Alert issues get about two comments a day while open (two crons) | Confirmed | None; noted for Aakrisht |
| Drift atom threshold mutant not caught in the main environment | The Evidently test (drift environment, CI) covers the method | None |

**The replay check (Aakrisht's item 4), by the numbers reviewer:** no label or feature after any prediction date (`score()` reads versions posted by the date, the sponsor class as of the date, outcomes only after it), and a training cutoff of 2023-01-01 (the as-of-origin cohort, early stopping inside it, the walk-forward guard refusing anything later). Pooled 12-month AUC over the 78 dates with a 95% cluster bootstrap by trial (200 resamples, censoring weights held at the full data's), trials ended by the prediction date left out: all 0.7507 (0.7441 to 0.7561), flagged 0.7439 (0.7322 to 0.7548), unflagged 0.7532 (0.7457 to 0.7597). By landmark index (unflagged): 0.7116 at index 0, rising to 0.7571 at 5, 0.7395 at 6. Why it sits above the registered 0.72 to 0.73: index 0 alone (0.712) is close to them; pooling trial ages raises the AUC, since the early-stop rate climbs with age (IPCW rate 0.019 at index 0 against about 0.05 at indexes 4 to 6); features are computed on the scoring date, not frozen at the landmark (ADR 0034); the period is 2023 to 2024; index 6 holds 30% of the rows. It stays monitoring evidence.

### The hotspot session (2026-11-17)

Aakrisht's decisions of 2026-11-17: ADR 0082 accepted; drift option C; a resilient backup. Every Neon step ran from his phone's hotspot (the Wi-Fi blocks port 5432), with no daily run in progress (`gh run list --workflow daily.yml --limit 1`: the last run completed 2026-11-16 07:06 UTC), and each was checked read-only afterwards.

| Neon step | Result | Checked read-only |
| --- | --- | --- |
| 1. Backup, then restore | `data/backups/2026-11-16` (UTC date): 19 tables, 759,092 rows, 69.2 MB, 133 s | Restored into local `trialpulse_restore`: equal on all 19 tables and 759,092 rows (11.4 s) |
| 2. The task script by hand | `scripts/backup_weekly.ps1` exited 0 without touching Neon: "recent backup: 2026-11-16 ... a backup under 7 days old exists: nothing to do" | |
| 3. The replay grades | 1,560 rows, 78 dates | Neon and local Postgres: 1,560 replay rows, 78 dates, 12-month mean AUC 0.7506 on both |
| 3b. The live grades again | `grade.yml` dispatched (run 43955921437, success), so the 20 live rows carry the N1 fix | 89,011 predictions of 2026-11-13, all open trials counted as controls (`n_open` 89,011; before the fix 0 would have counted) |
| 4. The retrain, `--target neon` | Data date 2026-11-13, Neon's live rows read (9,644 live versions), 1,462,545 landmark rows, 4,287,993 intervals, 1,323 rounds, fit 735 s, 1,114 s in all; Spearman 0.980 with the champion at both horizons; "not promoted: no window after the champion's training data with matured outcomes yet"; MLflow run 6483da96 | The row in `monitoring.promotions` and in the API's view `serving.monitoring_promotions` |
| 5. Neon's size | 263.2 MB, 436.8 MB under the 700 MB line | |

**The backup, made resilient** (`4de1ec9` (now `2fc6c0e`)): the task script exits 0 without touching Neon when a finished backup under 7 days old exists (`backup recent`, which never connects); otherwise it backs up and runs `backup report`, which opens or comments on the issue "Weekly backup failed" (date and exit code only) and closes it on the next success. With a daily trigger (Aakrisht changes it; the commands are in docs/deploy.md, Part 4), a day without Neon is retried the next day. docs/deploy.md says the backup and the monthly retention need a network that reaches Neon. Six tests cover the skip and the issue logic.

**Drift, option C** (`99dd021` (now `78cde62`), ADR 0076 amended): a sensitivity check before relying on "0 of 52" found that Evidently's PSI bins a numeric column with more than 20 values by width over the joint range, so a long tail hid a half-standard-deviation shift in 8 of 22 numeric features. Such a column is now compared by its position in the 2026-11-03 reference distribution. On the step's own comparison: synthetic unchanged 0 of 4, shifted 4 of 4; real 2026-11-03 against 2026-11-09 0 of 52 (largest PSI 0.031); each of the 22 numeric features shifted, 22 of 22 (smallest 2.007); both risks shifted, 2 of 2. The per-column PSI is in the ADR.

### Decisions made on my own (flagged)

1. **The window-blind challenger** (ADR 0080, note 1): the gate compares the champion with a challenger fitted as of the window's first graded date, not with the all-data challenger, which has seen the window's outcomes. Alternative: the all-data challenger on the window (biased towards it).
2. **Three window dates** (`retraining.window_dates`), to keep the retrain under an hour. Alternative: six.
3. **A promotion moves no alias by itself:** recorded, then moved by hand (`scoring.champion --register-run`, docs/deploy.md Part 5), since the model statement changes with it. Alternative: the retrain moves the alias.
4. **The challenger's meta.json carries no `version`,** so a registered challenger fetches as the registry's version (the fetch refuses any other).
5. **`--from-5a`:** the retrain can reuse parity 5a's warehouse when Neon is out of reach. The one cycle ran this way.
6. **Drift: point masses of continuous columns kept exactly** (the first seed-date reference flagged 7 features between days six days apart). Alternative: PSI computed on the reference's own bins without Evidently.
7. **Drift: the count of open trials leaves the PSI columns** (one number per date; 52 features compared, not 53). Alternative: an always-drifted column.
8. **`cli.run` masks unexpected errors:** a bug's traceback is printed with addresses and host names masked and the command exits 1, instead of the error propagating (the backup of 2026-11-15 logged a host name). Alternative: masking in each command.
9. **Grades leave out status reversals** on both paths (Section 6), found during the run.

### What went wrong

- **CI was red on four pushes** (`19955a6` (now `c048470`), `fc1067c` (now `e08628b`), `b86e668` (now `d175ab0`), `57b7f87` (now `3001ad4`)), pushed without waiting for CI; Render deployed none of them. The causes: a head test pinned the old revision, the migrations test lacked the drift table, and two daily-job tests without respx called the live ClinicalTrials.gov API. Fixed in `d6ac893` (now `e51864a`). Since then: the working notes' rule (main is production) and the network guard (`5e3ef4f` (now `4301221`)).
- **A Neon host name was printed to my console** by a connection timeout on 2026-11-16 (not in any file). The scan: no tracked file holds a real host or a connection string; one log did (`data/logs/backup_20261115.log`, from the scheduled backup's failure), now redacted.
- **The weekly backup of 2026-11-15 failed** on a name lookup of Neon's host (the network). The next one runs on 2026-11-22; a backup is part of the hotspot session.
