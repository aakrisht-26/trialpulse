# Progress log: Step 2, the feasibility spike

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged apart from a note dated 2026-12-02 under the heading of the morning report; the status block that followed that report stays in docs/progress.md. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Morning report (overnight run, 2026-09-23)

> Note added on 2026-12-02: no token was ever committed. A scan of every blob in the repository's history on 2026-12-02 found none.

**Read first: your working copy of `.env.example` contains a Hugging Face token.** That file is tracked and the repository is public. It was never staged, committed or pushed tonight (every commit staged explicit paths only). Restore the file with the first command below. Consider rotating the token on Hugging Face, since it sat in a tracked file. When pre-commit stashed unstaged changes during commits, it wrote patch files containing the token to `%USERPROFILE%\.cache\pre-commit\`; the second command deletes them.

### Done

- Follow-up 1: CI runs on `ubuntu-24.04`, and runs on main are never cancelled (each gets its own concurrency group).
- Follow-up 2: ADR 0004 defines the test lock (annotated `prereg-v1` tag on a completed registration).
- Step 2 code for parts a to h, with 55 tests on synthetic fixtures. Parts g and f ran live; parts a to e are blocked; `docs/feasibility_report.md` is drafted with no decision stated. Details in the Step 2 section below.
- Provisional work (your extension): the gate was not met, so only the Step 6 subset and Step 8 were built, as code and synthetic-data tests. **Correction, added after review on 2026-09-23: the branch `provisional/steps-3-8` and its draft PR were never created.** The work was committed later that day to branch `provisional/step6-step8` (draft PR #1).

### Decisions made overnight (pending approval)

1. HTTP requests use httpx's default User-Agent, because ClinicalTrials.gov returned 403 for a custom one.
2. Retries go up to 8 attempts with exponential backoff and jitter capped at 2 minutes. A DNS outage stopped one pull after 182 of 421 pages; it resumed from the cache.
3. Part d takes the official side from the part g cohort pull, which has the same fields, and calls the API only for trials missing from it.
4. Part e writes the checklist with dataset version 0 values under `data/` (gitignored). You record pass or fail in `docs/feasibility_manual_check.csv`, which holds ids only.
5. Part f sampled from the part g API cohort, because the dataset was unavailable (seed 42). The mode is chosen at run time under the 60-minute rule: all versions fit (56.1 minutes). Only projections are cached, never contact data.
6. Part a never picks a revision silently. It stops until `config/project.yaml` pins one, and `--pin-latest` pins the newest tag when you ask for it.
7. Spike constants (sample sizes, request rates, the 3% threshold) are documented constants in `feasibility/`, not `project.yaml`: they are Step 2 settings, not Section 6 definitions.
8. The delta window is the 7 days before the current UTC date.
9. Parts c and d take study type and status from each trial's latest version. The full population and outcome logic belongs to Step 4.
10. MeSH terms and MeSH ancestor terms were added to both pulls after browse branches came back empty.
11. A blank or whitespace-only why_stopped counts as missing.
12. The stability table shows Wilson 95% intervals next to each share. The under-3% rule is unchanged.

### Open questions for Aakrisht

1. **Dataset access.** Hugging Face reports the request as awaiting the authors' review, so parts a to e cannot run until they approve it. Also, the dataset's main branch was last modified on 2026-05-12, although the card says weekly refreshes. The data cutoff would then be about May 2026, and the live bootstrap (Section 12) would start with about four months of API deltas.
2. **No list field passes the stability rule** (phases 4.0%, conditions 8.0%, interventions 13.3%, arm count 6.7%, location count 21.3%). By SPEC.md, current-record phases are therefore not allowed: M0 would stratify by sponsor class, and the design features lose phase. Phases is the closest (interval 1.8% to 8.5%). Any exception needs an ADR; I recommend keeping the rule as written.
3. **Therapeutic areas.** API v2 no longer returns MeSH browse branches (0 of 50 full records, 0 of 420,073 cohort trials). MeSH terms (77.5% of the cohort) and ancestors (76.0%) exist, but NLM derives them from the current conditions, which change in 8% of trials, and they have no history to audit. Options:
   - (a) Keep only the fully versioned competition count: open interventional trials overall. **Recommended.**
   - (b) Use current MeSH ancestor terms and accept the leakage risk.
   - (c) Map conditions to MeSH tree branches with NLM's MeSH files. That is a new data source, needs an ADR, and inherits the conditions instability.

   Each option changes Section 8 and needs an ADR.

### Commands to run (PowerShell)

Security clean-up (restores the committed `.env.example`, then deletes pre-commit's stash patches):

```powershell
git checkout -- .env.example
Remove-Item "$env:USERPROFILE\.cache\pre-commit\patch*"
```

Verify main (Step 1 carry-over included):

```powershell
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest -q
uv run pre-commit run --all-files
docker compose up -d
docker compose ps
uv run python -m trialpulse.feasibility.spike --part all
gh run list --limit 3
```

Once Hugging Face grants access (this pins the newest tag in `config/project.yaml`, downloads about 1 GB, and runs every part):

```powershell
uv run python -m trialpulse.feasibility.spike --part all --pin-latest
```

Then fill in `docs/feasibility_manual_check.csv` from `data/spike/part_e_checklist.csv` and regenerate the report:

```powershell
uv run python -m trialpulse.feasibility.spike --part h
```

## Step 2: Feasibility spike (go/no-go)

Date: 2026-09-23 (unattended overnight run); parts a to e with the dataset on 2026-09-29 (below). Status at first: **draft report written, decision not stated, parts a to e blocked on dataset access**.

### What was built

- `src/trialpulse/feasibility/`, runnable with `uv run python -m trialpulse.feasibility.spike --part <a..h, a list, or all>`:
  - `fetch.py`: rate limiter, retries with exponential backoff and jitter on 429, 5xx and network errors, an atomic gzip JSON cache, and a scrubber that removes personal-data keys before anything is cached.
  - `ctgov_v2.py`: the JSON path of every field TrialPulse will ingest, the AREA filters, resumable cursor pagination, normalization of the cohort pull to Parquet, and field-presence statistics.
  - `dataset.py`: part a (download of a pinned revision, `--pin-latest` to pin the newest tag), part b (DuckDB profile and data dictionary), part c (cohort counts) and the dataset side of part d.
  - `checks.py`: seeded sampling, the dataset-versus-API comparison (date precision, the cutoff rule), the stability measure and Wilson intervals.
  - `history_api.py`: the internal history endpoint, verification only, at 20 requests per minute or less; it caches projections, never raw records.
  - `report.py`: writes `docs/feasibility_report.md` with each criterion's measured value and no GO or NO-GO statement.
- `tests/feasibility/`: 55 tests on synthetic fixtures, no network. They include the boundary test that no module outside `feasibility/` imports it or names the internal endpoint.
- Dependencies, all in the locked stack: httpx, tenacity, duckdb, huggingface_hub; dev: respx.

### Results

- **Parts a to e: blocked.** The token works, but Hugging Face reports the access request to `brbk/clinical_trials_history` as awaiting the authors' review (the dataset is gated with manual approval). Parts b to e depend on part a.
- **Part g: done.**
  - Delta pull (`AREA[LastUpdatePostDate]RANGE[2026-09-15,MAX]`): 6,047 of 6,047 records, 7 pages, 16.5 s.
  - Cohort pull (`AREA[StudyType]INTERVENTIONAL AND AREA[StudyFirstPostDate]RANGE[2008-01-01,MAX]`): 420,073 of 420,073 records, 421 pages, 648 s, written to `data/spike/current_fields.parquet` (13.3 MB, not committed).
  - Official current records: 38,482 of those trials are TERMINATED or WITHDRAWN, with why_stopped present for 91.5%. These are API numbers, not the dataset criteria.
  - Every ingested field is present at 95% or more of the records it applies to, except `maximum_age` (48.8%, often absent by design), `intervention_types` (87.2%; observational studies are included in the delta) and MeSH browse branches (0%, see open questions).
- **Part f: done.** 150 seeded trials from the part g cohort, all 973 versions, 1,123 requests in 56.1 minutes. No audited list field changes after version 0 in under 3% of trials: phases 4.0% (Wilson 95% interval 1.8% to 8.5%), conditions 8.0%, interventions 13.3%, arm count 6.7%, location count 21.3%.

### Acceptance criteria

| Criterion | Result |
| --- | --- |
| Report complete with numbers and a stated decision | Partial: numbers for parts f and g; parts a to e blocked; decision intentionally not stated (Aakrisht's instruction for this run) |
| No module outside `feasibility/` imports anything that calls the internal endpoint | Met: `test_no_module_outside_feasibility_uses_the_internal_endpoint` |
| GO criteria on the dataset (cohort size, post-date coverage, agreement, early stops, why_stopped coverage) | Blocked: dataset access |
| Manual check, at least 9 of 10 | Blocked until part d runs; then Aakrisht's |
| API v2 delta pull end to end | Met: 6,047 of 6,047 records |
| Current-record-only fields under 3% | None pass |

### Files touched

- New: `src/trialpulse/feasibility/{__init__,fetch,ctgov_v2,dataset,checks,history_api,report,spike}.py`, `tests/feasibility/{conftest,test_fetch,test_ctgov_v2,test_dataset,test_checks,test_history_api,test_report_and_spike}.py`, `docs/feasibility_report.md`, `docs/adr/0004-test-lock.md`.
- Changed: `pyproject.toml`, `uv.lock`, `.github/workflows/ci.yml`, `docs/progress.md`, `docs/interview_notes.md`.
- Not created yet: `docs/data_dictionary_history.md` (written by part b once the dataset is available).

### Verify (PowerShell)

```powershell
uv run python -m trialpulse.feasibility.spike --part all
uv run pytest -q
```

To recompute part f from the cache without any request (a cache miss fails the run instead of fetching):

```powershell
uv run python -m trialpulse.feasibility.spike --part f --offline
```

Then open `docs/feasibility_report.md`. Until dataset access is granted, parts a to e report "blocked". Part g repeats only the 7-page delta pull (the cohort pull comes from the cache), and part f comes entirely from the cache.

### Follow-ups after review (2026-09-23)

- **Secret check.** `.env.example` and `.env` are clean in git status. `.env` is ignored and untracked, and `.env.example` is identical to the Step 1 commit. A search of all 15 commits (every branch, origin, the worktree HEAD) and all commit messages for `hf_` followed by 30 or more characters found **no** match, so no commit was needed.
- **Parts a to d rerun: still blocked.** Hugging Face still reports the access request as awaiting the authors' review, and the dataset viewer API refuses the schema for the same reason. `docs/feasibility_report.md` was regenerated.
- **Part b, per-version columns:** the report now states each of phases, conditions, interventions, arm counts and locations explicitly. Today every one is "not verifiable yet". The dataset card indicates interventions and locations are planned as separate configs. Column matching is now by exact name, so the answer will be exact once part b runs (tested).
- **Phase group stability (from the cache, 0 requests):** changed after version 0 in 5 of 150 trials, 3.3% (Wilson 95% interval 1.4% to 7.6%), so **not under 3%**. The moves were early to mid (twice), and late, early and post-approval to N/A (once each). Groups at version 0: N/A 76, mid 24, early 22, late 15, post-approval 13. The threshold is unchanged.
- **Offline mode:** `--part f --offline` recomputes from the cache with a fetcher that fails on any request. The rerun reproduced every earlier number exactly, and the result keeps the original run's cost (1,123 requests, 56.1 minutes).
- **Approved:** numpy as a direct dependency. It is used by the provisional Step 8 code, which is not on main yet.
- Tests: 71 in `tests/feasibility/`, 88 in total.

Decisions from these follow-ups, approved by Aakrisht on 2026-09-23:

1. A version with no phase recorded maps to the N/A group (1 of 973 cached versions). Any phase combination outside the five groups maps to `other` (none occurred).
2. Offline mode is a flag on part f only.

### Parts a to e with the dataset (2026-09-29)

Hugging Face approved access to `brbk/clinical_trials_history`. Parts a to e ran on the real dataset, and `docs/feasibility_report.md` was regenerated. The report states no GO or NO-GO.

**Access.** One read-only call (`HfApi.auth_check`, the token never printed): granted.

**Part a: download.** The latest (and only) tag, `v2026.09.26` (commit `3007d00`), is pinned in `config/project.yaml`. All 9 core Parquet files downloaded to `data/raw/history/v2026.09.26/core/`: 1,020,446,428 bytes, matching the published sizes. The download took about 16 minutes and did not stall. The dataset now also publishes an `interventions` config besides `core`; adopting it would need an ADR (SPEC.md Section 7).

**Part b: profile.** 4,444,542 versions across 604,583 trials, 0 duplicate (nct_id, nct_version) rows, 96 columns (all listed with types and null rates in `docs/data_dictionary_history.md`), no expected column missing. `status_verified_date` and `eligibility_criteria` exist as columns.

Per-version columns in the core config, field by field:

| Field | Per-version column in core | Evidence |
| --- | --- | --- |
| phases | **No** | no column name mentions a phase |
| conditions | **No** | no condition, MeSH or keyword column |
| interventions | **No** | only `intervention_model` and its description (the study design) and three FDA-regulation flags; the separate `interventions` config is not part of core |
| arm counts | **No** | no arm or group column |
| locations | **No** | no location, site, facility, country or city column |

All 96 columns are scalar (no list, struct or map types). What this means for ADRs 0006 and 0007 (proposed then; both accepted on 2026-09-30):

- **ADR 0006 (phase):** its condition is met, because core has no per-version phase column. Its title-based alternative is feasible: `official_title` and `brief_title` are versioned core columns.
- **ADR 0007 (competition):** its premise holds. Core has no per-version conditions or MeSH columns, so the therapeutic area cannot be measured point-in-time from core.

**Part c: cohort counts.** 420,582 cohort trials; 38,621 early stops; why_stopped present for 91.5% of them; last_update_post_date on 100.00% of versions. Latest-status totals: completed 226,294, open 99,710, unknown 55,957, terminated 25,810, withdrawn 12,811.

**Data cutoff: 2026-09-25** (the maximum last_update_post_date), recorded in `config/project.yaml`. The live system would need to catch up on the API v2 updates posted from the cutoff to today, 2026-09-29: **4 days, about 0.1 months**.

**Part d: automated check.** 200 seeded cohort trials, all comparable (none updated after the cutoff). Their official records were fetched with one API v2 call per trial on 2026-09-29, after the cutoff. Agreement: **99.3%** (1,192 of 1,200 field comparisons); 194 trials agree on every field. By field: overall_status 194, start_date 200, primary_completion_date 199, enrollment_count 199, lead_sponsor_class 200, why_stopped 200 (each of 200). All 8 mismatches have a known, systematic cause, labeled in the report; they still count in the strict share:

- 5 trials: an open trial the registry has since marked UNKNOWN, with no new version posted;
- 1 trial (3 fields): the dataset holds a version newer than the official record shows.

**Part e: manual check checklist.** 10 of the part d trials (seeded), in the report: NCT ID, a link to the Record History page, and the version 0 values to compare (submitted date, status, study type, first posted, start, primary completion, enrollment and sponsor class, with dates at the dataset's precision). Aakrisht records pass or fail in `docs/feasibility_manual_check.csv`.

**Automated GO criteria (numbers only; no decision stated):**

| Criterion | Threshold | Measured |
| --- | --- | --- |
| Cohort trials | at least 200,000 | 420,582 |
| last_update_post_date present on versions | at least 99% | 100.00% |
| Automated agreement | at least 95% | 99.3% |
| Early stops in the cohort | at least 20,000 | 38,621 |
| why_stopped present among early stops | at least 80% | 91.5% |
| API v2 delta pull end to end | works | 6,047 of 6,047 records (part g, 2026-09-22) |
| Manual check | at least 9 of 10 | pending (Aakrisht) |

**Findings for later steps (reported, not acted on):**

1. **UNKNOWN status is set without a new version (Steps 4 and 14).** The registry marks a lapsed open trial UNKNOWN without posting a version, so the version history can lag it, and a delta pull filtered on LastUpdatePostDate never sees the change. Step 4's UNKNOWN rule and Step 14's daily job must allow for this.
2. **The dataset can be ahead of the official record (Step 14).** One sampled trial has a dataset version (posted 2026-05-13) that the official API does not show.
3. **HTML entities in dataset text (Step 3).** An earlier sample showed why_stopped texts with entities such as `&#x27;` where the API has plain characters (and the API has backslash escapes such as `\>`). Text normalization must unescape both.
4. **Personal data beyond the 4 named investigator columns (Step 3).** Email addresses appear in free-text columns (most in the IPD-sharing fields), 4,086 trials have a sponsor name with a degree title, and 567 have an INDIV-class sponsor. Step 3 must drop the named columns, remove emails from text, and not store or display individual sponsors' names. The report gives counts only.
5. **Schema drift (Step 3).** `disp_first_submit_qc_date`, `fdaaa801_violation`, `is_ppsd` have a different Parquet type in some files; `version_holder`, `expanded_access_status_for_nct_id`, `unposted_responsible_party`, `first_mcp_post_date`, `first_mcp_post_date_type`, `estimated_results_first_submit_date` are always empty. Step 3 must type columns explicitly.
6. **Study type changes across versions (Step 4).** 7,409 trials changed study type between versions. The spike uses each trial's latest version; which version defines the population is for Step 4 to settle.
7. **MeSH browse branches are not returned by API v2.** The report now marks that path as not available to ingest.

