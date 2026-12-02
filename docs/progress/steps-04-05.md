# Progress log: Steps 4 and 5, the cohort and the exploratory analysis

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Step 4: Cohort, outcomes and landmarks

Date: 2026-09-30 to 2026-10-06. Status: **approved by Aakrisht on 2026-10-07** and verified on his machine (see "Review of 2026-10-07" below).

### What was built

- **ADRs 0013 and 0014**, written first as instructed, accepted by Aakrisht on 2026-10-05 and added to the SPEC.md Amendments:
  - ADR 0013: the population is decided at each landmark, from the version in effect then.
  - ADR 0014: UNKNOWN is derived from the registry's rule on versioned fields. The dataset stores the registry's computed UNKNOWN over the latest version's submitted status, which it keeps in `last_known_status`.
- **A change back into Step 3** (approved): `last_known_status` in the canonical contract (API v2 `statusModule.lastKnownStatus`), the warehouse (schema version 2) and `live.study_versions` (Alembic revision 0002). pyarrow (approved) carries text batches and version chunks to the workers, and the version stage is read once instead of once per chunk.
- `src/trialpulse/cohort/`:
  - `rules.py`: the constants from `config/project.yaml`, the submitted status, and the lapse rule, each in SQL and as a Python twin;
  - `outcomes.py`: the state sequence per trial, and one outcome per trial (the first terminal version, reversals, censoring under the UNKNOWN rule or at the cutoff);
  - `landmarks.py`: candidates at t0 + 6k months, the state at each landmark (an as-of join), the population and at-risk rules, and the reason every rejected candidate failed;
  - `person_period.py`: up to four 6-month intervals per landmark, and `training_rows`, which applies administrative censoring at a walk-forward origin with a filter and a recode;
  - `audit.py`, `build.py`: `uv run python -m trialpulse.cohort.build` writes `data/cohort/{landmarks,person_period,outcomes}.parquet`, the sanity table, and part 2 of `docs/data_audit.md`.
- `src/trialpulse/reports.py`: each audit part regenerates only its own section of `docs/data_audit.md`.
- `config/project.yaml`: `unknown_rule` (the four lapsing statuses, 24 months), validated in `config.py`.
- Tests: `tests/cohort/` (52 tests) and `tests/test_reports.py`, plus additions in `tests/warehouse/` and `tests/test_config.py`.
- The `slow` marker: a default local run (410 tests) skips 7 slow ones (two extra warehouse builds, one with a worker pool, the Streamlit app runs and the real-data sample check); CI runs all 417. Measured on this machine while a browser and other applications were running: 45 seconds for the default run and 57 for the full one (72 for the default run before the last two changes). Two changes made the difference: the warehouse tests share one synthetic warehouse per session, and the tests share one TLS context instead of loading the CA bundle for every HTTP client (about 0.15 seconds each, some 70 times).

### Acceptance criteria

