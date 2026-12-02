# SPEC.md: TrialPulse, a Dynamic Clinical Trial Risk Engine

## 1. What this project is

TrialPulse estimates, for every open interventional trial registered on ClinicalTrials.gov, the probability that it stops early (terminated or withdrawn) within the next 12 and 24 months, explains the main drivers, and updates the estimate every day as sponsors amend their records.

Three things make it more than a classifier:

1. **Point-in-time correctness.** The current version of a registry record leaks the outcome: after a trial stops, its status, dates and enrollment get rewritten. TrialPulse rebuilds every trial exactly as it looked on the prediction date, using the trial's full version history.
2. **Survival framing.** Most open trials have not ended yet (censoring), and a trial can end two ways (completion competes with early stop). TrialPulse uses competing-risks methods instead of pretending unfinished trials succeeded.
3. **A live loop.** A daily job pulls updated records from the official ClinicalTrials.gov API v2, rescores trials, grades old predictions as real outcomes arrive, monitors drift, and retrains behind a promotion gate.

This is Aakrisht's flagship portfolio project. Every choice should reflect industry practice, not notebook shortcuts. The build is also a learning exercise: briefly explain the "why" behind non-obvious choices as you go.

## 2. Positioning rules (non-negotiable)

- This is operational risk analytics for trial portfolios. The users are clinical operations and portfolio teams at sponsors and CROs.
- Nothing may be framed as predicting whether a treatment works, as medical advice, or as guidance for patients choosing trials. The project uses registry metadata only; no individual patient data exists anywhere in it.
- UI and docs say "elevated early-stop risk", never "will fail". Every public page shows: "Research demo. Not medical advice. Not for patient decision-making."
- Headline claims target what is validated. Safety and efficacy stops are scientific outcomes that registry metadata cannot anticipate; the project says so plainly and focuses its claims on operational stops.
- Non-commercial, always. The version-history dataset is CC-BY-NC-4.0. No monetization, paid features or commercial use.
- Privacy: API v2 records include names and contact details of investigators and study contacts. Never store, log or display them. Drop those modules at ingestion.

## 3. Working agreements

- Work ONE roadmap step at a time. Never start the next step without explicit approval from Aakrisht.
- At the start of every session: read this file, then docs/progress.md, and state which step you are on before doing anything else.
- After completing a step: summarize what was built, list every file touched, give the exact verify commands, update docs/progress.md, then STOP and wait for review.
- When a decision has meaningful tradeoffs, present 2 to 3 options with a recommendation and ask. Do not silently choose. Record every accepted decision as an ADR in docs/adr/ (NNNN-short-title.md with context, decision, alternatives, consequences).
- Never weaken a test, threshold, metric definition or acceptance criterion to make something pass. If blocked, stop and report.
- The locked definitions in Section 6 change only through an ADR that Aakrisht approves.
- Small conventional commits (feat:, fix:, test:, docs:, chore:, refactor:) per logical change, and at minimum one commit at the end of every step. The commit history is part of the portfolio, so messages stay professional and specific.
- Never commit secrets or data files. data/ is gitignored. The gated dataset must never be pushed anywhere.
- Adding a dependency outside the locked stack (Section 15) requires a one-line justification and approval.
- Interview notes: at the end of every step, append to docs/interview_notes.md: what was built, the key decision and why, the rejected alternative and why not, and one likely interview question with a short answer.

Environment and verification:

- Aakrisht works on Windows with PowerShell, Docker Desktop and uv. Every verify command must run in PowerShell, one command per line, using `uv run` for Python. No bash-only syntax.
- Your shell may not behave like his machine (this caused a real bug in the previous project). Never claim a verify step passed on his machine; he runs the verify commands and reports back.
- Assume no GPU and a mid-range laptop. Prefer DuckDB and Parquet, process in chunks, and cache expensive intermediates. If any job would take more than about 1 hour, stop and propose a cheaper plan first. Tuning may subsample trials (grouped by trial) to respect this; final fits use all rows.

Writing style (README, docs, comments, docstrings, commit messages, UI text):

- No em dashes anywhere. Use commas, colons, parentheses or separate sentences.
- Plain, precise English. No hype words.

Definition of done for every step: ruff, ruff format, mypy and pytest all clean; new logic has tests; docs/progress.md and docs/interview_notes.md updated; work committed.

## 4. How Aakrisht reviews each step

Three checks on every step report:

1. Were the acceptance criteria actually met, with evidence?
2. Were any decisions made unilaterally, and are they flagged with reasons?
3. Is anything blocked, skipped or quietly deferred?

Write every step report so these three answers are easy to find.

## 5. Domain primer

Trial vocabulary:

- **ClinicalTrials.gov:** the registry run by the US National Library of Medicine. Sponsors self-report and update records; every update creates a new version, and all versions are kept.
- **Interventional study:** participants are assigned to interventions (drug, biologic, device, behavior). Observational studies are out of scope.
- **Phases:** Early Phase 1 (tiny exploratory doses), Phase 1 (safety and dosing, often healthy volunteers), Phase 2 (first efficacy signal plus safety), Phase 3 (large confirmatory, often multi-country), Phase 4 (after approval), N/A (trials without phases, such as many device or behavioral trials). Combined labels like Phase 1/Phase 2 exist.
- **Arms and allocation:** arms are groups receiving different interventions. Allocation is randomized or non-randomized. The intervention model is single group, parallel, crossover, factorial or sequential.
- **Masking (blinding):** none (open label), single, double, triple or quadruple.
- **Primary purpose:** treatment, prevention, diagnostic, supportive care, screening, health services research, basic science, other.
- **Enrollment:** a target count with type ESTIMATED while the trial runs, switched to ACTUAL when enrollment ends.
- **Statuses:** open ones are NOT_YET_RECRUITING, RECRUITING, ENROLLING_BY_INVITATION, ACTIVE_NOT_RECRUITING (enrollment closed, participants still followed) and SUSPENDED (paused, may resume). Terminal ones are COMPLETED, TERMINATED (stopped early after enrolling) and WITHDRAWN (stopped before enrolling anyone). UNKNOWN means the record passed its completion date without a status verification in the past 2 years.
- **Why stopped:** a free-text reason, required for TERMINATED, WITHDRAWN and SUSPENDED.
- **Key dates:** first posted (registration becomes public), start, primary completion (last participant's primary outcome measured), completion, last update posted, status verified.
- **Sponsor classes:** INDUSTRY, NIH, FED, OTHER_GOV, NETWORK, INDIV, OTHER (mostly universities and hospitals), UNKNOWN. The history dataset also uses AMBIG.
- **Conditions and MeSH:** free-text conditions plus NLM-assigned MeSH terms, grouped into browse branches (therapeutic areas).
- **Eligibility criteria:** free-text inclusion and exclusion criteria plus structured age, sex and healthy-volunteer fields.
- **Regulation:** the 2007 FDAAA law made registration mandatory for many trials, and the 2017 Final Rule tightened reporting. Registry behavior changes over time, which is a real source of drift.

Methods vocabulary:

- **Censoring:** the outcome is not observed yet (for example, the trial is still open at the data cutoff). Censored trials still carry information up to their censoring time.
- **Competing risks:** a trial ends by completion or by early stop; completing removes the chance of an early stop.
- **Cumulative incidence function (CIF):** the probability of an early stop by time t when a competing event exists. Aalen-Johansen is its nonparametric estimator.
- **Landmarking:** making predictions at fixed checkpoints in a trial's life, using only the information available at each checkpoint.
- **Discrete-time hazard model:** split follow-up into intervals and predict, per interval, whether the trial stops, completes or continues.
- **IPCW:** inverse probability of censoring weighting, which keeps evaluation unbiased when some outcomes are not yet known.

## 6. Locked definitions

- **Population:** study_type = INTERVENTIONAL and study_first_post_date on or after 2008-01-01.
- **Time zero (t0):** study_first_post_date. Registration, not start, because withdrawals happen before a trial starts.
- **Version clock:** a version becomes known at its last_update_post_date. For live data, the lastUpdatePostDate observed through API v2.
- **State at time t:** the latest version whose effective time is on or before t.
- **Event of interest (early stop):** the first version whose status is TERMINATED or WITHDRAWN. Event time is that version's effective time, which is when the public could see it.
- **Competing event:** the first version whose status is COMPLETED.
- **Reversals:** if a terminal status is later replaced by an open status, exclude the trial from training and evaluation, and count it in the data audit.
- **UNKNOWN:** censored at the status_verified_date recorded in the first version showing UNKNOWN (fallback: that version's effective time). A sensitivity analysis treats UNKNOWN as an early stop.
- **Data cutoff:** the maximum last_update_post_date in the pinned dataset revision. Open trials are censored there.
- **Landmarks:** L_k = t0 + 6k months for k = 0 to 6, kept only if the trial is open and uncensored at L_k.
- **Horizons:** 12 and 24 months after the landmark.
- **Primary target:** the CIF of early stop at L + 12 and L + 24 months, given the information available at L.
- **Secondary target:** cause-specific CIFs for operational stops (reasons: accrual, business, funding, administrative, covid19) and scientific stops (safety, efficacy), using the reason classifier from Step 6.
- **Discrete-time formulation:** four 6-month intervals after each landmark (j = 1 to 4). Features are frozen at L, and j is itself a feature. Per interval, the outcome is continue, complete or stop. The sequence ends at the first stop or completion. An interval censored before its end is dropped and ends the sequence.
- **Walk-forward origins:** T in {2016-01-01, 2017-01-01, 2018-01-01, 2019-01-01, 2020-01-01}. For origin T, training rows are landmarks with L before T, with every outcome administratively censored at T. Evaluation rows are landmarks with T <= L < T + 12 months, scored against outcomes observed through the data cutoff.
- **Origin roles:** 2016 and 2017 are for development and tuning. 2018 and 2019 are the locked test. 2020 is the locked COVID stress test, reported separately.
- **Fitted transforms** (PCA, encoders, scalers, smoothing priors) are fit on each origin's training rows only.

Metrics (reported per horizon, per landmark index, and pooled):

- **Primary:** IPCW time-dependent AUC for early stop at the horizon. Cases stopped early within the horizon. Controls had no early stop by the horizon (completions included). Rows censored before the horizon are handled with IPCW, using a Kaplan-Meier estimate of the censoring distribution.
- **Secondary:** IPCW Brier score at the horizon; calibration (predicted CIF vs Aalen-Johansen observed CIF by risk decile, plus calibration slope and intercept); lift at 10% (early-stop rate in the top 10% of predicted risk divided by the overall rate).
- **Uncertainty:** 95% cluster-bootstrap confidence intervals, resampling trials, 1,000 resamples.

## 7. Data sources and licensing

1. **Version history:** Hugging Face dataset `brbk/clinical_trials_history`, config `core`. One row per (nct_id, nct_version); about 4.3M rows across about 583K trials, roughly 1 GB of Parquet.
   - Gated: Aakrisht must accept the terms on Hugging Face and provide HF_TOKEN.
   - License CC-BY-NC-4.0: non-commercial use only. Cite it in the README and data card. Never redistribute the raw files.
   - The dataset refreshes weekly with Git tags (v2026.MM.DD). Pin one revision in config/project.yaml and log it with every run.
   - Semantics: last_update_post_date is when that version became public (the version clock). study_first_post_date is constant across versions. Post dates before about 2018 are often ESTIMATED (roughly the submit date plus one day).
   - The core config holds single-value protocol fields only. List fields (phases, conditions, interventions, arms, locations) may be missing; Step 2 confirms. The dataset card lists planned configs (locations, interventions, version_history); if they are published later, adopting them requires an ADR.
2. **ClinicalTrials.gov API v2 (live source):** `https://clinicaltrials.gov/api/v2/studies`.
   - Public, no key. Guidance is about 50 requests per minute per IP; stay at 40 or below.
   - pageSize is capped at 1000 (larger values are silently clamped). Pagination is by cursor: pass nextPageToken back as pageToken and stop when it is absent.
   - Use filter.advanced with AREA[] syntax (for example on LastUpdatePostDate) and the fields parameter to limit payloads. Step 2 confirms the exact syntax.
   - API v2 does not return version history.
3. **Internal history endpoint (verification only):** the dataset was built from ClinicalTrials.gov's undocumented `/api/int/studies/{NCT}?history=true` and `/api/int/studies/{NCT}/history/{version}`. Allowed only for small verification samples in Step 2, at 20 requests per minute or less. Never a production dependency.
4. **Current-record fields:** fields missing from the version history (for example phases and MeSH browse branches) come from one bulk API v2 snapshot using the fields parameter. They may be used as features only if Step 2's stability audit allows them (Section 8).
5. **LLM for reason labeling (Step 6 only):** Groq API, default model openai/gpt-oss-120b, provider configurable. Production never calls an LLM; it uses the distilled classifier.
6. **Biomedical sentence-embedding model** (open weights), chosen in Step 7 after a cost check.

## 8. Feature rules and families

Rules:

1. **Point-in-time:** a feature at landmark L uses only versions (of this trial and of all other trials) whose effective time is on or before L.
2. **Field whitelist:** features come from fields that have version history. A current-record-only field is allowed only if Step 2's stability audit shows it changed after version 0 in under 3% of sampled trials. Site counts are excluded unless versioned locations become available.
3. **Label-only information** (the terminal version's why_stopped, or anything from versions after L) is never a feature.
4. **Registry:** every feature is registered with name, family, source fields, versioned or not, and description. docs/features.md is generated from the registry, and a test fails if a computed feature is missing from it.
5. **Mandatory leakage tests:**
   - Future perturbation: for 500 sampled landmarks, randomly alter every version after L and assert the features at L are unchanged.
   - Whitelist test.
   - Sponsor track record uses only outcomes before L.

Families:

- **Design (as of L):** allocation, intervention model, primary purpose, masking, phase (if allowed), healthy volunteers, sex, age limits, enrollment target and type, planned duration (primary completion minus start), start date actual or anticipated, retrospective registration (start before first post), registration year.
- **Amendment signals (as of L):** versions so far, versions in the last 6 months, days since last update, cumulative slip of primary completion and completion dates versus version 0, start date slip, enrollment target change ratio versus version 0, ever suspended, currently suspended, start overdue (still not recruiting after the anticipated start), days since status last verified.
- **Sponsor (as of L):** sponsor class, organization class, number of prior registrations, and the early-stop rate among the sponsor's trials that ended before L, smoothed toward the class rate (empirical Bayes, prior weight 10). Sponsor identity is the normalized lead sponsor name (lowercase, punctuation stripped); no fuzzy entity resolution in v1.
- **Competition (as of L):** number of open interventional trials sharing at least one therapeutic area (MeSH browse branch, if allowed), overall and within the same phase group.
- **Text (as of L):**
  - Eligibility statistics: inclusion and exclusion counts, length, numeric lab thresholds, age span.
  - Biomedical sentence embeddings of eligibility criteria and brief summary, reduced by PCA to 32 dimensions fit per origin. Embeddings are computed once per distinct text hash and cached.
  - If embedding all distinct texts would take more than about 2 hours on CPU, use TF-IDF plus truncated SVD instead and record an ADR.
- **Time:** landmark index k, months since t0.

## 9. Modeling plan

Model ladder (each rung answers one question):

- **M0:** Aalen-Johansen CIF stratified by phase group (or by sponsor class if phase is not allowed). Is there any signal beyond base rates?
- **M1:** static IPCW LightGBM binary classifier at L0 only, one per horizon. The published-style static comparison.
- **M2:** discrete-time multinomial logistic regression, design features only.
- **M3:** M2 plus amendment signals. Do dynamic signals help?
- **M4:** discrete-time LightGBM with all feature families. The champion candidate.
- **Cause-specific Cox model at L0 (lifelines):** for interpretation only (hazard ratios with confidence intervals, proportional-hazards checks). Not a predictive competitor.

Random survival forests are excluded: scikit-survival forests do not handle competing risks, and a biased comparison is worse than none.

Discrete-time CIF: with interval hazards h_stop(j) and h_complete(j), survival is S(j) = product over i <= j of (1 - h_stop(i) - h_complete(i)), and CIF_stop(H) = sum over the intervals j within H of S(j - 1) * h_stop(j). Required unit test: with no covariates, the discrete-time CIF matches Aalen-Johansen at interval boundaries within tolerance.

Tuning: Optuna with a fixed budget of 40 trials per model, on development origins only. Fixed seeds. LightGBM early stopping on the last training year.

Selection rule (declared now): the champion is the model with the best mean AUC at 12 months across development origins. Ties are broken by Brier score at 12 months, then by the calibration slope closest to 1.

## 10. Evaluation discipline

- The evaluation harness (src/trialpulse/eval) is built and unit-tested on synthetic data with known answers before any model is evaluated.
- **Test lock:** evaluating origins 2018, 2019 or 2020 requires the `--unlock-test` flag AND a docs/preregistration.md committed before the run. The harness checks git history, refuses otherwise, and records the preregistration commit hash with the results and in MLflow.
- **Pre-registration** (same protocol as volatility-risk-engine): before unlocking, commit hypotheses with numeric predictions, acceptable ranges and empty results blocks. After the run, fill in the results in a new commit without editing the predictions. Falsified predictions are published, not hidden.
- EDA that informs modeling uses only landmarks before 2018-01-01. Plots of later years are allowed but labeled "descriptive only".

## 11. NLP: why trials stop

- **Taxonomy:** accrual, business, funding, administrative, covid19, safety, efficacy, other. Operational = accrual, business, funding, administrative, covid19. Scientific = safety, efficacy.
- **Labeling guide:** docs/labeling_guide.md defines each label with examples and tie-break rules. Examples: slow enrollment is accrual. A sponsor decision without detail is business. A PI leaving the institution is administrative. Futility at an interim analysis is efficacy. A data monitoring committee stop for harm is safety. A COVID mention is covid19 unless another reason clearly dominates. When several reasons are given, use the decisive one.
- **Gold set:** 400 texts, stratified by status and year, labeled by Aakrisht in a small Streamlit labeling app. Split 100 dev and 300 test with a fixed seed. Commit the labels keyed by nct_id and nct_version in labels/, without the raw texts.
- **LLM labels:** a stratified 10,000-text sample. Temperature 0, validated JSON output, prompt versioned in the repo, responses cached, batches of about 25 texts per request within provider limits, resumable. Prompt iteration uses gold-dev only, at most 3 iterations.
- **Distillation:** TF-IDF plus logistic regression, trained on the LLM labels and evaluated on gold-test. It labels every early stop in the cohort and is the only reason model used in production.
- **Reporting:** accuracy, macro-F1 with a bootstrap CI, Cohen's kappa and a confusion matrix for both the LLM and the distilled model on gold-test.

## 12. Live system

Daily job (GitHub Actions, cron 21:43 UTC; 21:30 until ADR 0045's amendment of 2026-11-17):

1. Pull records with LastUpdatePostDate on or after (the last successful watermark minus 3 days). Use the fields parameter, stay at 40 requests per minute or less, and retry with exponential backoff plus jitter on 429 and 5xx responses.
2. Normalize into the same canonical version schema used offline, validate with Pandera, and quarantine failures with counts.
3. Append new versions to live.study_versions (keyed by nct_id and last_update_post_date plus a payload hash), update live.trial_state, and record status transitions in live.outcome_events.
4. Rescore affected trials daily and all open trials weekly. Write serving.trial_scores_latest. Write serving.trial_score_history only when a score moves by 0.01 or more or the record changed.
5. Grade matured predictions into monitoring.graded_predictions. Write run metadata (counts, durations, watermark) to monitoring.pipeline_runs.

Job properties:

- **Idempotent:** a second run on the same day changes nothing.
- **Failure:** the job exits non-zero and opens a GitHub issue. The embedding model and dependencies are cached in Actions.

Supporting pieces:

- **Bootstrap:** live.trial_state starts from the latest version per trial in the pinned dataset. API deltas are then applied from the dataset cutoff forward.
- **Storage:** Neon holds only compact live, serving and monitoring tables. Step 14 includes a sizing estimate that must stay under the free plan's storage cap with at least 30% headroom.
- **Replay mode:** the same scoring and grading code can run over a historical window, using the version-history dataset as its source. This produces monitoring history with matured outcomes.
- **Serving parity:** features and scores from the live path must equal the offline path for the same trial and date (tested).

## 13. Serving and product

- **FastAPI (read-only):** /health, /v1/trials/{nct_id}/risk, /v1/trials/{nct_id}/timeline, /v1/sponsors/{name}/portfolio, /v1/areas/{area}/landscape, /v1/reasons/summary, /v1/model.
  - Pydantic v2 response models, OpenAPI docs, input validation, no personal data.
  - It reads precomputed scores and SHAP drivers from Postgres; there is no model inside the API.
- **Streamlit dashboard:** five pages. It calls the API only and handles API cold starts gracefully.
  - Portfolio: sponsor search, trials ranked by risk.
  - Trial detail: risk timeline with amendment markers, top drivers.
  - Landscape: risk and competition by therapeutic area.
  - Why trials stop: reasons over time, including the COVID spike.
  - Model health: freshness, drift, graded performance.
- **Deployment:** the API as a Docker image on Hugging Face Spaces; the dashboard on Streamlit Community Cloud; secrets only in the platform secret stores.
- **Explanations:** SHAP for M4. The top 5 drivers, with direction, are stored with every served prediction.

## 14. Monitoring and retraining

- **Data:** watermark lag at most 3 days, row-count anomalies, Pandera failure rate, schema drift.
- **Model:**
  - A weekly Evidently report on feature and score drift against the training reference (HTML artifact plus summary table).
  - Performance on matured predictions (AUC at 12 months for predictions issued at least 12 months ago), plus partial-horizon AUC for recent ones.
- **Retraining:** a quarterly scheduled workflow plus manual dispatch.
  - Train a challenger on all available data, then evaluate champion and challenger on the same most recent window with matured outcomes.
  - Promote only if the challenger's AUC at 12 months is at least the champion's minus 0.005 and its calibration slope is within [0.8, 1.2].
  - Log every decision (MLflow tags plus monitoring.promotions).

## 15. Locked stack

- **Environment and quality:** Python 3.12, uv; ruff (lint and format), mypy (strict on src/), pytest with pytest-cov, pre-commit.
- **Storage:** DuckDB and Parquet for the offline warehouse; PostgreSQL 16 (Docker Compose locally, Neon in the cloud); SQLAlchemy 2.x with psycopg 3; Alembic.
- **Data handling:** Pandera; pydantic-settings; httpx with tenacity (respx for HTTP mocking in tests); datasets and huggingface_hub.
- **Modeling:** lifelines; LightGBM; scikit-learn; Optuna; sentence-transformers; SHAP.
- **Serving and ops:** MLflow (hosted free on DagsHub); FastAPI with uvicorn; Streamlit with Plotly; Evidently; Docker; GitHub Actions.
- **Step 6 only:** Groq SDK.

## 16. Repo layout

```
trialpulse/
  SPEC.md
  README.md
  LICENSE
  pyproject.toml
  uv.lock
  docker-compose.yml
  Dockerfile.api
  .env.example
  .pre-commit-config.yaml
  .github/workflows/        ci.yml, daily.yml, retrain.yml
  config/project.yaml       dataset revision, cutoff, landmarks, horizons, origins, seeds
  alembic/                  migrations for the live, serving and monitoring schemas
  labels/                   committed gold labels (ids and labels only, no raw text)
  src/trialpulse/
    config.py
    feasibility/            spike.py
    ingest/                 history.py, ctgov_api.py, current_fields.py
    contracts/              pandera schemas, canonical version schema
    warehouse/              build.py, audits
    cohort/                 population, outcomes, landmarks, person-period
    eda/                    report.py
    nlp/                    taxonomy.py, labeling_app.py, llm_labeler.py, distill.py
    features/               registry.py, design.py, amendments.py, sponsor.py, competition.py, text.py
    models/                 aalen_johansen.py, static_clf.py, discrete_time.py, cox.py
    eval/                   ipcw.py, metrics.py, walkforward.py, lock.py, bootstrap.py
    scoring/                score.py, registry.py
    live/                   daily.py, replay.py
    monitor/                drift.py, grading.py, alerts.py
    api/                    main.py, schemas.py, db.py
  app/                      Streamlit dashboard (Home.py plus pages)
  tests/                    unit and integration tests, recorded API fixtures
  docs/
    progress.md
    interview_notes.md
    adr/
    feasibility_report.md
    data_dictionary_history.md
    data_audit.md
    eda.md
    labeling_guide.md
    features.md
    results_dev.md
    cox_report.md
    preregistration.md
    results.md
    model_card.md
    data_card.md
    figures/
  data/                     gitignored: raw, warehouse, caches
```

## 17. Configuration and secrets

- .env (gitignored) and .env.example (names only): HF_TOKEN, DATABASE_URL, NEON_DATABASE_URL, MLFLOW_TRACKING_URI, MLFLOW_TRACKING_USERNAME, MLFLOW_TRACKING_PASSWORD, GROQ_API_KEY.
- GitHub Actions uses repository secrets with the same names.
- config/project.yaml holds every tunable constant from Section 6. Code never hardcodes them.

## 18. Roadmap

Each step lists Build, Acceptance and Verify. Verify commands are PowerShell, one per line.

### Step 1: Repo skeleton, tooling, CI

Build:

- uv project on Python 3.12 with a src layout; package trialpulse with config loading (pydantic-settings plus project.yaml).
- pre-commit: ruff, ruff format, mypy, end-of-file-fixer, trailing-whitespace, check-added-large-files.
- GitHub Actions CI running lint, types and tests on push and pull request.
- docker-compose.yml with Postgres 16 and a healthcheck.
- .gitignore covering data/, .env, mlruns/, *.parquet, *.duckdb; .env.example; a README stub; MIT LICENSE (Aakrisht Yadav, 2026).
- docs/progress.md, docs/interview_notes.md, docs/adr/0001-record-architecture-decisions.md, and docs/preregistration.md (header only).

Acceptance: lint, format, types and tests clean; a smoke test loads the config; the Postgres container is healthy; pre-commit passes on all files; the public GitHub repo exists and CI is green.

Verify:
```
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest -q
docker compose up -d
docker compose ps
uv run pre-commit run --all-files
gh run list --limit 1
```

### Step 2: Feasibility spike (go/no-go)

Build src/trialpulse/feasibility/spike.py, runnable per part:

- **a. Download:** fetch the pinned core revision to data/raw/history/. Aakrisht accepts the dataset terms and sets HF_TOKEN first.
- **b. Profile in DuckDB:**
  - Every column with its type (write docs/data_dictionary_history.md).
  - Row and trial counts, versions per trial, date ranges, null rates for key columns, share of ESTIMATED post dates by year.
  - Whether phases, conditions, interventions, arm counts, locations, status_verified_date and eligibility text exist as columns.
- **c. Cohort counts:** interventional trials first posted since 2008; latest-status counts (TERMINATED, WITHDRAWN, COMPLETED, UNKNOWN, open) by first-post year; why_stopped coverage among early stops.
- **d. Automated check:**
  - For 200 seeded random cohort trials, compare the dataset's latest version with the official API v2 record on overall status, start date, primary completion date, enrollment count, sponsor class and why_stopped.
  - Count a mismatch only if the official lastUpdatePostDate is on or before the dataset cutoff.
- **e. Manual check (Aakrisht):** for 10 of those trials, compare version 0 in the dataset with the original version on the clinicaltrials.gov Record History tab. Record the results in the report.
- **f. Stability audit for list fields:**
  - For 150 seeded trials, fetch version histories from the internal history endpoint (at most 20 requests per minute, verification only).
  - Measure how often phases, conditions, interventions, arm count and location count changed after version 0.
  - If that endpoint is unavailable, fall back to Aakrisht inspecting 20 trials' Record History tabs by hand, and treat every list field as not allowed unless that check shows no changes.
- **g. API v2 check:**
  - Pull the last 7 days of updates with the LastUpdatePostDate filter and pagination; report counts, pages and elapsed time.
  - Confirm the filter syntax and the JSON path of every field TrialPulse will ingest.
  - Run one bulk pull of the current-record-only fields for the cohort into a Parquet file.
- **h. Write docs/feasibility_report.md** with a GO or NO-GO against these criteria:
  - at least 200,000 cohort trials
  - last_update_post_date present for at least 99% of versions
  - automated agreement of at least 95% on the compared fields
  - manual check passing at least 9 of 10
  - at least 20,000 early stops in the cohort
  - why_stopped present for at least 80% of early stops
  - the API v2 delta pull working end to end

  Also list which current-record-only fields pass the under-3% stability rule.

Acceptance: the report is complete, with numbers and a stated decision. No module outside feasibility/ imports anything that calls the internal endpoint. If the result is NO-GO, stop; the planning chat decides the fallback.

Verify:
```
uv run python -m trialpulse.feasibility.spike --part all
uv run pytest -q
```
Then open docs/feasibility_report.md.

### Step 3: Warehouse, contracts and live schemas

Build:

- **DuckDB warehouse at data/warehouse.duckdb:**
  - raw_versions: typed from Parquet.
  - versions: cleaned, with canonical enums, dates parsed with a precision flag, normalized text.
  - trials: one row per trial with t0, first and last version, latest status.
- **One canonical version schema (Pandera),** shared by the offline dataset and live API v2 rows, so all downstream code is source-agnostic.
- **Alembic migrations** for the Postgres schemas live, serving and monitoring (tables created, empty).
- **Data audit part 1 in docs/data_audit.md:** duplicate (nct_id, nct_version) rows, non-monotonic post dates across versions, impossible dates, enum drift, status reversals.

Acceptance: building the warehouse twice gives identical row counts and table checksums; Pandera validates the cohort, with failures quarantined and counted; `alembic upgrade head` works on local Postgres; tests cover date parsing, enum mapping and idempotency on a small fixture.

Verify:
```
uv run python -m trialpulse.warehouse.build
uv run python -m trialpulse.warehouse.build
uv run alembic upgrade head
uv run pytest -q
```

### Step 4: Cohort, outcomes and landmarks

Build:

- Population filter.
- Event extraction per Section 6: first terminal version, reversals excluded, the UNKNOWN rule, the data cutoff.
- Landmark table (trial by k, with at-risk logic).
- Person-period expansion for discrete-time training.
- Per-landmark evaluation labels (event type and time, censoring time).
- Data audit part 2: cohort funnel and outcome counts by first-post year.

Acceptance:

- Unit tests on hand-built mini histories cover: withdrawn at month 3, terminated at month 20, completed at month 8, UNKNOWN at month 30, open at cutoff, a reversal, registration after start, and missing dates.
- An Aalen-Johansen sanity table (early-stop CIF at 12 and 24 months by phase group) is printed and saved.

Verify:
```
uv run python -m trialpulse.cohort.build
uv run pytest tests/cohort -q
```

### Step 5: Exploratory data analysis

Build src/trialpulse/eda/report.py, which regenerates docs/eda.md and docs/figures/:

- Early-stop CIF by phase, sponsor class and registration year.
- The stop-versus-complete competing view.
- Amendment behavior (date slips, enrollment target changes) for trials that later stopped versus completed, measured at the 12-month landmark.
- Registration lag.
- ESTIMATED post-date share by year.
- A descriptive COVID-era shift.
- End with 5 to 8 findings and their modeling implications.

Acceptance: one command regenerates everything; every claim in eda.md points to a figure or table; modeling-relevant analysis uses landmarks before 2018-01-01 only (Section 10).

Verify:
```
uv run python -m trialpulse.eda.report
```

### Step 6: Why trials stop (NLP)

Build:

- Taxonomy and labeling guide (Section 11).
- Streamlit labeling app for the 400-text gold set. Aakrisht labels it; expect 2 to 3 hours.
- LLM labeling of the stratified 10,000-text sample.
- Distilled TF-IDF plus logistic regression classifier.
- A reasons table in the warehouse for every early stop.
- A reasons addendum in docs/eda.md (distribution by year, phase and sponsor class).

Acceptance:

- Gold-test results are reported for the LLM and the distilled model (accuracy, macro-F1 with CI, kappa, confusion matrix).
- Target: LLM macro-F1 of at least 0.80 on gold-test. If it is not reached within 3 prompt iterations on gold-dev, stop and report.
- The gold-test split is never used for prompt or model tuning.

Verify:
```
uv run streamlit run src/trialpulse/nlp/labeling_app.py
uv run python -m trialpulse.nlp.llm_labeler --sample 10000
uv run python -m trialpulse.nlp.distill
uv run pytest tests/nlp -q
```

### Step 7: Point-in-time features

Build: the feature registry and families (Section 8); features for every landmark row; docs/features.md generated from the registry; a null-rate report; the embedding cache with its cost check.

Acceptance: all three leakage tests pass; the registry completeness test passes; building features twice gives identical output hashes.

Verify:
```
uv run python -m trialpulse.features.build
uv run pytest tests/features -q
```

### Step 8: Evaluation harness and test lock

Build: IPCW weights, AUC and Brier at a horizon, calibration, lift at 10%, cluster bootstrap, the walk-forward runner, and the test lock (Section 10).

Acceptance:

- Metric tests on synthetic data pass: perfect scores give AUC 1, random scores give about 0.5, no censoring makes IPCW equal to unweighted, and constructed censoring patterns give known values.
- M0 runs end to end on development origins.
- A test proves locked origins cannot be evaluated without the flag and a committed preregistration.

Verify:
```
uv run pytest tests/eval -q
uv run python -m trialpulse.eval.walkforward --model m0 --origins dev
```

### Step 9: Baselines and Cox analysis

Build:

- M0 and M1 on development origins.
- Cause-specific Cox at L0 with hazard ratios, confidence intervals and Schoenfeld-residual checks (docs/cox_report.md).
- Every run logged to MLflow on DagsHub with git commit, dataset revision, config, metrics and artifacts.

Acceptance: results table in docs/results_dev.md; MLflow runs visible on DagsHub; zero test-lock unlock events.

Verify:
```
uv run python -m trialpulse.eval.walkforward --model m1 --origins dev
uv run python -m trialpulse.models.cox
```

### Step 10: Discrete-time models and tuning

Build:

- M2, M3 and M4 with person-period training and CIF computation.
- Optuna tuning on development origins.
- An ablation table: design only, plus amendments, plus sponsor and competition, plus text.
- Champion selected by the declared rule.

Acceptance: the no-covariate CIF matches Aalen-Johansen within tolerance (tested); the ablation table is in docs/results_dev.md; runtime and model size are reported; zero unlock events.

Verify:
```
uv run pytest tests/models -q
uv run python -m trialpulse.eval.walkforward --model m4 --origins dev --tune
```

### Step 11: Pre-registration, locked test and results

Build:

- Draft docs/preregistration.md with the planning chat: hypotheses with numeric predictions and ranges. Examples:
  - M4 beats M1 at L0.
  - The gain from amendment signals grows with landmark index.
  - Operational stops are more predictable than scientific ones.
  - Calibration slope lands in [0.8, 1.2].
  - The COVID origin degrades AUC.
- Commit it. Then unlock and evaluate origins 2018 and 2019 (primary) and 2020 (COVID stress).
- Write docs/results.md: headline table with CIs, AUC by landmark index, calibration plots, lift, cause-specific results, the UNKNOWN sensitivity analysis, and every falsified prediction.

Acceptance: the preregistration commit precedes the results commit (both hashes cited); one command reproduces results.md; predictions are not edited after unlock.

Verify:
```
git log --oneline -- docs/preregistration.md docs/results.md
uv run python -m trialpulse.eval.walkforward --model all --origins test --unlock-test
```

### Step 12: Explainability, model card, data card

Build:

- SHAP global importance and per-prediction drivers for M4.
- Three example risk timelines chosen by a seeded draw from test-origin trials: one stopped, one completed, one still open.
- docs/model_card.md: intended use, out-of-scope uses, metrics, limitations, ethics, license.
- docs/data_card.md: sources, licenses, citation, known biases (self-reported data, US-centric mandate, estimated pre-2018 dates, UNKNOWN statuses).

Acceptance: figures regenerate from one command; both cards are complete and consistent with results.md.

### Step 13: Scoring pipeline and model registry

Build:

- score(as_of_date), which rebuilds features and predictions for all open trials on any date.
- MLflow registry with champion and challenger aliases.
- Change-only score history.
- Local Postgres serving tables.

Acceptance: scoring the same date twice gives identical hashes; for a historical date, scores equal the evaluation harness predictions for the same landmark rows (training-serving parity test).

Verify:
```
uv run python -m trialpulse.scoring.score --as-of 2019-06-30
uv run pytest tests/scoring -q
```

### Step 14: Live ingestion and daily workflow

Build:

- The API v2 client, within the Section 7 limits.
- Normalization into the canonical schema, validation, upserts to Neon, the watermark, outcome events and rescoring.
- Bootstrap from the dataset cutoff.
- .github/workflows/daily.yml with secrets and failure issue creation.
- CI tests use recorded API responses only; no network access in CI.

Acceptance:

- The first live run completes, and a second run the same day is a no-op.
- For 50 trials unchanged since the dataset cutoff, the API v2 path and the dataset path produce identical canonical rows.
- The storage estimate stays under the Neon free cap with at least 30% headroom.

Verify:
```
uv run python -m trialpulse.live.daily --target local
uv run python -m trialpulse.live.daily --target local
uv run pytest tests/live -q
gh workflow run daily.yml
gh run list --workflow daily.yml --limit 1
```

### Step 15: API service

Build: the FastAPI endpoints (Section 13), Pydantic schemas, tests against a seeded test database, Dockerfile.api, and deployment to Hugging Face Spaces.

Acceptance:

- All endpoint tests pass, and the OpenAPI docs render.
- The image builds and runs locally.
- p95 latency is under 200 ms for /v1/trials/{nct_id}/risk in a local load test.
- The public URL is in the README.

Verify:
```
uv run pytest tests/api -q
docker build -f Dockerfile.api -t trialpulse-api .
docker run --rm -p 8000:10000 --env-file .env trialpulse-api
```
Then open http://localhost:8000/docs.

### Step 16: Dashboard

Build: the five Streamlit pages (Section 13), deployed to Streamlit Community Cloud and reading only from the API.

Acceptance: every page works against the deployed API; cold starts are handled; the disclaimer is visible on every page; screenshots are saved to docs/figures/.

Verify:
```
uv run streamlit run app/Home.py
```

### Step 17: Monitoring, retraining and replay

Build:

- The weekly Evidently job and matured-prediction grading.
- A replay from 2023-01-01 to 2024-06-30 at weekly cadence to create monitoring history.
- .github/workflows/retrain.yml with the promotion gate.
- The Model health page and the alert path.

Acceptance: the replay populates the monitoring tables and the Model health page; a forced failure opens a GitHub issue; one full retrain cycle runs and logs its promotion decision.

Verify:
```
uv run python -m trialpulse.live.replay --start 2023-01-01 --end 2024-06-30 --cadence weekly
uv run python -m trialpulse.monitor.drift
gh workflow run retrain.yml
```

### Step 18: Documentation and polish

Build:

- The README: problem, users, headline results with CIs, a Mermaid architecture diagram, how point-in-time reconstruction, landmarks and competing risks work, a quickstart for Windows PowerShell, live links, limitations, license and dataset citation.
- Complete ADRs, a CHANGELOG and a demo GIF.
- Resume bullets drafted from results.md, with numbers copied exactly.

Acceptance: a fresh clone follows the README quickstart successfully on Windows; all links work; CI is green.

### Stretch (only after Step 18, in this order)

1. DeepHit (pycox) as an extra challenger inside the same walk-forward harness.
2. A per-trial risk memo written by an LLM strictly from stored SHAP drivers and version diffs, with an automated fabrication check: every number and date in the memo must appear in the source payload.

## Amendments

Accepted ADRs that change or refine this file. Where an amendment and an earlier section differ, the amendment applies.

- **ADR 0001, recording architecture decisions** (docs/adr/0001-record-architecture-decisions.md): every accepted decision is a numbered ADR in docs/adr/ (context, decision, alternatives, consequences), as Section 3 asks; an ADR that changes or refines this file is listed here.
- **ADR 0002, configuration loading** (docs/adr/0002-configuration-loading.md): config/project.yaml is read through the pydantic-settings YAML source, so PyYAML (through the pydantic-settings[yaml] extra) joins the locked stack in Section 15. Environment variables and .env cannot override project.yaml. Secrets come only from the environment or .env (Section 17).
- **ADR 0003, pre-commit hooks** (docs/adr/0003-local-pre-commit-hooks.md): ruff and mypy run in pre-commit as local hooks through uv run, so their versions come from uv.lock (Section 15, Step 1).
- **ADR 0004, test lock** (docs/adr/0004-test-lock.md): the Section 10 test lock needs more than the --unlock-test flag and a committed docs/preregistration.md. It also requires an annotated git tag prereg-v1 on a commit whose docs/preregistration.md has a 'Registered: YYYY-MM-DD' line and no placeholder text, and the tagged commit must be an ancestor of HEAD. The tag and commit hashes are recorded with the results.
- **ADR 0005, local Postgres port** (docs/adr/0005-local-postgres-host-port.md): the local Docker Compose Postgres (Section 15) is published on host port 15432 instead of 5432, and the local DATABASE_URL uses 15432.
- **ADR 0006, phase feature** (docs/adr/0006-phase-feature.md): Step 2 part b found no per-version phase column in the core config, and current-record phase fails the Section 8 stability rule. Current-record phase stays out of the main model (M1 to M4); the design family uses a "phase stated in the title" feature parsed from the versioned official and brief titles as of the landmark, and M0 stratifies by sponsor class (its Section 9 fallback). Current-record phase appears only in a labeled sensitivity analysis, never in headline results.
- **ADR 0007, competition** (docs/adr/0007-competition-without-therapeutic-area.md): the Section 8 competition family is the versioned count of all open interventional trials at the landmark, from every trial's status history. The therapeutic-area and phase-group splits are dropped from v1, because no point-in-time therapeutic area exists. A classifier mapping versioned title and summary text to MeSH-based areas stays a possible later improvement, with its own ADR.
- **ADR 0008, ClinicalTrials.gov attribution** (docs/adr/0008-clinicaltrials-gov-attribution.md): following the ClinicalTrials.gov terms and conditions, the README, the data card (Step 12) and every dashboard page (Step 16) show the source attribution (ClinicalTrials.gov), a 'data as of' date (the date ClinicalTrials.gov processed the data) and a note that TrialPulse normalizes the records and adds derived risk scores.
- **ADR 0009, test lock published on origin** (docs/adr/0009-test-lock-requires-published-tag.md): in addition to ADR 0004, the prereg-v1 tag must exist on origin as the same annotated tag object, pointing at the same commit (checked with git ls-remote), so the registration is public before any locked result exists.
- **ADR 0010, reference labels** (docs/adr/0010-reference-labels-from-an-adjudicated-model-panel.md): the Section 11 gold set is not labeled by hand. It holds reference labels from an adjudicated model panel: three independent labelers per text that see only the labeling guide and the text, a fourth labeler for splits, and a fresh labeler relabeling a seeded 10% for a consistency check. It is always described with that wording, never as human-labeled. Any model graded against these labels must come from a different model family than the panel. Test labels are committed before any LLM prompt work, prompt work uses only the dev items, and a test checks that no test text appears in the prompt files. The labeling app becomes an optional review tool.
- **ADR 0011, automated version check** (docs/adr/0011-automated-version-check-replaces-the-manual-check.md): the Step 2 manual check (at least 9 of 10 trials) is replaced by an automated check of 100 versions (version 0 and one seeded later version of 50 seeded cohort trials with at least 2 versions) against the internal history endpoint, verification only, at 20 requests per minute or less. The GO criterion is at least 95% agreement on the checklist fields, with every mismatch labeled by cause. docs/feasibility_manual_check.csv stays as an optional spot check. Step 2 is GO when every automated criterion passes.
- **ADR 0012, canonical text and individual sponsors** (docs/adr/0012-canonical-text-and-individual-sponsors.md): every free-text field, from the dataset's HTML or API v2's Markdown, is stored in one canonical plain-text form (one line per paragraph or list item, CommonMark list rules, entities and Markdown escapes removed, email addresses replaced by a marker) and keyed by its SHA-256. A sponsor is an individual when its class is INDIV or its name carries a personal degree title and no organization word; individuals get no stored name or key, and their sponsor track record (Section 8) is the class-level rate.
- **ADR 0013, population at each landmark** (docs/adr/0013-population-decided-at-each-landmark.md): the Section 6 population is decided point-in-time. A landmark row exists only if the version in effect at the landmark says INTERVENTIONAL (when versions share a post date, the higher version number is in effect); the first-post condition stays trial-level. Outcomes use the trial's whole version history, and a trial with no version posted yet at a landmark has no row there.
- **ADR 0014, UNKNOWN from the registry's rule** (docs/adr/0014-unknown-from-the-registry-rule.md): the registry's UNKNOWN label is not used. Where a version shows UNKNOWN, its submitted status is last_known_status, which the canonical contract carries (warehouse schema version 2, Alembic revision 0002). A state is lapsed on a date when its submitted status is NOT_YET_RECRUITING, RECRUITING, ENROLLING_BY_INVITATION or ACTIVE_NOT_RECRUITING, its completion date (else its primary completion date, at the end of its precision period; both missing counts as passed) is before that date, and the end of the month 24 months after its status-verified month is before that date. A state lapsed at a landmark is not open there. This replaces Section 6's UNKNOWN clause: a trial whose last state is lapsed at the data cutoff is censored at that state's status verified date (fallback: its post date), and a lapse that a later version resolves censors nothing. The constants are in config/project.yaml (unknown_rule).
- **ADR 0015, intervals within the observation window** (docs/adr/0015-intervals-end-within-the-observation-window.md): in the Section 6 discrete-time formulation, an interval exists for a trial only if it ended on or before the end of observation (the data cutoff, or the origin for training rows), whatever happened in it. An event dated on the origin is not known at the origin.
- **ADR 0016, training labels as of each origin** (docs/adr/0016-training-labels-as-of-each-origin.md): for walk-forward origin T, the training rows of Section 6 come from the cohort built from versions posted before T, with observation ending on T. A training row's outcome, censoring, lapse resolution and reversal exclusion use nothing posted on or after T. The cohort build writes the training rows of every origin, and the harness refuses training rows dated after their origin. Evaluation rows keep outcomes through the data cutoff.
- **ADR 0017, IPCW censoring weights by sponsor class** (docs/adr/0017-ipcw-censoring-weights-by-sponsor-class.md): the IPCW metrics of Section 6 estimate the censoring distribution separately within each lead sponsor class at the landmark. A class with fewer than 200 rows among the evaluation rows of an origin shares one pooled curve with the other small classes; the groups are decided once per origin and reused at every landmark index (evaluation.censoring_min_rows in config/project.yaml). At a tied time, events come before censorings. The same metrics with one curve for all rows are reported as the sensitivity check.
- **ADR 0018, sponsor identity and aliases** (docs/adr/0018-sponsor-identity-and-aliases.md): the sponsor track record of Section 8 reads versions posted strictly before the landmark. A sponsor key carries no record of its own when the sponsor is an individual, a placeholder name, or a person named by title; such sponsors get the class-level rate. A key A is an alias of a key B on day L when B took at least 2 of the trials that left A, those are more than half of the trials that left A or still post under A, and the first of those replacements was posted more than 365 days before L; the record of a sponsor sums over its aliases (features.sponsor_alias_min_trials and features.sponsor_alias_wait_days in config/project.yaml).
- **ADR 0019, text components** (docs/adr/0019-text-components-by-tf-idf-and-truncated-svd.md): embedding the 835,435 distinct texts in effect at a landmark would take about 20 hours on CPU, so the Section 8 fallback applies. The text components are TF-IDF over hashed words reduced by truncated SVD to 32 dimensions per text field, with the document frequencies and the SVD fitted per origin on the distinct texts of that origin's training rows. No sentence-embedding model is used in v1 (Section 7, item 6), and sentence-transformers leaves the locked stack of Section 15. joblib and threadpoolctl, which the feature build imports and scikit-learn already installs, are direct dependencies.
- **ADR 0020, intervention types** (docs/adr/0020-intervention-types-from-the-interventions-config.md): the dataset's `interventions` config holds the interventions of each version (it agrees with the registry's own version history on 973 of 973 sampled versions), so it is a second offline source (Section 7). The design family gains the number of interventions, the number of intervention types and one flag per type. The canonical version schema gains intervention types at the Step 14 warehouse rebuild.
- **ADR 0021, feature conventions** (docs/adr/0021-point-in-time-feature-conventions.md): every feature that compares registry dates compares calendar months (so "days since" in Section 8 are months), and the enrollment target change of Section 8 is two features (the target ratio while the count is ESTIMATED, the number enrolled over the first target once it is ACTUAL) with an enrollment-closed flag in the amendment family. Features are computed once per landmark row, whatever cohort the row belongs to. The class rates of the sponsor rate and the text components are fitted per origin on its training rows. Feature queries read a whitelist view that shows the submitted status in place of the registry's UNKNOWN label. A derived start-anticipated flag replaces the start date type, which the registry records from 2017 on only. "Versions in the last 6 months" counts from the previous landmark.
- **ADR 0022, sponsors named by a personal title** (docs/adr/0022-no-stored-names-for-sponsors-named-by-a-personal-title.md): extending ADR 0012, a sponsor whose normalized name opens with a personal title and holds no organization word is an individual: no name and no key is stored for it on either path, and the canonical contract refuses such a key (warehouse schema version 3).
- **ADR 0023, M1's training rows** (docs/adr/0023-m1-trains-on-registrations-whose-horizon-has-passed.md): for a horizon of H months, M1 (Section 9) trains on the landmark 0 rows first posted more than H months before the origin, weighted for lapse censoring by sponsor class on those rows; early stopping uses the latest 12 months of them. A registration of the last H months has a label only if the trial already ended, so such rows are left out, not weighted.
- **ADR 0024, the ladder nests** (docs/adr/0024-the-model-ladder-nests.md): the sponsor class is a feature of M2 and M3 (Section 9), so each rung holds the one below: M0 the sponsor class, M2 plus the design family, M3 plus the amendment signals, M4 every family. Every discrete-time rung also has the interval and the landmark index. The ablation of Step 10 adds the same families one at a time to M4's learner.
- **ADR 0025, discrete-time models** (docs/adr/0025-discrete-time-models-tuning-and-comparison.md): person-period rows from the cohort as of the origin, without censoring weights; M4's trees by early stopping on the intervals that ended in the last 12 months; a tuning trial is a setting fitted on a tenth of the training trials and scored by the selection rule of Section 9 on the development origins, and the chosen settings are committed in config/tuned/; the tuning and the --tune option refuse every origin that is not a development origin; the champion is chosen among the rungs of the ladder that score every landmark index (M0, M2, M3, M4); differences between models use a paired cluster bootstrap.
- **ADR 0026, the champion leaves out the text families** (docs/adr/0026-the-champion-leaves-out-the-text-families.md): M4 is the discrete-time LightGBM on every feature family but text (54 features) and the champion candidate; the text families are the ablation rung m4-text and leave the production pipeline (Steps 13 and 14 compute no text feature); M4 keeps the settings tuned in Step 10; M1 is unchanged.
- **ADR 0028, cause-specific results** (docs/adr/0028-cause-specific-results-without-a-cause-specific-model.md): no cause-specific model is fitted. The secondary target of Section 6 is the H3 analysis of the pre-registration: the champion's all-cause score evaluated against operational and against scientific early stops at 12 and 24 months, with the labels and censoring weights of the main metric estimated on all evaluation rows before the rows of the other kind are left out. These are the cause-specific results of Step 11.
- **ADR 0029, the UNKNOWN sensitivity analysis** (docs/adr/0029-the-unknown-sensitivity-analysis.md): a cohort variant in which a trial lapsed at the data cutoff stops early at its lapse date (adding the rows the main cohort leaves out), with features from the same code; the champion, trained as in the main run, scores its evaluation rows; AUC, Brier score, lift at 10% and calibration slope at 12 and 24 months are reported per test origin beside the main results.
- **ADR 0030, Step 11's verify command** (docs/adr/0030-step-11-verify-command-is-the-run-plan.md): the Step 11 verify command `walkforward --model all --origins test --unlock-test` is replaced by the approved run plan's jobs (one per model and origin, one per comparison pair, H3, H5 and the UNKNOWN analysis, each from the tagged commit), then `uv run python -m trialpulse.eval.results`.
- **ADR 0031, the record of the locked run** (docs/adr/0031-presentation-only-regeneration-of-the-results.md): docs/results.md as committed in 4991ea5 (now 7762415) is the record. The generator was changed for presentation only (it names the record commits and writes a failed comparison as failed) and the file regenerated with a note at its top; a test holds its numbers to the record's.
- **ADR 0032, calibration after the locked test** (docs/adr/0032-calibration-after-the-locked-test.md): the champion's 24-month calibration below the registered range is a documented known limitation, and the fall of its calibration slope over the locked origins is stated as a trend whose cause is not established. Any recalibration from here on is a post-test product change: labeled as such, never mixed into the registered results, and judged by the live monitoring of Step 17, which tracks the calibration slope.
- **ADR 0033, explanations of the champion** (docs/adr/0033-explanations-of-the-champion.md): the five drivers stored with a prediction (Section 13) are exact TreeSHAP values, from LightGBM's own pred_contrib, of the log-odds of an early stop against continuing averaged over the horizon's intervals; the interval column is never a driver, and the explanations state how closely that log-odds ranks rows like the served risk. The shap package is not added. Explained models must reproduce the scores they explain. Example timelines are drawn by the seeded rule of the ADR.
- **ADR 0034, scoring between landmarks and beyond landmark 6** (docs/adr/0034-scoring-between-landmarks-and-beyond-landmark-6.md): a served score on a date d computes every feature as of d with the time features held at the last landmark passed (capped at 6), the recent-versions window sliding the trial's last landmark gap, and the horizon starting on d, if a development check finds its 12-month AUC no more than 0.005 below the latest landmark row's at both development origins; otherwise the latest landmark row is served. Trials 42 to 59 and 60 to 119 months after registration are scored on landmark 6 and flagged "outside the validated range" only for an age band whose development AUC is at least landmark 6's minus 0.03 with at least 100 early stops per origin; older trials, failed bands and trials with a visible status reversal get a reason code and no score. The checks are development evidence, outside the registered results. The served champion is M4 fitted on all data, registered apart from the per-origin models; every score-history row records why the score changed.
- **ADR 0035, a cheaper exact driver pass** (docs/adr/0035-a-cheaper-exact-driver-pass.md): the drivers of Section 13 skip the completion class's trees, and the trees that never split on the interval column are explained once instead of once per interval. The values are still LightGBM's pred_contrib (ADR 0033); every call checks them against the full pass on its first 16 rows and refuses a difference above 1e-9.
- **ADR 0036, Windows' throttling** (docs/adr/0036-long-jobs-opt-out-of-windows-throttling.md): every command started through trialpulse.cli.run, and each worker of the warehouse build, asks Windows not to throttle its execution speed; outside Windows the call does nothing. Long jobs still run only with the charger in.
- **ADR 0037, live features** (docs/adr/0037-live-features-from-compact-state-and-a-shared-final-select.md): Neon holds compact state, not versions from the dataset: one wide row per trial that can still be scored or counted (the latest-record fields features read, the five version-0 values, the version count, ever suspended, the post dates of the last 185 days, the lapse date), a sponsor file with every trial's thin data and the resumable sponsor pass, and compact API v2 rows after go-live (title phase, intervention types and a keyed sponsor id in place of texts, interventions and names). A record's identity is a hash of the fields features read, with the submitted status. One final SELECT (`feature_select_sql`) turns feature inputs into the 54 features on both paths. Serving rows are compact. An export adapter turns compact rows back into what the offline code reads.
- **ADR 0038, serving parity** (docs/adr/0038-serving-parity-c.md): for any feed with at most one record per trial and post date, seen before the sponsor pass passes its date, the live path equals the offline path on that feed on all 54 features; what the API hides is the accepted loss, reported apart. Five layers: CI on synthetic histories and recorded pages, the replay on the laptop, the cutoff reproduced, the census (ADR 0042), and two post-go-live checks. Layers 1 to 4 pass before go-live. Amended 2026-11-10: layer 5a compares the risks with an absolute tolerance of 1e-12 (ADR 0034's reproduction tolerance), every other column exact, because the live risks come from a Linux runner and 5a runs on Windows.
- **ADR 0039, grades** (docs/adr/0039-grades-and-replay-rows-outside-neon-tables.md): `monitoring.graded_predictions` holds aggregates, not rows (Section 12); one compressed score file per month sits in Neon; replay rows and row-level grades stay in data/ on the laptop. Step 14 grades nothing; grading is built in Step 17.
- **ADR 0040, the gated dataset** (docs/adr/0040-the-gated-dataset-stays-on-the-laptop.md): on the laptop the dataset may be read by any job Aakrisht approves; the one-time bootstrap is the only path from it into the live system; after that only aggregates, models and named summaries leave the laptop. The retrain and the promotion gate run on the laptop (Section 14, Step 17). No HF_TOKEN in GitHub, the dataset modules refuse under GITHUB_ACTIONS, and a test keeps them out of every workflow's imports.
- **ADR 0041, the gap** (docs/adr/0041-one-later-read-of-the-gap.md): before go-live, one later read on the laptop of the rows posted after the pinned cutoff, from `anamnesis-data/clinical_trials_history` at a pinned commit, after the real API pull, so the read also measures what the API hid (Section 7, item 1, for the bootstrap only).
- **ADR 0042, the census** (docs/adr/0042-the-census-is-the-acceptance-test.md): Step 14's 50-trial acceptance is replaced by a census of every unchanged trial with the seeded 50 as a named subset. `normalize_text` drops a Markdown line that is only an HTML comment; every field a served feature reads matches except differences from registry changes made without a new version, each counted with its cause; summary and eligibility differences are counted, not failed; a difference in a field no feature reads never creates a version, a history row or a record_change reason.
- **ADR 0043, the timeline** (docs/adr/0043-the-timeline-starts-at-go-live.md): the risk line starts at go-live with no back-scores; amendment markers (post date and a code of what changed) are stored as arrays per trial (Section 13, Step 16). Amended 2026-11-18: when markers are read, a marker is named the first posting, and counted nowhere, only when its date equals the trial's first-post date in the live state, which the API reads through the view `serving.trial_first_posts` (migration 0009); one table of words (`trialpulse.markers`) names the codes for the API and the memo, the dates code as "dates or status verification".
- **ADR 0044, sponsor ids** (docs/adr/0044-sponsor-identity-by-keyed-hash.md): sponsor identity in Neon and in the sponsor file is HMAC-SHA256 of the sponsor key under SPONSOR_ID_KEY, which lives only in .env and GitHub secrets (Section 17 gains the name). A sponsor of class OTHER, UNKNOWN or AMBIG whose name is two or three plain words with no organization word gets no stored or shown name.
- **ADR 0045, run control** (docs/adr/0045-run-control-backups-and-retention.md): the date of a run is API v2's dataTimestamp; the pull starts at the watermark minus 3 days; a NULL gate, quarantine by payload hash, computed scope, three transactions, a lease, a full run every 7 days, an alarm at 60 and a kill at 90 minutes; a second daily cron that does nothing after a succeeded run; a failure issue from a separate job; weekly backups by a scheduled task on the laptop; retention alerts at 600 and 700 MB with deletes only after a confirmed laptop export; reason labels for new stops deferred to Step 15. The constants are in config/project.yaml (live). Step 14's verify gains a local bootstrap and `gh secret list`. Amended 2026-11-17: the crons move off the half hour to 21:43 and 00:47 UTC (GitHub started the :30 runs hours late), and the laptop's backup and retrain windows follow.
- **ADR 0046, areas** (docs/adr/0046-areas-from-the-current-record-for-display-only.md): an area of `/v1/areas/{area}/landscape` is a top-level MeSH disease category (tree C) or Mental Disorders (F03) found among the current record's ancestor terms, through a fixed list; a trial counts in every area it belongs to, and responses say area totals can exceed the trial count; areas are display data from API v2, labeled as the current record, and never feed a score (ADR 0007 is unchanged).
- **ADR 0047, sponsor lookup** (docs/adr/0047-sponsor-lookup-through-display-names-only.md): a portfolio is found by matching the normalized name against stored display names; the API never holds SPONSOR_ID_KEY; a sponsor without a display name answers 404 with exactly the body of a name that does not exist, and elsewhere shows its class and a null name; aliases are not followed in v1.
- **ADR 0048, the model statement** (docs/adr/0048-the-model-statement.md): `/v1/model` serves a statement kept in docs/model_statement.json (registered results with intervals, falsified hypotheses, known limitations, the served model and scope, the flag text of guidance item 24), held to docs/results.md and the model card by a test and loaded into `serving.model_statement`; daily figures are computed from the serving tables.
- **ADR 0049, the API's connection** (docs/adr/0049-api-connection-cache-and-rate-limit.md): `API_DATABASE_URL` (new in Section 17) is Neon's pooled URL for a role that reads `serving` only; one retry for a waking compute, then 503; psycopg's automatic prepared statements off; answers cached by data-as-of date, which is read from Neon at most once every 15 minutes; a rate limit per client address from the last `X-Forwarded-For` entry; `/health` never touches Neon.
- **ADR 0050, reason counts** (docs/adr/0050-reason-counts-through-the-cutoff.md): `/v1/reasons/summary` serves counts of labeled early stops by month, reason and sponsor class through the cutoff, loaded from the laptop; later early stops are counted, not labeled; no per-trial label is stored.
- **ADR 0051, display rows** (docs/adr/0051-display-titles-names-and-areas.md): brief titles, keyed sponsor ids, sponsor classes and area codes of the live trials, and the display names of sponsors that have one, come from API v2 only (one bulk pull, then the daily job), with their size measured and the Neon estimate updated.
- **ADR 0052, the Trial detail page** (docs/adr/0052-the-trial-detail-page.md): one layout for every trial: a score card (risk at 12 and 24 months, its date, the flag, five drivers per horizon) and one chart of every served point with the amendment markers on the same date axis, the span before the first point shaded and captioned that the risk line starts at go-live (ADR 0043). A trial without a score shows its reason in words and its code, no risk and no drivers, and keeps its earlier points on the chart, labeled as such. Registry ids link to the trial's ClinicalTrials.gov page; the drivers carry ADR 0033's note that a driver says what moved the model's score, not why a trial stops.
- **ADR 0053, Model health before Step 17** (docs/adr/0053-model-health-before-monitoring.md): the page shows the data-as-of date and its age (a warning past 3 days), the served model with its registered results and intervals, the falsified hypotheses and known limitations, today's flagged share and trials without a score; drift and graded performance are sections that say they arrive with Step 17.
- **ADR 0054, waking the API** (docs/adr/0054-waking-the-api.md): one client for every page retries connection errors, timeouts, 429, 502, 503 and 504 (Retry-After honored, at most about 3 minutes in all, 30 seconds per attempt) and says on the page why it waits; `/health` is called first in a session to tell the service's start from the database's wake; after the limit, a plain message and a "Try again" button, never a traceback; answers are cached for 15 minutes and failures never; no keep-alive workflow. Amended 2026-12-02: a keep-alive outside this repository opens the dashboard every 6 hours, after a visitor met Streamlit's sleep page and a wake of 3 to 4 minutes; each visit also wakes the API and Neon until they idle again, which the free plans absorb (an estimate in the ADR).
- **ADR 0055, flagged scores on the dashboard** (docs/adr/0055-flagged-scores-on-the-dashboard.md): a flagged score keeps its number, with the badge "Outside the validated range" and the API's note; rankings keep flagged trials in place with a flag column, the note in the caption and a "Hide flagged" switch that starts off; flagged timeline points have their own marker.
- **ADR 0056, dashboard tests** (docs/adr/0056-dashboard-tests-on-recorded-stubs.md): the stubs are recorded from the real API on the seeded test database (`tests/app/stubs.json`, regenerated by `pytest tests/app/test_stubs.py --record-stubs`), a Postgres test fails when the API's answers drift from them, and every page runs in AppTest against them through respx, including the waking, 503 and error cases.
- **ADR 0057, the descriptive pages** (docs/adr/0057-descriptive-pages.md): Why trials stop is descriptive: it calls only the reasons endpoint, shows no risk number and says the scores do not predict a reason (ADR 0028, H3 falsified). Landscape shows the API's statements that areas come from the current record and never feed a score, and that area totals can exceed the trial count.
- **ADR 0058, no transaction open while a job waits** (docs/adr/0058-no-transaction-open-while-a-job-waits.md): Neon ends a session idle inside a transaction after 5 minutes, so the daily job's connection runs in autocommit and every write sits in a short explicit transaction; the API pull, the conversion, the sponsor pass, the features, the scores and the drivers run with no transaction open; a failure is recorded on a fresh connection; retention exports and verifies with no transaction open and deletes in one short transaction that must return exactly the exported rows.
- **ADR 0059, display names by an allowlist** (docs/adr/0059-display-names-by-an-allowlist.md): replacing ADR 0044's display-name rule, a sponsor's name is shown only if it holds an organization word from the committed list in `live/organization_words.py`, or it is a single word, or its class is INDUSTRY, NIH, FED, OTHER_GOV or NETWORK and it leads at least 5 live trials; every other name is hidden. The decision is made when display rows are saved and again when a sponsor's trial leaves.
- **ADR 0060, a renewable lease** (docs/adr/0060-a-renewable-lease.md): a live job renews its lease (`monitoring.pipeline_runs.renewed_at`, migration 0006) at every stage and first in every write transaction; a running row is stale by its last renewal, not its start; a job finishes only if it still holds its lease, and a job that lost it stops without writing.
- **ADR 0061, database errors the API tells apart** (docs/adr/0061-database-errors-the-api-tells-apart.md): only connection failures and timeouts answer 503 "waking up"; an authentication, permission or missing-table error (any other database error) answers at once with a JSON 500 carrying the notice and is logged by its SQLSTATE, never its message; every unhandled error is a JSON 500 with the notice.
- **ADR 0062, local test hosts and explicit Neon migrations** (docs/adr/0062-local-test-hosts-and-explicit-neon-migrations.md): the test fixtures refuse any database host but localhost and 127.0.0.1 (CI's service is published there); Alembic refuses a DATABASE_URL naming another host; Neon is migrated with `uv run python -m trialpulse.live.migrate`, which asks for the direct URL, refuses a pooled one and never reads DATABASE_URL; NEON_DATABASE_URL is Neon's direct URL.
- **ADR 0063, the dashboard accepts only the API's answers** (docs/adr/0063-the-dashboard-accepts-only-the-apis-answers.md): a 200 or 404 whose body is not the API's JSON (with its notice) is never returned to a page or cached; it is waited out like the service starting, with its own message, within the same 3-minute budget.
- **ADR 0064, the API role's password and the timeline's first point** (docs/adr/0064-the-api-roles-password-and-the-timelines-first-point.md): `trialpulse.live.api_role` makes its own password (32 random bytes) and prints `API_DATABASE_URL` once, Neon's pooled host included; the timeline's caption says that the first point is the trial's score at the data cutoff (or its first live score, for a trial registered later), replacing "the risk line starts at go-live".
- **ADR 0065, the API's host** (docs/adr/0065-the-api-runs-on-renders-free-web-service.md): the API runs on Render's free web service, built from `Dockerfile.api`, not on Hugging Face Spaces (Section 13, Step 15), because Spaces block outbound connections to port 5432 and a Docker Space needs a paid plan. Render's X-Forwarded-For behaviour is measured on the deployed service, and `api.trusted_proxies` set from it, before the per-client rate limit of ADR 0049 is relied on. Measured 2026-11-10: behind Render's Cloudflare edge the last X-Forwarded-For hops change per request, so the rate limit's client key is `CF-Connecting-IP` (`api.client_ip_header`), which Cloudflare sets and refuses from a client; the X-Forwarded-For rule of ADR 0049 is the fallback when the header is absent.
- **ADR 0066, the content hash covers the submitted status** (docs/adr/0066-the-content-hash-covers-the-submitted-status.md): the canonical content hash reads the submitted status of ADR 0014 in the place of the registry's `overall_status` and `last_known_status`, which both stay in the canonical row, so a record the registry relabels UNKNOWN without a new version keeps its hash. Warehouse schema version 4 (with ADR 0067), rebuilt once under an old-against-new guard (`trialpulse.warehouse.compare`) that must find every other column of every table unchanged, with the cohort and feature outputs identical and no registered number moved.
- **ADR 0067, intervention types in the canonical schema** (docs/adr/0067-intervention-types-join-the-canonical-version-schema.md): the canonical row gains `intervention_types`, one type per distinct (name, type) pair on exact strings, sorted, empty when none: from the interventions config on the dataset path and from `armsInterventionsModule.interventions` on API v2, validated against the registry's 11 types and covered by the content hash. The design features still read the config (ADR 0020); no Alembic migration, since no Postgres table holds canonical rows (ADR 0037).
- **ADR 0068, VACUUM FULL after a full run** (docs/adr/0068-vacuum-full-after-a-full-run.md): after a full run has published, the daily job runs VACUUM FULL on `serving.trial_scores_latest` and `live.sponsor_file`, renewing its lease before each, in autocommit with a 60-second lock timeout; a run that is not full, or that lost its lease, compacts nothing.
- **ADR 0069, versions kept six months on Neon** (docs/adr/0069-versions-kept-six-months-on-neon.md): replacing ADR 0045's 12 months for `live.study_versions` only, the retention command exports, verifies and then deletes versions older than 6 months (`live.version_retention_months`), keeping each trial's newest row and every row the sponsor pass has not consumed; it runs by hand on the laptop at the start of every month and on the 600 MB alert. Score history keeps 12 months.
- **ADR 0070, display rows of served trials only** (docs/adr/0070-display-rows-of-served-trials-only.md): replacing ADR 0051's live trials, only served trials (scored, or listed as not scored) keep a row in `serving.trial_display`, and only sponsors that lead one keep a name; the daily job prunes the others after publication, the bulk command keeps served trials only, and ADR 0059's count of trials led counts served trials.
- **ADR 0071, the census bounds registry changes** (docs/adr/0071-the-census-bounds-registry-changes.md): the census of ADR 0042 fails when registry changes in one column pass 2% of the unchanged trials and 100 trials, and when a raw value is missing, a differing trial is missing on the second read, or the pull repeats an id or returns an unreadable record.
- **ADR 0072, a keep-alive for held Neon connections** (docs/adr/0072-a-keep-alive-for-held-neon-connections.md): refining ADR 0058, every span in which a command holds a Neon connection while it computes, pulls or waits runs inside a keep-alive whose background thread sends SELECT 1 on that connection every `live.keepalive_seconds` (60); it is entered only with no transaction open and never pings inside one, a failed ping is raised when the span ends, and a ping never renews the lease. The ADR lists every wrapped span by command and stage.
- **ADR 0073, the gap release read under the pinned rules** (docs/adr/0073-the-gap-release-read-under-the-pinned-rules.md): amending ADR 0067 and refining ADR 0041, the adapter of the gap release drops its unread new columns and the merge flag (merged registrations kept and counted) and sets its retyped columns to NULL as pinned; a version that failed review keeps the pinned rule, dated at its reset notice, on pinned and gap rows alike (a known limitation, measured in the ADR and stated in the data card; the registered results do not change and Step 17's retrain revisits it); and an intervention without a name is left out on both paths (`distinct_intervention_types` and its SQL twin), as the pinned config never held one.
- **ADR 0074, the rebootstrap from pinned and gap rows** (docs/adr/0074-the-rebootstrap-from-pinned-and-gap-rows.md): the live state may be rebootstrapped at a seed date after the cutoff from the pinned warehouse's versions plus the gap store's versions posted by the seed (every gap version after every pinned version of its trial), in a combined warehouse under data/gap/combined/; Step 13's code on the combined rows writes reference files under data/gap/reference/ with their SHA-256 values; the rebootstrap keeps `labeled_through` at the pinned cutoff; a reference check at the seed (the day-0 check's code against the reference files) must be equal on every trial and column and on the content hash. The seed is the latest day, 1 to 7 days before the release, for which the API pull holds no record the release lacks. The undo is the bootstrap at the pinned cutoff, then the day-0 check.
- **ADR 0075, sponsor renames in the overlap check** (docs/adr/0075-the-overlap-check-counts-sponsor-renames-by-cause.md): amending item 4 of the gap read, a sponsor difference on a version both releases hold is a registry rename made without a new version when the two raw names differ; the check passes only if every sponsor difference is such a rename (0 unexplained), renamed trials are at most 2% of the release's trials, and agreement on every other feature column is at least 99.9% with 0 bugs. Pinned rows keep their names; the renamed trials with gap rows are counted only. Amended 2026-11-08: a sponsor class change under the same raw name is a registry change made without a new version, the census's cause "the class changed under the same name" (ADR 0042), counted apart from the renames; the share bound counts both; pinned rows keep their class, and the release's rows pass the personal-title check (ADRs 0012 and 0022) and the display allowlist (ADR 0059) like every other row.
- **ADR 0076, drift** (docs/adr/0076-drift-in-the-weekly-full-run.md): a drift step ends every full run after publication has committed; it never fails the run (a failure is recorded and opens a "Drift step failed" issue). Evidently's PSI test (threshold 0.1) on 52 features (not the derived sponsor rate, nor the count of open trials, one number per date) and both risks against `config/drift_reference.json`, an aggregate made on the laptop (ADR 0040) of the trials served at the seed date 2026-11-03 (amended 2026-11-16; the training-rows comparison is a one-off measurement in the ADR, 17 of 53 features); point masses of continuous columns kept exactly; a numeric column with more than 20 values is compared by its position in the reference distribution (its CDF), since Evidently bins such a column by width and missed shifts in long-tailed features (amended 2026-11-17, option C); rows in `monitoring.drift`, the HTML as an artifact; Evidently in a `drift` dependency group that conflicts with the dashboard's.
- **ADR 0077, grading** (docs/adr/0077-monthly-grading-workflow.md): `grade.yml`, monthly, grades the score files against `live.outcome_events` into `monitoring.graded_predictions` (source 'live') with the harness's metrics, matured or partial-horizon; it reads no dataset; `fail_on_purpose` proves the failure issue.
- **ADR 0078, the replay** (docs/adr/0078-the-replay-scores-with-a-model-of-its-own-origin.md): replacing the served champion for the replay, an M4 fitted as of 2023-01-01 like a walk-forward origin (logged to MLflow as a replay model, never registered) scores every Friday from 2023-01-06 to 2024-06-28 with Step 13's `score()`, without drivers, in resumable quarterly chunks; outcomes from the final cohort; labeled replay everywhere, never a registered result.
- **ADR 0079, replay and live grades** (docs/adr/0079-replay-and-live-grades-in-one-table.md): `monitoring.graded_predictions` gains `source` ('live' or 'replay') in its key (migration 0007); the API reads grades, drift and promotions through read-only views in `serving`.
- **ADR 0080, retrain and gate** (docs/adr/0080-retrain-on-the-laptop-and-a-gate-that-waits.md): the laptop retrain reads pinned, gap and exported live rows (ADR 0073's failed-review rule kept); the gate reads the 12-month slope only; no promotion before a window of matured outcomes after the champion's training cutoff (about November 2027), each run logging "not promoted" with its reason; the comparison is tested on synthetic data and switches on by itself.
- **ADR 0081, alerts** (docs/adr/0081-alerts-as-github-issues.md): one GitHub issue per alert kind (watermark lag over 3 days, quarantine over 1% of a run's records, drift on over 20% of features, matured AUC below the registered lower bound), thresholds in config/project.yaml (`alerts`). Amended 2026-11-17: the drift alert also fires when one of the 5 most important features drifts (`alerts.drift_top_features`, the top 5 of the 12-month mean importance in docs/explanations.md, held to it by a test); `sponsor_stop_rate` is watched through its three inputs. Amended again 2026-11-17: an alert's issue gets a comment only when its state (raised, cleared, raised again) or the key of its details changes, never twice for the same state (`monitor.alert_issues`, a hidden state marker in the bot's own comments).
- **ADR 0082, Step 17's verify commands** (docs/adr/0082-step-17-verify-commands.md): the Step 17 verify commands are `trialpulse.monitor.replay grade --target local`, `trialpulse.monitor.drift reference`, `trialpulse.monitor.retrain --target local --from-5a`, `pytest tests/monitor`, `gh workflow run grade.yml -f fail_on_purpose=true` and `gh run list --workflow grade.yml --limit 1`; there is no `live.replay` module and no `retrain.yml` (the retrain is the laptop's quarterly task, ADRs 0040 and 0080).
- **ADR 0083, DeepHit skipped** (docs/adr/0083-deephit-is-skipped.md): Stretch item 1 (DeepHit, pycox) is not built: it adds PyTorch and a long training job, a gain over the discrete-time LightGBM on these tabular features is unlikely, and any comparison would use the development origins only, since the locked test is spent. Stretch item 2 is next.
- **ADR 0084, the per-trial risk memo** (docs/adr/0084-the-per-trial-risk-memo.md): Stretch item 2 is built as docs/memo_plan.md recommends: a separate `memo.yml` after each successful daily run; the top 100 unflagged trials by 12-month risk plus trials whose risk moved by 0.05, regenerated only on a changed payload hash, at most 100 calls a run; Groq `openai/gpt-oss-120b`, `GROQ_API_KEY` read by `memo.yml` only; a payload of stored values only (no title, sponsor name or free text); a deterministic fabrication check (numbers and ISO dates from the payload only, no number words, no multiplier or ratio words, no other registry id, no names, no Section 2 banned language), a failed memo never stored and a run over 20% rejections opening an issue; `serving.trial_memos` and `monitoring.memo_runs`; a labeled section on Trial detail served by the risk endpoint. "elevated early-stop risk" is required for the top 100 only; a trial chosen for a move states its risk and direction and never calls a fallen risk elevated. No memo is public until `api.memo_public` (off) is turned on after Aakrisht's review of the first 20. Amended 2026-11-18 (memo_v2, after the failed review): paragraphs 1 (risks, date, why chosen) and 3 (record changes newest first with their exact kinds, then field changes, or the plain statement that before and after values are held only from go-live, 2026-11-08) are a template; the model writes only paragraph 2, one sentence per 12-month driver in order, from a committed table of plain-English labels and display values for the 54 served features; the check holds each sentence to its driver's label and direction, its numbers to that driver's display value, and the other paragraphs to the template; Unicode hyphens, dashes, minus signs and special spaces are normalized before the check, and the stored memo is the checked text. Amended again 2026-11-18 (memo_v3, after an audit of the memo_v2 memos): the first posting is kept apart and counted nowhere (ADR 0043 as amended); paragraph 3 counts "changes to fields the model reads", gives each change date its own sentence, states the last status verification apart, names the dates code exactly only where two held versions show which field moved, and names a change since go-live without an earlier held version as such; the label table is rewritten (singular labels, a moved date named by the date, the enrollment count with its type); sentence i must hold driver i's display value word for word, no other level of its feature, no other feature's label and, besides its label, value and effect, only connective words. With that rule the model's freedom of wording is nearly nil; whether a model keeps paragraph 2 or a template replaces it is decided after the review of the memo_v3 memos.
- **ADR 0085, the memo is built by a template** (docs/adr/0085-the-memo-is-built-by-a-template.md): replacing ADR 0084's model, every paragraph of the memo comes from the template (memo_v4); paragraph 2 is one sentence per 12-month driver, "The <label> is <value>, which raises (or lowers) the risk.", and a trial chosen for a move is told that the drivers explain the score's level, not its change. This deviates from Stretch item 2's "written by an LLM": over memo_v1 to memo_v3 and their three audits the model related true facts wrongly, which a number check cannot catch, and was narrowed until its output equaled the template, so it was removed. The fabrication check runs on every memo as a test of the template (a failure is not stored and is a template bug; the 20% issue stays); Groq leaves the memo path (no `GROQ_API_KEY` in any workflow, the repository secret deleted after the push, the prompts gone; Step 6's labeler keeps it in .env); the stored model is "template"; one run covers every chosen trial (`memo.cap_per_run` 2,000). Labels hold no comma; the sponsor counts say what each counts; a missing age limit is "no upper limit" or "no lower limit"; the landmark is "stage k of 6", never in months. Amended 2026-11-19 (memo_v5): the daily job stores the sponsor rate's inputs with every score (migration 0010: `sponsor_has_record`, `sponsor_other_ended`, `sponsor_class_rate`, `sponsor_rate_class` on `serving.trial_scores_latest`), and the memo shows exactly one form, "<rate>, from <N> other ended trials of the sponsor, smoothed toward the <class> class rate of <class rate>" or "<class rate>, the <class> class rate, as the sponsor has no track record" (a trial whose row lacks them waits); the stage reads "stage k (stages run 0 to 6, ...)", the current suspension "the state of the trial"; the dates group has one name everywhere and the status group is "recruitment status" (memo and API); the review command never overwrites a file; `api.memo_public` is turned on only if the audit of the regenerated memos confirms no high or medium finding. Amended again 2026-11-21 (memo_v6): the rate sentence carries the ended count's qualifier ("from <N> other ended trials listed under the sponsor, trials first posted under another sponsor included, smoothed toward <class rate>, the class rate for <its sponsors>"), code 32 is "interventions or phase named in the title" (memo and API), and a change without an earlier held version says "no earlier version of this trial is held, so there is nothing to compare it with". `api.memo_public` is on since 2026-11-21 (the memo_v6 audit confirmed 0 high and 0 medium findings).
- **ADR 0086, the history rewrite of 2026-11-30** (docs/adr/0086-the-history-rewrite-of-2026-11-30.md): the history of main was rewritten to remove commit metadata that credited an AI coding assistant (each commit keeps its tree, dates and the rest of its message), and prereg-v1 was re-created on the new registration commit with its tagger, date and message, against ADR 0004's rule that the tag never moves. The original history and tag object stay public as the tags `archive/pre-rewrite` and `archive/prereg-v1-original`; `config/commit_map.tsv` maps every old ID to its new one, and `trialpulse.commits` reads it for the tools that check recorded commits. Documents cite a commit made before the rewrite as `old` (now `new`). The registration and the record of the locked run keep their text as committed.
- **ADR 0087, a neutral charter, a split progress log and no personal notes** (docs/adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md): Sections 3 and 4 are rewritten in place as a neutral development process and step review, and Section 1 loses its paragraph on a portfolio project; the working rules of the development sessions are kept outside the repository. Interview notes and resume bullets are no longer asked for (Sections 3 and 16, Steps 1 and 18), and the three files of personal notes leave the repository. docs/progress.md keeps the current state and an index, and the step-by-step log is in docs/progress/, one file per roadmap step. Seven accepted ADRs are reworded for authorship only, with no decision changed. The optional spot check of ADR 0011 stays undone on purpose, and the feasibility report says so.