**Review of 2026-09-30 (Aakrisht).** Approved: the four decisions from the report (fresh records for part d, the cohort from each trial's latest version for Step 2's counts, the cutoff written to config with the refusal on a mismatch, and the mismatch labels with the strict share unchanged). ADRs 0006 and 0007 are **accepted** and in the SPEC.md Amendments section. Guidance for Steps 4, 7 and 14 is recorded in "Guidance for later steps" near the top of this file. `docs/feasibility_manual_check.csv` is Aakrisht's to fill in and was not touched.

**Part i: version history against the official change logs (2026-09-30, no new request).** The part f cache holds the official change log of each of its 150 trials, with every version's number, date and status. Part i compares them with the dataset, reading the cache only:

- the version lists match for 150 of 150 trials (973 versions on each side, numbered the same way);
- each version's submitted date agrees for 973 of 973 versions. The change log dates versions by their submission and holds no posted date, so the dataset's posted date (last_update_post_date) cannot be checked from it;
- each version's status agrees for 971 of 973 versions. The 2 differences are the latest version of single-version trials, which the change log shows as UNKNOWN (the registry's status, set without a new version) and the dataset shows with the open status that was submitted.

**Internal review.** Two independent reviewers checked the code and the report; their confirmed findings are fixed:

- **Part d could use stale records.** The bulk-pull freshness check trusted part g's run timestamp, which a rerun refreshes although the bulk pages come from a cache. Part d now always fetches one record per sampled trial, cached per pinned revision, and refuses records dated before the cutoff.
- **The cohort was taken from the latest interventional version**, not the latest version, contrary to the function's docstring (422,927 trials and 38,691 early stops before the fix). It now takes each trial's latest version first; the sample and checklist changed with it.
- **One UNKNOWN label was wrong.** It now applies only when the API shows UNKNOWN for a trial whose dataset status is open.
- **The personal-data note named only 4 columns.** The profile now counts emails in free text and degree-titled and INDIV-class sponsors, and the report says what Step 3 must do.
- **Smaller fixes.** The data dictionary shows type drift by file and always-empty columns; the dataset parts refuse a download of a revision other than the pinned one; the part g table marks paths that return nothing; the manual-results file follows the chosen trials without overwriting recorded results.