| Criterion | Result |
| --- | --- |
| Mini-history tests: withdrawn at month 3, terminated at month 20, completed at month 8, UNKNOWN at month 30, open at cutoff, a reversal, registration after start, missing dates | **Met.** `tests/cohort/test_cohort.py`: `test_withdrawn_at_month_3`, `test_terminated_at_month_20`, `test_completed_at_month_8`, `test_unknown_at_month_30_is_censored_at_its_verification`, `test_open_at_the_cutoff`, `test_a_reversal_is_excluded_and_counted`, `test_registration_after_start_counts_from_registration`, `test_missing_dates` (no completion date, no verification date, no first-post date) |
| Added by Aakrisht: unknown by the derived rule with no UNKNOWN version; study type changing between versions; a status reversal | **Met.** `test_unknown_by_the_derived_rule_without_an_unknown_version`, `test_study_type_is_decided_at_each_landmark`, `test_a_reversal_is_excluded_and_counted` (two forms, one reopened on the same day) |
| Aalen-Johansen sanity table printed and saved, by sponsor class (ADR 0006) | **Met in my shell.** Printed by the build, saved in `docs/data_audit.md` part 2 and `data/cohort/aj_sanity_by_sponsor_class.csv`. Early-stop CIF from L0 (landmarks before 2018-01-01, Section 10): 2.0% at 12 months and 5.0% at 24 months overall; INDUSTRY 3.5% and 7.0%; the other classes 0.8% to 1.5% and 2.7% to 4.2% (the UNKNOWN sponsor class, 66 trials, has no early stop in 24 months) |
| The landmark output satisfies the Step 8 input contract exactly | **Met.** `data/cohort/landmarks.parquet` has trial_id, landmark_index, landmark_date, event, event_date and `stratum` (M0's feature), and nothing else; `test_the_landmarks_file_is_the_step_8_input_contract` loads it with the harness's own `load_landmark_rows`. M0 ran on it (below) |
| The person-period table feeds the discrete-time models without reshaping | **Met.** One row per (trial, landmark, interval) with `interval` (j), `outcome` (0 continue, 1 stop, 2 complete) and the landmark's features; `training_rows(rows, origin)` gives an origin's training set by filtering and recoding only (`tests/cohort/test_person_period.py`). With no covariates the rows reproduce Aalen-Johansen's CIF (0.0319 against 0.0318 at 12 months on the 2016 origin), the property Section 9 requires of the discrete-time models |
| M0 through the Step 8 harness on the development origins (closes Step 8's last criterion) | **Met in my shell.** `uv run python -m trialpulse.eval.walkforward --model m0 --origins dev`, 1,000 resamples, 12 minutes, 0 invalid resamples, no unlock (results below) |

### Results

- **Cohort** (`uv run python -m trialpulse.cohort.build`, about 18 seconds; a second build is identical): 330,121 trials with at least one landmark row; 1,448,969 landmark rows (328,421 at L0, falling to 99,965 at L6); 4,245,278 person-period rows; 604,583 trial outcomes.
- **Funnel:** 604,583 trials in the warehouse; 556,296 first posted from 2008; 422,927 of them interventional in some version; 3,065 excluded for a reversal. Of the 419,862 left, 89,741 have no landmark row: 51,697 were already terminal when first posted (registered after they ended), 35,938 are censored at registration under the UNKNOWN rule (never verified again), and 2,106 are not interventional, or lapsed, at every landmark.
- **Outcomes of cohort trials:** 34,255 early stops (22,446 terminated, 11,809 withdrawn), 176,659 completed, 28,013 censored under the UNKNOWN rule, 91,194 open at the cutoff.
- **UNKNOWN:** the registry's label is fully contained in the derived rule (55,942 trials with both, 8,098 by the rule only, 0 by the label only). 43,348 trials had a lapsed state followed by a later version; 39,919 of them have an outcome or are open at the cutoff, which censoring at the first lapse would have discarded.
- **Point-in-time population:** 16,525 landmark candidates were rejected because the trial was not interventional on that date (ADR 0013); 31,502 because the state was lapsed on that date (ADR 0014); 20 because no version was public yet.
- **M0 on the development origins** (sponsor class at L as the only feature; pooled over landmark indices; 95% cluster-bootstrap intervals):

  | Origin | Evaluation rows (trials) | Horizon | AUC | Brier | Lift at 10% | Calibration slope |
  | --- | --- | --- | --- | --- | --- | --- |
  | 2016-01-01 | 76,734 (46,327) | 12 months | 0.543 (0.532 to 0.557) | 0.0325 | 1.41 | 0.88 |
  | 2016-01-01 | 76,734 (46,327) | 24 months | 0.534 (0.525 to 0.544) | 0.0597 | 1.25 | 1.22 |
  | 2017-01-01 | 82,627 (49,416) | 12 months | 0.551 (0.541 to 0.563) | 0.0310 | 1.58 | 1.09 |
  | 2017-01-01 | 82,627 (49,416) | 24 months | 0.534 (0.526 to 0.542) | 0.0590 | 1.25 | 1.32 |

  This is the base-rate floor the later models must beat: sponsor class alone carries a little signal. The full table for Step 9 goes in `docs/results_dev.md` then; the JSON is `data/results/walkforward/m0_dev.json`.
- **Warehouse rebuild** (new schema): build F on an idle machine gave the same row counts and checksums as build E for all six tables, in 485 seconds (8.1 minutes; about 18 minutes before the pyarrow path). `texts` and `trials` are also identical to the Step 3 builds. Build G, after the review fixes to the build code, is identical again.
- **Source parity, repeated on 2026-10-05** with `last_known_status` in the contract: 191 of 199 unchanged trials identical in every column; the 8 differences all have a known registry-side cause (5 UNKNOWN set without a version, with API v2's `lastKnownStatus` equal to the status the dataset holds; 3 sponsor renames). The implemented UNKNOWN rule agrees with the live registry for all 199.

### Independent review (2026-10-06)

Two independent reviewers, as instructed (the earlier four-reviewer attempts failed on a network outage and then the session limit). One covered outcomes, censoring and landmarks against Section 6 and ADRs 0013 and 0014; the other the Step 3 contract change, the fit with the Step 8 contract, and test adequacy. Every finding was verified before acting on it.

**What they confirmed.**

- Reviewer 1 re-derived every outcome and every landmark decision on the real warehouse with its own SQL written from the ADR text: 0 mismatches over 604,583 trials and 2,939,034 landmark candidates, and the audit's arithmetic is consistent.
- Reviewer 2 recomputed `stratum` from the warehouse for all 1,448,969 landmark rows (0 differences), found the Arrow chunk path free of dropped, duplicated or reordered rows at any chunk size, and the content hash identical between the offline path and `canonical_from_api_v2` for the same record.

**Findings and what was done** (commit `a3595ed` (now `4533439`) and the review-fix commits after it):

| Finding | Verified | Action |
| --- | --- | --- |
| Person-period intervals that straddle the end of observation kept events and dropped continuations, biasing hazards upward (both reviewers) | Yes: origin 2016, no-covariate CIF at 12 months 0.0332 against Aalen-Johansen's 0.0318 | Fixed: such intervals are dropped for every trial (0.0319 after). Recorded as **ADR 0015, proposed**, because it refines Section 6's wording |
| Walk-forward training labels are the final ones truncated at T, not the cohort as it would have been built at T (both reviewers) | Yes, by construction; reviewer 1 sized it: origin 2016, 405,251 training landmark rows built against 399,905 as of T | **Not changed. Open question 1 below** |
| A version shown UNKNOWN without `last_known_status` was treated as neither open nor lapsed | Yes, on a mini history; 0 such versions in the dataset | Fixed: lapsed from its post date, and a reversal after a terminal version; tested |
| States follow post dates and events follow version numbers, unchecked | Yes; 0 out-of-order versions in the dataset | Fixed: the build refuses out-of-order versions; tested |
| The audit's "lapse resolved by a later version" overcounted | Yes: 3,429 of the 43,348 are censored under the rule anyway | Fixed: the audit reports both numbers |
| ADR 0014's Context implied the rule keeps never-updated trials in the risk set | Yes: 35,938 eligible trials are censored at or before registration | ADR Context corrected and the figure added to its Consequences. **Open question 2 below** |
| Tests did not pin several rules: 15 mutants survived (first of several terminal versions, stratum at the landmark, the completion reference, same-day ties, relabeled trials, boundary days, the cutoff filter) | Yes, reproduced on a scratch copy of the code | 15 cohort tests added; all 15 mutants, and 5 more for the new fixes, are now killed |
| The sponsor lookup could hold two rows for one key (a missing and an empty name), duplicating versions (latent since Step 3) | Yes: the new test fails on the previous code | Fixed and tested |
| A BIGINT column with a NULL passed through float64 in the chunk conversion, changing integers above 2^53 (latent) | Yes: the new test fails on the previous code | Fixed (nullable types straight from Arrow) and tested |
| Section replacement split on any line starting with "# "; part 2 did not say which warehouse it came from | Yes | Fixed: only part headings separate parts; part 2 states the revision, schema version and versions checksum; unit tests added |
| The content hash covers the registry's computed UNKNOWN, so one version would hash two ways before and after the registry flips it | Yes | **Not changed. Open question 3 below** (a Step 14 decision); the API v2 parity test now covers an UNKNOWN version |

### Decisions (approved on 2026-10-07)

1. **ADR 0015 (accepted on 2026-10-07):** an interval counts only if it ended within the observation window (the data cutoff, or the origin when training). Implemented, since the alternative is measurably biased.
2. **A bare UNKNOWN** (no `last_known_status`) is lapsed from its post date; after a terminal version it is a reversal. None exists in the dataset; a live record could carry one.
3. **Out-of-order versions are refused** by the cohort build instead of being interpreted.
4. **`landmarks.parquet` holds only the contract columns and `stratum`** (the lead sponsor class of the state at L, "MISSING" when absent). Everything else about a trial's outcome is in `outcomes.parquet`, so that no label-derived column can reach a model as a feature.
5. **Person-period conventions:** intervals are (start, end]; an event on the end belongs to that interval (as the harness counts a stop on the horizon); a trial censored on the end keeps the interval (as Aalen-Johansen's risk set does).
6. **The sanity table** uses L0 landmarks before 2018-01-01 (Section 10) and 365.25 / 12 days per month.
7. **Slow tests:** the test-lock tests stay in the default run although they take about 7 seconds, because they guard the lock; the warehouse tests share one synthetic warehouse per session; `tests/conftest.py` makes every test share one default TLS context by wrapping an httpx helper (test-only, and skipped if a future httpx drops the helper).
8. **One more API v2 request** on 2026-10-05, to repeat the parity sample with the new column.

### Open questions (answered on 2026-10-07, see the review below)

1. **Should walk-forward training labels be rebuilt as of each origin T?** Today the cohort is built once at the data cutoff and training rows are truncated at T, as Section 6 words it ("every outcome administratively censored at T"). Two things are then decided with hindsight: which trials are censored under the UNKNOWN rule and where, and which trials are excluded as reversals. Sizes at origin 2016 (reviewer 1): 19,314 of 405,251 training landmark rows exist only with hindsight (mostly lapsed at T and resolved later), 13,968 would exist only as of T (10,961 from UNKNOWN censoring decided after T, 3,007 from reversals after T), and 13,960 common rows have a different censoring date. No event label differs. Options:
   - (a) **Build each origin's training labels as of T** (`CohortRules.from_config(cfg, cutoff=T)` already supports it; the harness would read one training file per origin). The training set is then what a model trained at T would have seen, which is also what production retraining sees. **Recommended**, before Step 9 fits anything beyond M0.
   - (b) Keep hindsight labels and state the limitation in the preregistration and the model card.
   - (c) As (a) for the UNKNOWN rule only, keeping the reversal exclusion with hindsight as Section 6 mandates.

   Each changes how Section 6 is read and the approved Step 8 harness, so it needs an ADR. M0's numbers would move slightly.
2. **Trials censored at or before registration.** Under ADR 0014 a trial whose last state is lapsed is censored at that state's status verified date, stored as the first day of its month. For 35,938 eligible trials (8.6%) that is not after registration, so they have no landmark row (the old definition gave them none either). Options: (a) keep as approved, **recommended for the main analysis**: these rows would carry no follow-up, and AUC does not change; (b) censor at the end of the verified month, or at the last state's post date if later, so that they keep an L0 row with a few days of follow-up. Either way the Step 11 sensitivity analysis (UNKNOWN as an early stop) needs these rows and the landmarks between a trial's last verification and its lapse, so it needs its own cohort variant.
3. **The content hash and the registry's computed UNKNOWN (before Step 14).** A version bootstrapped from the dataset as RECRUITING and fetched from API v2 after the registry flips it to UNKNOWN hashes differently, although no version was posted (5 of 199 trials in the parity sample). With the live key (nct_id, post date, content hash) that would store one version twice. Options: (a) hash the submitted status instead of the shown status and `last_known_status`, **recommended**; (b) key live versions by (nct_id, post date) and treat the flip as an update. (a) changes the Step 3 contract and every content hash, so it needs approval and a warehouse rebuild (8 minutes).

### Blocked, skipped or deferred

- **`docs/results_dev.md` is not written.** M0's development results are in this file and in `data/results/walkforward/m0_dev.json`; the results document belongs to Step 9.
- **The UNKNOWN sensitivity analysis** (Step 11) is not built; `outcomes.parquet` records each trial's lapse date for it (see open question 2).
- **Your local database is at revision 0001.** `uv run alembic upgrade head` applies 0002 (one added column).
- **Build D failed at its last step** (the audit) because I edited `config/project.yaml` while it ran; its process held the old config class. No code defect; builds E, F and G are the valid ones.
- The daily Step 6 sample labeling was not run (yours).

### Files touched

- New: `src/trialpulse/cohort/{__init__,rules,outcomes,landmarks,person_period,audit,build}.py`, `src/trialpulse/reports.py`, `alembic/versions/0002_last_known_status.py`, `tests/cohort/{conftest,test_cohort,test_rules,test_person_period,test_build}.py`, `tests/test_reports.py`, `tests/conftest.py`, `docs/adr/0013-population-decided-at-each-landmark.md`, `docs/adr/0014-unknown-from-the-registry-rule.md`, `docs/adr/0015-intervals-end-within-the-observation-window.md`.
- Changed: `SPEC.md` (Amendments: ADRs 0012, 0013, 0014), `config/project.yaml`, `src/trialpulse/config.py`, `src/trialpulse/contracts/versions.py`, `src/trialpulse/warehouse/{build,audit,parity}.py`, `tests/warehouse/{conftest,test_build,test_migrations,test_parity}.py`, `tests/test_config.py`, `tests/nlp/{test_labeling_app,test_llm_labeler}.py`, `pyproject.toml`, `uv.lock`, `.github/workflows/ci.yml`, `docs/data_audit.md`, `docs/adr/0012-canonical-text-and-individual-sponsors.md`, `docs/progress.md`, `docs/interview_notes.md`.

### Verify (PowerShell)

Light on purpose: no warehouse rebuild (builds E, F and G ran on this machine with identical checksums). The cohort build takes about 20 seconds and should print "Identical to the previous build: yes".

```powershell
uv sync
uv run alembic upgrade head
uv run alembic current
uv run python -m trialpulse.cohort.build
uv run pytest -q
uv run pytest -q -m "slow or not slow"
```

Optional, about 12 minutes (M0 on the development origins, 1,000 resamples; it rewrites `data/results/walkforward/m0_dev.json`):

```powershell
uv run python -m trialpulse.eval.walkforward --model m0 --origins dev
```

Then open `docs/data_audit.md` (part 2).

### Review of 2026-10-07 (Aakrisht)

**Approved.** Aakrisht verified Step 4 on his machine: migration 0002 applied, the cohort build identical to the previous build, 410 tests passed.

- **ADR 0015 is accepted;** its line is in the SPEC.md Amendments. The other Step 4 decisions are approved as listed.
- **Open question 1: yes.** Walk-forward training labels are rebuilt as of each origin, so that a training row's outcome, censoring, lapse resolution and reversal exclusion use only versions posted before the origin; evaluation rows keep outcomes through the data cutoff. Recorded as ADR 0016 and implemented (see "Follow-up to Steps 4, 5 and 8" below).
- **Open question 2:** the 35,938 trials censored at or before registration are kept as approved.
- **Open question 3: yes,** the content hash will cover the submitted status. To be implemented at the start of Step 14 with its ADR ("Guidance for later steps", item 10).
- **The local backup branch from the commit split:** none exists. It was deleted on 2026-10-06 after the Step 4 push, and `git branch -a` shows only `main` and its remote.

## Step 5: Exploratory data analysis

Date: 2026-10-06 to 2026-10-07. Status: **approved by Aakrisht on 2026-10-07**, after the reproducibility fix described under "Review of 2026-10-07" below. Built on branch `provisional/step5-eda` under the extension of 2026-10-05, while Aakrisht was away, and merged into main through PR aakrisht-26/trialpulse#2 once its checks are green.

Checkpoints (one line per finished item):

- 2026-10-06: branch created from main at `0ab1da2` (now `d9c8108`); matplotlib added as a dependency (approved in the extension, for static PNG figures in `docs/figures/`).
- 2026-10-06: draft PR opened (aakrisht-26/trialpulse#2, "Provisional: Step 5 EDA (unreviewed)").
- 2026-10-06: the report generator is written (`src/trialpulse/eda/`); `docs/eda.md` and 9 figures regenerate from one command in about 15 seconds, identical on a second run.
- 2026-10-06: tests added (`tests/eda/`, on a synthetic registry with known answers).
- 2026-10-06: independent review by two reviewers (28 findings); every finding verified, then fixed or logged below.
- 2026-10-06: step report written here and in the draft PR description.
- 2026-10-07: Aakrisht's review found that regenerating changed `docs/eda.md`. Cause found (line endings), generator fixed, tests added, review recorded below.

### What was built

- `uv run python -m trialpulse.eda.report` regenerates `docs/eda.md` and the nine figures `docs/figures/eda_*.png` from the Step 4 cohort files, the warehouse and the Step 2 current-record snapshot. It reads no name and no free text.
- `src/trialpulse/eda/`:
  - `analysis.py`: the numbers (DuckDB SQL and the Aalen-Johansen estimator of Step 8).
  - `results.py`: everything computed once, so text, tables and figures share one source.
  - `refs.py`: figures and tables by name, numbered in one place.
  - `figures.py` and `charts.py`: matplotlib primitives and the nine figures.
  - `document.py`: the Markdown text, one function per section.
  - `findings.py`: the eight findings and the checks that refuse a finding the data no longer supports.
  - `report.py`: the command.
- `tests/eda/`: a synthetic registry of scripted trial histories and edge cases, run through the real cohort build, with Python twins of the EDA's rules.

The report's sections: early-stop cumulative incidence by sponsor class, registration year and landmark index, with UNKNOWN-rule censoring by sponsor class; phase (descriptive only, not used for modeling); the stop-versus-complete view; amendment signals at the 12-month landmark; registration lag; estimated post dates; the COVID period (descriptive only); eight findings with their modeling implications. The reasons section is left out, as instructed, and the report says so.

### Acceptance criteria

| Criterion | Met | Evidence |
| --- | --- | --- |
| One command regenerates everything | Yes | `uv run python -m trialpulse.eda.report` writes `docs/eda.md` and 9 PNG files in about 15 seconds, in my shell. A second run gives identical bytes (SHA-256 compared), and both reviewers regenerated the report byte for byte. A slow test compares a fresh regeneration with the committed files wherever the real data is on disk |
| Every claim in eda.md points to a figure or table | Yes | Every bullet of sections 1 to 7 and every finding cites one (tested). The numbers in a sentence are formatted from the results that fill the table it cites, a test checks that each percentage in a bullet appears in a table the bullet cites, and other tests check that sentences and table cells give each number to the right group |
| Modeling-relevant analysis uses landmarks before 2018-01-01 only (Section 10) | Yes, and stricter | Modeling-relevant functions keep landmarks before 2018-01-01 and also censor outcomes there, so they read nothing dated 2018 or later (decision 1 below). Tested row by row against a twin, including a trial whose 12-month landmark falls on 2018-01-01 and a trial terminated in 2018 |
| Phase uses the current-record phase, labeled "descriptive only, not used for modeling" | Yes | Section 2, its table caption, its bullets and Figure 3 carry the label (tested). The snapshot is read for nothing else |
| Anything later than 2018 is labeled "descriptive only" | Yes | The COVID section, its table, bullets, finding 8 and Figure 9; the rows from 2018 on in Tables 9 and 11; the divider on Figure 8 (tested). Figure 7 shows modeling years only |
| The reasons section is skipped | Yes | "Not in this report" says it waits for the final Step 6 labels |
| Ends with 5 to 8 findings and what each implies for modeling | Yes | Eight findings, each with evidence, citations and an implication. Each direction a finding states is checked against the numbers before the report is written |
| Lint, format, types and tests clean | Yes | In my shell: ruff, ruff format and mypy clean; default run and full run pass (numbers under Results). CI on the draft PR is green |

### Results

Numbers from `docs/eda.md` (landmarks before 2018-01-01, outcomes observed before 2018-01-01):

- 133,402 trials open at registration; 11,540 early stops observed. Early-stop cumulative incidence 2.0% at 12 months and 5.1% at 24.
- INDUSTRY 3.5% at 12 months against 1.3% for OTHER; 11.6% and 11.8% at 60 months. UNKNOWN-rule censoring within 60 months: 2.3% for INDUSTRY, 7.9% for OTHER.
- By 96 months 74.0% of trials have completed and 14.3% have stopped early; treating completion as censoring would give 29.3%.
- The 12-month incidence is 2.0% at registration and 3.9% to 4.0% from the 18-month landmark on.
- At the 12-month landmark (96,411 trials): 23.9% early stops within 24 months with a suspension on record against 6.5% without; 13.0% against 5.9% for trials still not yet recruiting; 8.0% against 6.4% where the primary completion date moved later. Where enrollment has closed: 2.4% against 6.9%, but 7.7% for the 585 trials that enrolled 10% or more below their first target.
- Registered in or before the start month: 5.9% at 24 months, against 4.1% and 3.0% for later registrants; the gap is in withdrawals.
- Post dates are ESTIMATED for every version through 2016 and for 11.9% of those posted in 2017. Where recorded before 2018, they trail submission by a median of 2 to 3 days.
- Descriptive only: new suspensions rose from 0.63 per 1,000 trials per month in 2017 to 2019 to 10.6 in April 2020, while terminations and withdrawals stayed near their earlier level.

Tests, in my shell: ruff, ruff format and mypy clean; default run 510 passed (10 slow tests deselected) in about 40 seconds; full run 520 passed. 102 of them are EDA tests (3 slow).

### Independent review (2026-10-06)

Two independent reviewers, as for Step 4. One re-derived the numbers with its own SQL and checked the point-in-time and Section 10 rules; the other checked every claim, the findings, the figures and the tests, with mutation testing on a scratch copy. Every finding was verified before acting on it.

**What they confirmed.** Every table re-derived from raw SQL matched the report (Tables 1 to 11 of the first version, including all ten amendment signals on 96,411 rows). On the real data, rewriting all 775,596 versions posted after the 12-month landmark changed no signal. No EDA query reads a name or a free text. Both regenerated the report byte for byte.

**Findings and what was done** (28 findings: 3 high, 14 medium, 11 low; the main ones):

| Finding | Verified | Action |
| --- | --- | --- |
| Finding 6 said the 2008 registration year differs "through registration timing"; the data say the opposite (2008 is higher inside every timing group). Found by me and by a reviewer | Yes: 12-month incidence 3.3% against 2.3% for prospective registrants, and higher in the other groups too | Rewritten: the report now says it does not explain 2008, and why timing cannot |
| "Enrollment target cut" counted actual enrollment as a target for a third of its rows; the pooled 6.8% against 6.8% hid two opposite cases (both reviewers) | Yes: 596 of 1,863 rows had an ACTUAL count | Enrollment signals split by enrollment type; a new signal for enrollment closed short of the target; finding 4 rewritten |
| Finding 7 drew a modeling rule from rows marked descriptive only, and Figure 8 had no label (both) | Yes | Its evidence now comes from versions posted before 2018 with an actual post date (new Table 12); Figure 8 carries the divider |
| Modeling-relevant numbers followed outcomes into the locked years: 39.9% of the early stops were dated 2018 or later | Yes: 7,671 of 19,211 | Outcomes are now censored at 2018-01-01 (decision 1). The conclusions moved by at most 0.4 points, as the reviewer had computed |
| UNKNOWN-rule censoring was never mentioned, and is three times as common for OTHER as for INDUSTRY | Yes | New Table 2 and a "Censoring" entry in "How to read"; finding 1 states the assumption. **Open question 1** |
| Registration timing changed its basis in 2017: start dates are given to the month through 2016, mostly to the day after | Yes: 100% month precision through 2016, 39% in 2017 | Timing and overdue signals are computed by calendar month for every trial; Table 9 shows the precision; finding 5 adds the implication |
| Finding 5 said a late registrant "can no longer be withdrawn"; 1,160 were | Yes | Reworded, with the withdrawn and terminated split added to Table 10 |
| Finding 1 put sponsor class into M2 and M3, which Section 9 defines without it | Yes | Reworded: it enters with the sponsor family. **Open question 2** |
| Finding 8 inferred that suspensions "carried less information" in 2020, which monthly rates cannot show, and proposed to pre-register it | Yes | The inference is removed; the report says it was not examined and that a Step 11 hypothesis must disclose these aggregates |
| Directions stated in findings and figure titles without a check | Yes | Every direction now has a check, and a test proves that each check is refused by a case of its own |
| Tests did not protect the boundaries of the EDA's own SQL (55 of 95 mutants survived): a version on the landmark day, a shared post date, the first locked day, month precision, missing inputs, thresholds, which number a sentence uses | Yes | The synthetic registry gained 24 edge cases, the SQL is compared row by row with Python twins, and tests read table cells, sentences and the arguments of each figure. 57 single mutations of the EDA code, the reviewer's survivors among them, are now all caught |
| A finding crashed, instead of refusing, when a signal's risk ratio was 0 or undefined | Found by the new test that runs the real findings on computed results | Fixed |
| Smaller ones: a suspension counted trials first registered as SUSPENDED; table denominators not stated; a truncated average; `SELECT *` naming the sponsor-name column; partial year labeled on Figure 7; shortened disclaimer on figures; the two month conventions | Yes | All fixed or stated in the report |

### Decisions (approved on 2026-10-07, with the flags in the review below)

1. **Outcomes in modeling-relevant analysis are censored at 2018-01-01**, in addition to using landmarks before that date. It is the stricter reading of "anything later is descriptive only", and it matches how training rows are censored at an origin (Section 6). The alternative, following outcomes to the data cutoff as the Step 4 sanity table does, gives the same conclusions (cells move by at most 0.4 points) and keeps the 2016 and 2017 rows of the registration-year table and the 10-year horizon. If this is accepted, the Step 4 sanity table in `docs/data_audit.md` could follow the same rule; it is unchanged here.
2. **The command refuses to write the report when a finding no longer holds.** The thresholds behind each direction are mine (`src/trialpulse/eda/findings.py`).
3. **Package layout:** nine modules under `src/trialpulse/eda/`, where SPEC.md Section 16 lists `report.py`.
4. **Analyses beyond the Step 5 list:** the landmark-index table, UNKNOWN-rule censoring by sponsor class, the early-stop incidence by registration timing with its withdrawn and terminated parts, the posting lag, suspensions in the COVID view.
5. **Signal definitions at the 12-month landmark:** 10% thresholds for enrollment changes, a 6-month quiet rule, "start overdue" and "primary completion passed" by calendar month, and the enrollment signals split by enrollment type.
6. **Dates are compared by calendar month** throughout the EDA, because the registry's precision changes in 2017.
7. **Grouping:** five phase groups and a "No current record" row; the three large sponsor classes and the rest pooled.
8. **Windows:** curves to 60 and 96 months; the COVID view from 2017 to 2023 in four periods; a suspension is a SUSPENDED version that follows a version with another status.
9. **Figures:** PNG at 150 dpi, the font bundled with matplotlib, a palette checked for color-vision deficiency, light theme only, identical bytes on every run; committed to git (about 0.8 MB).
10. **Later years** are shown and marked "descriptive only" in Tables 9 and 11 instead of being left out; Figure 7 shows modeling years only.
11. **No confidence intervals** in the EDA; the report says so.
12. **The disclaimer and the source line** are in `docs/eda.md` and on every figure (ADR 0008 names the README, the data card and the dashboard).
13. **Shared code:** `markdown_table` was added to `src/trialpulse/reports.py` (the two audit modules still use their own copies), and the 2018-01-01 date is reused from `cohort/audit.py` instead of living in `config/project.yaml`.
14. **Tests:** the document tests replace the findings with a stub, because the synthetic registry is not built to agree with the real one; one test runs the real findings on computed results; three tests are slow; the test that compares the committed report with a regeneration runs only where the real data is, so not in CI.
15. **A horizon of m months is m times 365.25 / 12 days**, as in the Step 4 sanity table. The Step 8 harness counts calendar months; the two differ only for an event exactly on the horizon day (a reviewer counted 1 such event among 2,633 early stops within 12 months).

### Open questions (answered on 2026-10-07, see the review below)

1. **Is one censoring curve enough for the IPCW metrics?** Section 6 specifies a single Kaplan-Meier estimate of the censoring distribution. Censoring under the UNKNOWN rule is 3.4 times as common for OTHER sponsors as for INDUSTRY (Table 2 of `docs/eda.md`), so censoring depends on a feature the models use. Options: (a) keep Section 6 as it is and report the UNKNOWN sensitivity analysis by sponsor class; (b) estimate the censoring curve by sponsor class, which changes a locked metric definition and the approved Step 8 harness, so it needs an ADR. **Recommended:** measure the effect of (b) on M0 at the development origins in Step 9, then decide with numbers.
2. **Sponsor class in M2 and M3.** Section 9 defines M2 as design features only and M3 as M2 plus amendment signals. Finding 1 shows that sponsor class matters early and fades, which a logistic model can only use with an interaction. Nothing was changed; adding sponsor class or an interaction to M2 or M3 would be an ADR.
3. **Enrollment type in the amendment family (Step 7).** Section 8 lists "enrollment target change ratio versus version 0". Finding 4 shows the ratio means different things before and after enrollment closes. **Recommended:** compute the target change only while the count is ESTIMATED and add "enrolled below the first target" once it is ACTUAL. A refinement of Section 8, so it needs approval.
4. **Date precision in features (Step 7).** Start and completion dates are given to the month through 2016 and mostly to the day from 2017, just before the locked test years. **Recommended:** compute lag, overdue and planned-duration features by calendar month, or carry the precision as a feature guard.
5. **The Step 11 pre-registration** should say that the COVID hypothesis was prompted by descriptive aggregates of the stress-test period (Table 13 of `docs/eda.md`).

### Review of 2026-10-07 (Aakrisht)

Aakrisht ran the verify commands on his machine: all 510 tests passed and the nine figures stayed identical, but regenerating the report changed `docs/eda.md` (`git status` showed ` M docs/eda.md`).

**What differed.** Line endings, and nothing else:

| | Bytes | Line endings | `git status` | `git diff` |
| --- | --- | --- | --- | --- |
| After `git switch provisional/step5-eda` | 31,501 | CRLF | clean | empty |
| After regenerating | 31,166 | LF | ` M docs/eda.md` | empty |

- The 335 bytes are one carriage return on each of the file's 335 lines. The regenerated file has the same blob hash as the committed one (`196db83`).
- Git for Windows on this machine has `core.autocrlf=true`, so it checks a text file out with CRLF. The generator always wrote LF.
- `git status` then reports the file as modified because its size no longer matches the size recorded at checkout. In that case git does not compare content, which is why `git diff` is empty.
- It did not show in my shell because my working copy was the generator's own output and never a fresh checkout. Reproduced on 2026-10-07 by checking the file out and regenerating.

**The fix** (commit `6192cb4` (now `95fc53d`)):

- `trialpulse.reports.write_text_if_changed` and `write_bytes_if_changed`: a generated file that already holds the same content is not touched, whatever its line endings, and a file that changes keeps the line endings it had. The report, its figures and `replace_section` (the data audit) use them. The command now says "Up to date" when nothing changed.
- `.gitattributes` pins LF for `docs/eda.md` and marks the figures binary, so a checkout holds the generator's own bytes on every machine.
- Run date and working directory: the report never depended on them, and tests now say so (no EDA module reads the clock or the current directory; running from another directory gives the same bytes).
- Tests that would have caught it: a report rewritten with CRLF, as git checks it out on Windows, must come back byte for byte and not even be rewritten; the committed report is regenerated from both line-ending forms. Putting the old behavior back on a scratch copy fails the new test.
- Replayed after the fix: switch to main and back, regenerate, and `git status` is empty.

**Approved once fixed.** Decisions 1 to 5 of the PR description are approved, and so are the other ten, unless one changes a locked definition, adds a dependency or changes main outside the PR. None adds a dependency and none changes main outside the PR. Three are flagged:

- **Decision 13, shared code.** The PR changes `src/trialpulse/reports.py`, which Steps 3 and 4 use: `markdown_table` is added, and since the fix `replace_section` writes through `write_text_if_changed`. The data audit is now left untouched when its content is unchanged and keeps its line endings; a new audit file gets LF where it used to get the platform's line endings. All inside the PR.
- **Decision 13, the 2018-01-01 date.** It is a constant in `cohort/audit.py`, not a value in `config/project.yaml`. It changes no locked definition, but it repeats one: it is the first locked origin of Section 6. A test now fails if the constant and the configuration ever disagree.
- **Decision 15, the length of a month.** The EDA and the Step 4 sanity table count a horizon of m months as m times 365.25 / 12 days, while the Step 8 harness, which computes every reported metric, counts calendar months as Section 6 says. No locked definition changes, and the two differ only for an event exactly on the horizon day. It stays as it is unless Aakrisht wants the EDA on calendar months.

One note under decision 1: the Step 4 sanity table in `docs/data_audit.md` still follows outcomes to the data cutoff. Changing it would be a change on main outside this PR, so it is left as it is.

**Answers to the open questions:**

1. **IPCW censoring weights:** estimated separately by sponsor class as the primary method, with the single curve as the sensitivity check. Recorded as an ADR with the implementation on main; it replaces the note logged for Step 11 in the Step 8 review.
2. **Sponsor class in M2 and M3:** yes, so that each rung contains the one before: M0 sponsor class, M2 plus design, M3 plus amendment signals, M4 plus everything else. To be recorded as an ADR in Step 10.
3. **Enrollment type** joins the amendment family in Step 7.
4. **Date precision:** every date-based feature is computed at calendar-month precision, so the 2017 change in date precision cannot become a signal.
5. **Pre-registration:** it discloses that the COVID hypothesis came from descriptive aggregates.

### Blocked, skipped or deferred

- **The reasons section** waits for the final Step 6 labels, as instructed.
- **No breakdown by therapeutic area** (ADR 0007).
- **The README is not touched.** Linking the EDA from it belongs to Step 18.
- **A shared "state at the landmark" helper.** The EDA has its own SQL for the state at a landmark, tested against a twin. A reviewer suggested one rule shared with the cohort module; Step 7 needs it for features anyway, so it is left for that step.
- **The real findings are checked against the real data only where the data is** (the slow test and the command itself). CI runs them on hand-written and synthetic results.
- The daily Step 6 sample labeling was not run (yours).

### Files touched

- New: `.gitattributes`, `src/trialpulse/eda/{__init__,analysis,results,refs,figures,charts,document,findings,report}.py`, `tests/eda/{conftest,test_analysis,test_findings,test_report,test_charts,test_figures}.py`, `docs/eda.md`, `docs/figures/eda_01_cif_by_sponsor_class.png` to `eda_09_covid_period_descriptive.png`.
- Changed: `pyproject.toml` and `uv.lock` (matplotlib), `src/trialpulse/reports.py` (`markdown_table`, `write_text_if_changed`, `write_bytes_if_changed`), `tests/test_reports.py`, `docs/progress.md`, `docs/interview_notes.md`.

### Verify (PowerShell)

On main after the merge. The report takes about 15 seconds, should print "Up to date" and should leave `git status` clean, because the committed report is what the command produces.

```powershell
git switch main
git pull
uv sync
uv run python -m trialpulse.eda.report
git status --short
uv run pytest -q
uv run pytest -q -m "slow or not slow"
```

Then open `docs/eda.md`.

## Follow-up to Steps 4, 5 and 8 (2026-10-07): training labels as of each origin, censoring weights by sponsor class

Date: 2026-10-07. Status: **approved by Aakrisht on 2026-10-07** and verified on his machine (see "Review of the follow-up" at the end of this section). Asked for in the review of Steps 4 and 5 on 2026-10-07.

### What was built

- **Training labels as of each origin (ADR 0016).** For each walk-forward origin T the cohort build now builds the cohort as it would have been built on T: only versions posted before T are known, and observation ends on T. A training row's outcome, its censoring, whether a lapse was resolved and whether its trial is excluded for a reversal use nothing posted on or after T. The build writes `data/cohort/training/origin_<date>/landmarks.parquet` and `person_period.parquet` for the five origins, with the same rules and code as the final cohort (`CohortRules.as_of(T)`). The harness reads the file of its origin and refuses training rows dated after it; the step that truncated the final cohort is gone, and so is `person_period.training_rows`.
- **IPCW censoring weights by sponsor class (ADR 0017).** Every IPCW metric (AUC, Brier score, lift, calibration slope and intercept) weights a row by a censoring curve fitted within its lead sponsor class at the landmark. The same metrics with one curve for all rows are reported beside them as the sensitivity check. A class with fewer than 200 rows in the slice being scored shares one pooled curve with the other small classes (`evaluation.censoring_min_rows`); that rule is mine and pending approval (open question 1).
- **Evaluation rows are unchanged:** the final cohort's landmarks, with outcomes through the data cutoff.

### Evidence

| What was asked | Met | Evidence |
| --- | --- | --- |
| Per-origin training labels, with tests | Yes | `tests/cohort/test_training.py` (18 tests on the mini histories: a termination, a reversal, a resolved lapse, an UNKNOWN censoring and a study type that an origin did not know yet; the origin day itself), and updates in `tests/cohort/test_build.py`, `tests/cohort/test_person_period.py` and `tests/eval/test_walkforward.py` |
| A test showing that a training label at origin T cannot change when versions after T are rewritten | Yes | `test_a_training_label_cannot_change_when_later_versions_are_rewritten`, for four origins: every version posted on or after T is rewritten or dropped and later versions are added to every trial; the landmark rows and the person-period rows of T are identical. A control shows the same rewrite changes the final cohort and a later origin. The same check on the real warehouse is below |
| Sponsor-class censoring weights, with tests | Yes | `tests/eval/test_censoring_groups.py` (14 tests): weights worked out by hand for two groups and for a censoring on the horizon day; on synthetic data with a known answer, by-class weights recover the share stopped early within 0.006 where the single curve is off by more than 0.03; the values a walk-forward run writes, for all rows and per landmark index, equal the metrics computed directly on each slice |
| M0 rerun on the development origins with both changes | Yes | Table below |
| Labeling status checked, no API calls | Yes | 3,325 of 10,000 ("Step 6 status" below) |
| Tests and checks clean | Yes | In my shell: ruff, ruff format and mypy clean; 557 passed and 11 deselected by default; 568 passed with the slow tests; the cohort build prints "Identical to the previous build: yes" on its second run; the EDA report prints "Up to date" and leaves the working tree clean |

The build's own count of how the training rows changed (`docs/data_audit.md`, part 2):

| Origin T | Landmark rows as of T | Final cohort, truncated at T | Only as of T | Only with hindsight | Same row, other label | Same label, other end date |
| --- | --- | --- | --- | --- | --- | --- |
| 2016-01-01 | 399,905 | 405,251 | 13,968 | 19,314 | 0 | 13,960 |
| 2017-01-01 | 480,046 | 481,985 | 16,232 | 18,171 | 0 | 17,097 |
| 2018-01-01 | 567,423 | 564,612 | 20,051 | 17,240 | 0 | 19,554 |
| 2019-01-01 | 653,603 | 651,168 | 22,429 | 19,994 | 0 | 23,593 |
| 2020-01-01 | 748,038 | 742,153 | 25,461 | 19,576 | 0 | 26,639 |

The 2016 row equals what an independent reviewer derived with separate SQL in the Step 4 review. The cohort build takes 30 to 40 seconds with the five training cohorts (about 18 before); the final cohort's files are unchanged (same checksums).

**The rewrite check on the real warehouse** (a one-off script, not a test, since CI has no data): for each of the five origins, every version posted on or after T was rewritten (another status, study type, sponsor class and dates) and one more version dated T was added to every trial; in a second run all those versions were dropped. For the 2016 origin that is 2,935,347 of 4,444,542 versions. In both runs and at every origin the rebuilt training rows equal the files of the build: 0 landmark rows and 0 person-period rows differ. As a control, rewriting from 31 days before T does change them (2016 origin: 22,606 landmark rows only in the rebuilt set, 27,018 only in the file).

### M0 on the development origins

M0 is the Aalen-Johansen CIF by sponsor class. 1,000 cluster-bootstrap resamples, 0 invalid, about 10 minutes in my shell (595 seconds). A second run on the committed code wrote the same results file byte for byte. "Before" is the Step 4 run: hindsight labels truncated at T and one censoring curve. "Single curve" is the sensitivity check of the new run: labels as of T, one censoring curve (point estimates).

| Origin | Horizon | Metric | Before | Now, by sponsor class (primary) | Now, single curve |
| --- | --- | --- | --- | --- | --- |
| 2016 | 12 months | AUC | 0.543 (0.532 to 0.557) | 0.544 (0.532 to 0.557) | 0.5435 |
| 2016 | 12 months | AUC, four decimals | 0.5435 | 0.5439 | 0.5435 |
| 2016 | 12 months | Brier score | 0.03251 (0.03109 to 0.03392) | 0.03248 (0.03106 to 0.03388) | 0.03250 |
| 2016 | 12 months | Lift at 10% | 1.409 (1.260 to 1.583) | 1.417 (1.266 to 1.591) | 1.409 |
| 2016 | 12 months | Calibration slope | 0.884 | 0.958 | 0.943 |
| 2016 | 12 months | Calibration intercept | 0.084 | 0.052 | 0.052 |
| 2016 | 24 months | AUC | 0.534 (0.525 to 0.544) | 0.534 (0.525 to 0.544) | 0.5338 |
| 2016 | 24 months | AUC, four decimals | 0.5338 | 0.5345 | 0.5338 |
| 2016 | 24 months | Brier score | 0.05974 (0.05782 to 0.06172) | 0.05968 (0.05778 to 0.06164) | 0.05974 |
| 2016 | 24 months | Lift at 10% | 1.246 (1.137 to 1.358) | 1.254 (1.144 to 1.367) | 1.246 |
| 2016 | 24 months | Calibration slope | 1.217 | 1.458 | 1.422 |
| 2016 | 24 months | Calibration intercept | 0.028 | -0.022 | -0.022 |
| 2016 | | Training rows | 405,251 | 399,905 | 399,905 |
| 2016 | | Evaluation rows | 76,734 | 76,734 | 76,734 |
| 2017 | 12 months | AUC | 0.551 (0.541 to 0.563) | 0.552 (0.542 to 0.563) | 0.5514 |
| 2017 | 12 months | AUC, four decimals | 0.5514 | 0.5519 | 0.5514 |
| 2017 | 12 months | Brier score | 0.03097 (0.02962 to 0.03231) | 0.03094 (0.02959 to 0.03228) | 0.03097 |
| 2017 | 12 months | Lift at 10% | 1.583 (1.410 to 1.732) | 1.595 (1.420 to 1.744) | 1.583 |
| 2017 | 12 months | Calibration slope | 1.090 | 1.144 | 1.125 |
| 2017 | 12 months | Calibration intercept | 0.025 | 0.006 | 0.005 |
| 2017 | 24 months | AUC | 0.534 (0.526 to 0.542) | 0.535 (0.527 to 0.543) | 0.5341 |
| 2017 | 24 months | AUC, four decimals | 0.5342 | 0.5348 | 0.5341 |
| 2017 | 24 months | Brier score | 0.05903 (0.05718 to 0.06087) | 0.05897 (0.05713 to 0.06080) | 0.05903 |
| 2017 | 24 months | Lift at 10% | 1.249 (1.139 to 1.368) | 1.261 (1.151 to 1.381) | 1.249 |
| 2017 | 24 months | Calibration slope | 1.320 | 1.490 | 1.446 |
| 2017 | 24 months | Calibration intercept | 0.005 | -0.030 | -0.030 |
| 2017 | | Training rows | 481,985 | 480,046 | 480,046 |
| 2017 | | Evaluation rows | 82,627 | 82,627 | 82,627 |

Reading:

- **The AUC at 12 months, next to the previous 0.543 and 0.551: 0.544 (0.532 to 0.557) and 0.552 (0.542 to 0.563)** with both changes. With the labels alone (single curve) it is 0.5435 and 0.5514.
- **The labels did not change how M0 ranks trials.** With one curve, as before, the AUC equals the earlier run to four decimals at 12 months and within 0.0001 at 24 months. M0 predicts one curve per sponsor class, so its ranking is the order of the classes, and that order is the same.
- **Weights by sponsor class add 0.0004 to 0.0007 of AUC,** far inside the intervals, which are about 0.02 wide. M0 is still barely above 0.5: sponsor class alone carries little signal, which is what M0 is there to show.
- **Calibration moved more, and mostly from the labels.** The slope at 12 months went from 0.884 to 0.943 (labels) to 0.958 (weights) at the 2016 origin, and from 1.090 to 1.125 to 1.144 at the 2017 origin. At 24 months it is now 1.458 and 1.490, outside 0.8 to 1.2 (it was 1.217 and 1.320). A slope above 1 means the sponsor classes differ more in the evaluation year than M0's curves say. I have not established why the as-of labels widen that gap; it is worth a look when M1 arrives in Step 9, since Step 11 plans a hypothesis on the calibration slope.

### Review (2026-10-07)

Two reviewers were started, as usual: one on the training labels, one on the censoring weights. **The reviewer of the training labels was cut off by the session's usage limit and returned nothing.** I did not rerun it, to save usage. In its place I ran three checks myself, which is not an independent review:

- the rewrite check on the real warehouse (above): 0 rows differ at every origin;
- a mutation check on a scratch copy: 16 single changes to the as-of code (a version posted on the origin counts as known; `as_of` does not limit the versions, or keeps the data cutoff; each of the three version filters reads all versions, or reads the origin day; the training cohorts are built with the final rules; each of the three conditions of `training_rows` is dropped; every origin trains on the first origin's rows; the training file is the final file). 15 were caught at first. The sixteenth (the version-order check reading the origin day) passed, so a test was added (`test_a_version_posted_on_the_origin_day_is_not_checked_for_order`), and it is caught now;
- a search of `src/` for other readers of the final cohort files: the harness reads them for evaluation rows only. The EDA reads them with its own censoring at 2018-01-01 (open question 3).

**The reviewer of the censoring weights completed.** It recomputed the 2016 origin with its own implementation (lifelines Kaplan-Meier per class, a pairwise weighted AUC): AUC 0.5439417453 and Brier score 0.0324756806 at 12 months, identical to the code, and likewise at 24 months and for the single curve. It confirmed that no censoring curve reaches 0 (lowest G at 24 months: 0.847), that no row is dropped beyond those censored by the horizon, that the largest weight is 1.18, and that the ADR's tables and its list of pooled classes are right. With one curve the 12-month weights of OTHER_GOV sum to 0.960 of its rows and those of NIH to 1.030; with curves by class every class sums to between 0.99987 and 1.00000. Its findings, and what was done:

| Finding | Done |
| --- | --- |
| ADR 0017 held two unfilled placeholders and the results file was a 20-resample run | Already resolved when the review returned: the ADR is filled from the 1,000-resample run |
| The small-class rule pools the most heavily censored class (OTHER_GOV, 11.4% censored within 24 months) with NIH (almost never censored) at the late landmarks; the scheme differs between landmark indices; the pooled group itself can be under 200 rows (92 and 71) | Not changed. Recorded in ADR 0017 with three options and their measured effect on M0 (at most 0.0003 of AUC at one landmark index). Open question 1 |
| The SPEC.md Amendments line stated the pooling rule as accepted | The line now states only what you accepted and says the small-class rule is not accepted yet |
| No test put a censoring on the horizon day: weighting rows past the horizon by G just before it passed every test | Test added, by hand: a stop on day 3, a censoring on day 5, a stop on day 8, horizon 5 give weights 1, 0, 2; also with per-row horizons and in two groups |
| The harness wiring was only partly tested (lift, the walk-forward run, the grouping in the bootstrap) | Three tests added or extended: the lift of the harness with and without the classes; a walk-forward run on synthetic rows whose censoring depends on the stratum, compared slice by slice with the metrics computed directly; a bootstrap with two rows per trial and a class just above the minimum, compared with the bootstrap on fixed groups |
| The censoring curve's tie convention: weights sum to 0.99998 of the rows, not exactly to the rows (Step 8 code, effect in the seventh decimal of the AUC) | Not changed. Noted in ADR 0017. Open question 2 |
| `horizon_labels_and_weights` did not validate group labels (a missing label silently got weight 0) | Labels are read as text and a wrong number of labels is refused, with a test |

After those changes, a mutation check of the weights on a scratch copy: 20 single changes, 19 caught. The one that passes (a landmark index is given the groups decided on all rows) is equivalent to the code, because the harness applies the minimum again on the slice.

### Decisions made without asking (approved on 2026-10-07, see the review below)

1. **Small sponsor classes share one censoring curve** (ADR 0017, decision 2), with a minimum of 200 rows that is my number. See open question 1.
2. **The single-curve sensitivity values are point estimates,** without bootstrap intervals, to keep the run time down.
3. **Evaluation rows must carry `stratum`** (the lead sponsor class at the landmark); the harness refuses rows without it.
4. **"Posted before T" is the rule for the origin day:** a version posted on T itself is not known to the origin, and an open trial is censored on T. This matches the earlier truncation (an event dated T was not known).
5. **Training cohorts are built for all five origins,** including the locked ones. That builds training rows only; no locked origin was evaluated and the test lock was not touched.
6. **`person_period.training_rows` is removed.** The person-period rows of an origin are the expansion of its as-of landmark rows.
7. **The reversal clause of Section 6 is read per origin** (ADR 0016, Consequences): a trial with a reversal is excluded from evaluation, and from the training rows of every origin after the reversal was posted.
8. **The cut-off reviewer was not rerun;** my own checks stand in for it (above). Say if you want the independent review of the training labels run before Step 7.

None of these adds a dependency. Decisions 1 and 7 touch Section 6; decision 7 is part of ADR 0016, which you accepted, and decision 1 is the pending part of ADR 0017.

### Open questions (answered on 2026-10-07, see the review below)

1. **How should classes too small for a censoring curve be handled?** Options, in ADR 0017: (a) keep the rule as built, groups decided on the slice being scored; (b) decide the groups once on all the evaluation rows of an origin and reuse them at each landmark index, so a class never changes scheme between landmark indices and OTHER_GOV, NIH, FED and NETWORK keep their own curve everywhere, at the price of curves on 100 to 200 rows at the late landmarks and a pooled remainder of 6 to 16 rows; (c) another minimum. For M0 the choice moves an AUC at one landmark index by at most 0.0003. **Recommended: (b).** It has to be settled before the pre-registration, since it is part of how the locked origins are scored.
2. **The tie convention of the censoring curve.** The Step 8 code keeps a row with an event on day t at risk of a censoring on day t. Taking events first is the usual convention, and under it the weights sum exactly to the row count. The difference is in the seventh decimal of the AUC. **Recommended: adopt events first,** as a small change to the Step 8 metric with a hand-worked test and a line in ADR 0017, before any model beyond M0 is evaluated. Not done without your word, since it changes a metric definition.
3. **The EDA still reads the final cohort.** Its modeling-relevant tables censor outcomes at 2018-01-01 (approved in the Step 5 review), but which rows exist and when a censored row ends still come from the final cohort, the same hindsight ADR 0016 removed from training. At the 2018 origin that is 20,051 landmark rows only as of T and 17,240 only with hindsight, of about 567,000, with no label differing on a shared row. Options: (a) leave Step 5 as approved and add one sentence on this limit to `docs/eda.md`; (b) rebuild the EDA on the cohort as of 2018-01-01, which needs the as-of outcomes table written by the build and a re-read of the eight findings against slightly different numbers. **Recommended: (b),** before Step 7, because point-in-time correctness is the project's main claim. Nothing was changed.
4. **M1's training weights (Step 9).** M1 is "a static IPCW LightGBM binary classifier". Should its training weights also come from censoring curves by sponsor class, fitted on its training rows? **Recommended: yes,** so that training and evaluation make the same assumption. To be settled when Step 9 starts.
5. **The Step 4 sanity table and the EDA use different rules for outcomes.** The sanity table in `docs/data_audit.md` follows outcomes to the data cutoff; the EDA censors them at 2018-01-01. Both are stated where they appear. Say if the sanity table should follow the EDA.

### Step 6 status

Checked on 2026-10-07 with `uv run python -m trialpulse.nlp.llm_labeler --status`, which reads the cache and makes no API call (0 requests): **3,325 of 10,000 texts are labeled, 6,675 are left**, about 4.2 more daily runs at the current rate. Step 6 is therefore not finished: the final distilled model, its single scoring on the 300 test items, the relabeling of all early stops and the docs wait for the sample. Nothing of Step 6 was changed.

### Blocked, skipped or deferred

- **Step 6** waits for the labeling (above).
- **The independent review of the training labels** was cut off and replaced by my own checks (above).
- **The content hash of the submitted status** (Step 4 open question 3) is implemented at the start of Step 14 with its ADR, as decided.
- **Sponsor class in M2 and M3** is recorded as an ADR in Step 10, as decided.
- **`docs/results_dev.md`** belongs to Step 9; M0's numbers are here and in `data/results/walkforward/m0_dev.json` (gitignored).
- **The local backup branch** you asked to delete does not exist: it was deleted on 2026-10-06, and `git branch -a` shows only `main` and its remote.

### Files touched

- New: `docs/adr/0016-training-labels-as-of-each-origin.md`, `docs/adr/0017-ipcw-censoring-weights-by-sponsor-class.md`, `tests/cohort/test_training.py`, `tests/eval/test_censoring_groups.py`.
- Changed: `SPEC.md` (Amendments: ADRs 0015, 0016, 0017), `config/project.yaml`, `src/trialpulse/config.py`, `src/trialpulse/cohort/{rules,outcomes,build,audit,person_period}.py`, `src/trialpulse/eval/{ipcw,metrics,walkforward}.py`, `tests/cohort/{test_build,test_person_period}.py`, `tests/eval/test_walkforward.py`, `tests/test_config.py`, `docs/adr/0015-intervals-end-within-the-observation-window.md`, `docs/data_audit.md`, `docs/progress.md`, `docs/interview_notes.md`.

### Verify (PowerShell)

The cohort build takes 30 to 40 seconds and should print "Identical to the previous build: yes" on its second run (the first run after pulling adds the training cohorts, so it prints "NO"). The EDA report should print "Up to date", and `git status --short` should print nothing. M0 takes about 10 minutes and rewrites `data/results/walkforward/m0_dev.json`. The last command makes no API call.

```powershell
git switch main
git pull
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run python -m trialpulse.cohort.build
uv run python -m trialpulse.cohort.build
uv run python -m trialpulse.eda.report
git status --short
uv run pytest -q
uv run pytest -q -m "slow or not slow"
uv run python -m trialpulse.eval.walkforward --model m0 --origins dev
uv run python -m trialpulse.nlp.llm_labeler --status
```

### Review of the follow-up (Aakrisht, 2026-10-07) and what was done

**Approved.** Aakrisht verified on his machine: the line-ending fix, the merge, ADRs 0016 and 0017 and the M0 rerun.

His decisions:

- **Approved as listed:** single-curve values as point estimates, the origin-day rule, training cohorts for all five origins, removing `person_period.training_rows`.
- **Open question 1: yes.** The small-class groups are decided once per origin on all evaluation rows and reused at every landmark index. The 200-row minimum is approved, and the Amendments line says accepted.
- **Open question 2: yes,** events first at tied times in the censoring curve.
- **Open question 3: yes.** The EDA is rebuilt on the cohort as of 2018-01-01 before Step 7, with a statement of which findings changed.
- **Open question 4: yes,** M1's training weights by sponsor class too ("Guidance for later steps", item 11).
- **Open question 5:** the sanity table keeps following outcomes to the cutoff and is labeled "sanity check only, not used for modeling".
- **Open question 6:** no extra review of the training labels. The real-data rewrite check across all five origins is the stronger evidence.
- **For the start of Step 9:** diagnose the calibration shift before any model is compared ("Guidance for later steps", item 12).

What was done, before Step 7 (commits `4fc1b86` (now `bcca4e8`), `7389eb9` (now `dbf1ed5`), `bc4f6f2` (now `7bd4449`)):

- **Groups once per origin.** `walkforward.run` decides the censoring groups on all the evaluation rows of an origin and passes them to every slice; `evaluate_predictions` takes the groups and no longer pools on the slice. At landmark index 6 of the 2016 origin the curves are now fitted on 1,092 INDUSTRY, 3,947 OTHER, 125 NIH, 102 FED, 63 NETWORK, 87 OTHER_GOV and 13 pooled rows, where before everything but INDUSTRY and OTHER shared one curve. A test runs the harness on synthetic strata that reach the minimum over all rows and not at one landmark index.
- **Events first at ties.** A row that stopped or completed on day t is not at risk of a censoring on day t (`kaplan_meier(..., others_first=True)` for the censoring curve). Tests: a hand case (weights 1, 0, 1.5, 1.5 for 4 rows, where they were 1, 0, 1.333, 1.333), the weights at one horizon adding up to the rows on whole-week times, and the comparison with lifelines on times where each censoring is moved half a day later.
- **M0 with both changes** (1,000 resamples, 0 invalid, 662 seconds in my shell): unchanged to five decimals for all landmark indices together. The AUC at one landmark index moves by at most 0.0003.

| Origin | Horizon | Metric | Follow-up run | Now | Now, single curve |
| --- | --- | --- | --- | --- | --- |
| 2016 | 12 months | AUC | 0.544 (0.532 to 0.557) | 0.544 (0.532 to 0.557) | 0.5435 |
| 2016 | 12 months | AUC, six decimals | 0.543942 | 0.543942 | 0.543494 |
| 2016 | 12 months | Brier score | 0.03248 (0.03106 to 0.03388) | 0.03248 (0.03106 to 0.03388) | 0.03250 |
| 2016 | 12 months | Lift at 10% | 1.417 (1.266 to 1.591) | 1.417 (1.266 to 1.591) | 1.409 |
| 2016 | 12 months | Calibration slope | 0.958 | 0.958 | 0.943 |
| 2016 | 24 months | AUC | 0.534 (0.525 to 0.544) | 0.534 (0.525 to 0.544) | 0.5338 |
| 2016 | 24 months | AUC, six decimals | 0.534463 | 0.534463 | 0.533809 |
| 2016 | 24 months | Brier score | 0.05968 (0.05778 to 0.06164) | 0.05968 (0.05779 to 0.06164) | 0.05974 |
| 2016 | 24 months | Lift at 10% | 1.254 (1.144 to 1.367) | 1.254 (1.144 to 1.367) | 1.246 |
| 2016 | 24 months | Calibration slope | 1.458 | 1.458 | 1.422 |
| 2017 | 12 months | AUC | 0.552 (0.542 to 0.563) | 0.552 (0.542 to 0.563) | 0.5514 |
| 2017 | 12 months | AUC, six decimals | 0.551912 | 0.551912 | 0.551404 |
| 2017 | 12 months | Brier score | 0.03094 (0.02959 to 0.03228) | 0.03094 (0.02959 to 0.03228) | 0.03097 |
| 2017 | 12 months | Lift at 10% | 1.595 (1.420 to 1.744) | 1.595 (1.420 to 1.744) | 1.583 |
| 2017 | 12 months | Calibration slope | 1.144 | 1.144 | 1.125 |
| 2017 | 24 months | AUC | 0.535 (0.527 to 0.543) | 0.535 (0.527 to 0.543) | 0.5341 |
| 2017 | 24 months | AUC, six decimals | 0.534836 | 0.534837 | 0.534117 |
| 2017 | 24 months | Brier score | 0.05897 (0.05713 to 0.06080) | 0.05897 (0.05713 to 0.06080) | 0.05904 |
| 2017 | 24 months | Lift at 10% | 1.261 (1.151 to 1.381) | 1.261 (1.151 to 1.381) | 1.249 |
| 2017 | 24 months | Calibration slope | 1.490 | 1.490 | 1.446 |

- **The EDA on the cohort as of 2018-01-01.** The build writes `training/origin_<date>/outcomes.parquet` for each origin. The modeling-relevant sections of `docs/eda.md` read `training/origin_2018-01-01/` and refuse tables that hold anything dated on or after 2018-01-01; the descriptive rows and sections keep the final cohort and say so. The cohort as of 2018-01-01 holds 567,423 landmark rows of 136,893 trials.
- **Which findings changed: none in substance.** All eight findings pass their own checks on the new tables, and no direction or wording changed, with one exception that is deliberate: finding 1 no longer leaves "one censoring curve or several" open and cites ADR 0017. The numbers moved as follows.

| Finding | Number | Before | Now |
| --- | --- | --- | --- |
| 1 | CIF at 60 months, INDUSTRY and OTHER | 11.6% and 11.8% | 11.7% and 12.2% |
| 1 | OTHER trials censored under the UNKNOWN rule within 60 months | 7.9% (3.4 times INDUSTRY) | 7.2% (3.2 times) |
| 2 | Completed, and stopped early, by 96 months | 74.0% and 14.3% | 76.3% and 14.7% |
| 2 | Early stop with completion treated as censoring, at 96 months | 29.3% | 32.3% |
| 3 | 12-month CIF from the 18-month landmark on | 3.9% to 4.0% | 4.0% to 4.1% |
| 4 | 24-month CIF with a suspension on record, and without | 23.9% and 6.5% | 23.8% and 6.7% |
| 4 | 24-month CIF while still not yet recruiting | 13.0% | 13.7% |
| 5 | Registered after the start month, trials registered in 2017 | 30.0% | 31.8% |
| 6 | 24-month CIF by registration year, 2009 to 2015 | 4.8% to 5.3% | 4.9% to 5.4% |
| 7 | Versions with an actual post date before 2018: later versions, first versions | 125,365 and 15,708 | 127,622 and 17,595 |

  Every other number in the findings moved by 0.2 points or less (the two counts of finding 7 changed because the cohort as of 2018-01-01 holds some other trials than the final cohort). The UNKNOWN censoring is lower as of 2018-01-01 because a record that lapsed after that date was still an open trial on it; the final cohort censors it at its last verification, years earlier. That also explains the higher completion share: those trials are followed to 2018-01-01 instead of leaving early.
- **The sanity table** of `docs/data_audit.md` is headed "sanity check only, not used for modeling" and points to Table 1 of `docs/eda.md`.
- **Checks, in my shell:** ruff, ruff format and mypy clean; 563 passed and 11 deselected by default; 574 passed with the slow tests; the cohort build prints "Identical to the previous build: yes" on its second run; the EDA report prints "Up to date".

Decisions in this part that were mine:

1. **`evaluate_predictions` takes the censoring groups, not the sponsor classes.** The caller decides them. A results file now lists the groups of each origin.
2. **The EDA's by-year tables mix the two cohorts by design:** years before 2018 from the cohort as of 2018-01-01, later years (marked descriptive) from the final cohort. The report says so above each table.
3. **The build writes the outcomes of all five origins,** not only of 2018-01-01, so that every as-of cohort has the same three files.