### Part e automated, and the GO decision (2026-09-30)

Aakrisht replaced the manual check with an automated one (**ADR 0011, accepted**; its line is in the SPEC.md Amendments section). The Record History page is fed by the same internal history API the dataset was built from, so a script checks the same source as a person, on a larger sample.

**Part e: automated version check.** 50 seeded cohort trials with at least 2 versions; for each, version 0 and one seeded later version, fetched from the internal history endpoint (verification only, 20 requests per minute or less, projections cached). 150 requests (50 change logs not already cached, 100 versions), about 7.5 minutes, 0 failures.

- Agreement: **99.9%** (899 of 900 fields across 100 versions). Submitted date, study type, first posted, start date, primary completion, enrollment count, enrollment type and sponsor class agree for 100 of 100 versions; status for 99 of 100.
- The 1 mismatch has a known cause: NCT05306652's latest version (3) is RECRUITING in the dataset and UNKNOWN on the registry, which set UNKNOWN without posting a new version (the same finding as part d). 0 mismatches without a known cause.

**Criteria (all met):**

| Criterion | Threshold | Measured |
| --- | --- | --- |
| Cohort trials | at least 200,000 | 420,582 |
| last_update_post_date present on versions | at least 99% | 100.00% |
| Automated agreement (part d) | at least 95% | 99.3% |
| Automated version check (part e, ADR 0011) | at least 95% of fields across 100 versions, every mismatch with a known cause | 99.9%, 0 without a known cause |
| Early stops in the cohort | at least 20,000 | 38,621 |
| why_stopped present among early stops | at least 80% | 91.5% |
| API v2 delta pull end to end | works | 6,047 of 6,047 records |

**Decision: GO**, recorded in `docs/feasibility_report.md` by the rule in ADR 0011. No current-record-only field passes the under-3% stability rule (ADRs 0006 and 0007 settle phase and competition).

**The manual CSV.** `docs/feasibility_manual_check.csv` is now an optional human spot check that no criterion depends on. It was not modified (its SHA-256 is the same before and after the run); the report shows its status for information only.

**Decision flagged for approval.** The sample is drawn from cohort trials with at least 2 versions, so that every trial contributes version 0 and a later version, as ADR 0011 records. Single-version trials are covered by part d, which compares each trial's latest version.

**Files touched:** `docs/adr/0011-automated-version-check-replaces-the-manual-check.md` (new), `SPEC.md` (Amendments line), `src/trialpulse/feasibility/{checks,history_api,report,spike}.py`, `tests/feasibility/{test_checks,test_report_and_spike}.py`, `docs/feasibility_report.md`, `docs/progress.md`, `docs/interview_notes.md`. Tests: 88 in `tests/feasibility/`.

**Verify (PowerShell):**

```powershell
uv run python -m trialpulse.feasibility.spike --part e,h
uv run pytest -q tests/feasibility
```

On a rerun every projection comes from the cache, so the first command makes 0 requests.

## Overnight run (2026-09-23)

One line per finished item. On resume, continue after the last line.

- [x] Follow-up 1: CI pinned to ubuntu-24.04; runs on main are never cancelled (commit: chore: pin CI runner).
- [x] Follow-up 2: ADR 0004 (test lock via annotated prereg-v1 tag) written (commit: docs: add ADR 0004).
- [x] Step 2 code: spike parts a to h (feasibility package) with 54 tests on synthetic fixtures; parts a to c ran and are blocked (dataset access pending author approval) (commit: feat(step2): add feasibility spike).
- [x] Part g done: delta pull 6,047 records in 7 pages (16.5 s); cohort pull 420,073 records in 421 pages (648 s); MeSH browse branches absent from API v2, MeSH terms on 77.5% of cohort trials (commit: docs: checkpoint part g).
- [x] Parts d and e ran: blocked (need the dataset).
- [x] Part f done: 150 trials, all 973 versions, 1,123 requests in 56.1 min at 20 per minute or less; no audited list field is under 3% (phases 4.0%, conditions 8.0%, interventions 13.3%, arm count 6.7%, location count 21.3%).
- [x] Part h done: docs/feasibility_report.md drafted, decision not stated (commit: feat(step2): write the draft feasibility report).
- [x] Step 2 report, interview notes and morning report written (commit: docs(step2): report the feasibility spike).

## Break run (2026-09-23, docs only)

One line per finished item. On resume, continue after the last line.

- [x] Item 0: Docker check recorded (Aakrisht's machine: container healthy on 127.0.0.1:15432); Step 1 marked fully verified.
- [x] Item 1: docs/fallback_options.md written (AACT monthly archives from January 2017, other sources, internal-endpoint cost estimate, ranked recommendation), every claim linked to its source (commit f44abc2 (now f5ec626)).
- [x] Item 2: ADR 0006 (phase stated in the versioned title; current-record phase only in a sensitivity analysis) and ADR 0007 (versioned count of all open interventional trials) drafted with status Proposed; the cached part g pull holds no titles, so the title evidence waits for Step 7.
- [x] Item 3: 'Amendments' section appended to the end of SPEC.md listing accepted ADRs 0002 to 0005 (9 lines added, none changed).
- [x] Item 4: this report written.

### Report (break run)

**Done (docs only, on main):**

- Step 1 is fully verified: the Docker check passed on Aakrisht's machine (container healthy on 127.0.0.1:15432).
- `docs/fallback_options.md`:
  - AACT has monthly archives from January 2017 (missing: July and September 2021 for dumps, July and August 2021 for flat files, and August 2022 for both), 0.6 to 2.2 GB each.
  - Each AACT snapshot holds phase, conditions and MeSH terms as of that date.
  - Every other public source found is a single date, too sparse, or a wrapper around the internal endpoint.
  - A rebuild through the internal endpoint would take an estimated 109 to 123 days for the full cohort, or 5.2 to 5.9 days for a 20,000-trial sample, at 20 requests per minute.
  - Ranking: AACT first, waiting for Hugging Face second, an internal-endpoint sample third.
- ADR 0006 (phase) and ADR 0007 (competition) drafted as Proposed.
- SPEC.md now ends with an Amendments section for ADRs 0002 to 0005.

No code changed, the provisional branch and PR #1 were not touched, and the internal history endpoint was not called. Page fetches were polite, one at a time, and cached under `data/research_cache/`.

**Decisions pending approval:**

1. ADR 0006 parser details: official title with a fallback to the brief title; Arabic and Roman numerals and combined phases; a "not stated" category.
2. ADR 0007 counts a trial as open at L when its latest version on or before L has an open status, SUSPENDED included, as in `config/project.yaml`.
3. The Amendments section opens with "Where an amendment and an earlier section differ, the amendment applies."
4. The AACT download sizes for semiannual (25 to 35 GB) and monthly (150 to 200 GB) snapshots are estimates from the listed file sizes.

**Open questions:**

1. AACT downloads now need a free account. Can you create one and confirm the archives back to 2017 are still downloadable after the redesign?
2. ClinicalTrials.gov's terms page only renders in a browser, so the licence of the registry data was not verified. **Answered by Aakrisht on 2026-09-23:** see the follow-up below.
3. Should someone ask the author of `brbk/clinical_trials_history` about the pending access request? That would be a public post, so it is your call.

### Follow-up: ClinicalTrials.gov terms (2026-09-23)

Aakrisht read the [ClinicalTrials.gov terms and conditions](https://clinicaltrials.gov/about-site/terms-conditions). Anyone publishing or distributing the data should attribute the source as ClinicalTrials.gov, keep the data current, clearly display the date the data were processed by ClinicalTrials.gov, and state any modifications.

New requirement (ADR 0008, accepted; listed in the SPEC.md Amendments section). The README, the data card (Step 12) and every dashboard page (Step 16) show:

- the source attribution;
- a "data as of" date (the date ClinicalTrials.gov processed the data);
- a note that TrialPulse normalizes the records and adds derived risk scores.

The README now states the attribution and the note. It will show a data-as-of date once data or results are published.

- [x] Follow-up: terms recorded; ADR 0008 written; README, SPEC.md Amendments and this log updated.
