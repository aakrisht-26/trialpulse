# Progress log: Step 18, documentation and polish

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Step 18 (README only)

Date: 2026-11-01. Status: **written in the cloud session on branch `readme-cloud`; waiting for review.** Aakrisht approved only the README part of Step 18; the live links, the demo GIF, the CHANGELOG and the fresh-clone quickstart check on Windows wait for the deployments.

**What was built.**
- `README.md` (under 160 lines; corrected in review on `readme-fixes`: H1 at both horizons, H2 in the limitations, the registration's disclosure of exposures, a rounded headline table, a stack line), with:
  - the purpose, users and research-demo notice;
  - the champion's registered results with their 95% intervals, copied from `docs/results.md`, and H1, H3 and H4 stated as falsified;
  - one paragraph each on point-in-time reconstruction, landmarks and competing risks, the locked test and the live loop;
  - a Mermaid architecture diagram;
  - a plain status table with no live link;
  - a Windows PowerShell quickstart that says which commands need the gated dataset and how to get access;
  - limitations, license, the ADR 0008 attribution and the dataset citation.
- `tests/test_readme.py` (13 tests):
  - every decimal and every number with a thousands separator outside code blocks is a number of `docs/results.md` or the model card, matched whole, as `tests/test_cards.py` checks the cards;
  - the headline values equal the registered rows;
  - H1, H3 and H4 are stated as falsified;
  - the linked files exist;
  - the notice, attribution and citation are present;
  - no em or en dash, no "will fail", no listed hype word, and no deployment URL.

**Decisions made without asking.** The README lists the quickstart's data commands up to the M0 run on the development origins and leaves later steps to this file. Cohort counts are left out of the README because they are in the data card, not in the two documents the number test reads. The Mermaid diagram is not rendered in this session, so its look is checked on GitHub.

**Verify (PowerShell).**

```powershell
git fetch origin
git checkout main
git pull
uv run pytest tests/test_readme.py -q
```

Then open README.md on GitHub and check that the diagram renders.

## Overnight run of 2026-11-17 (Step 18, unattended)

Aakrisht asleep, on the Wi-Fi that blocks Neon: nothing in this run touched Neon. No change to production behaviour (src/trialpulse live, api, scoring, monitor, app/ and the workflows untouched).

### Item 5: the README quickstart from a fresh clone (2026-11-17, 04:58 to 05:08 India time)

Cloned from GitHub (main at `d9dd603` (now `c68eb7a`)) into `E:\tp-fresh` and followed the quickstart literally in PowerShell (`data/logs/fresh_clone_20261117.log`):

| Command | Result |
| --- | --- |
| `git clone https://github.com/aakrisht-26/trialpulse.git` | exit 0 |
| `cd trialpulse` | `E:\tp-fresh\trialpulse` |
| `uv sync` | exit 0 in 44 s (a new `.venv`, packages from uv's cache) |
| `Copy-Item .env.example .env` | done |
| `notepad .env` | by script, since the run was unattended: `DATABASE_URL` set to the local address `.env.example` gives in its comment; nothing else |
| `docker compose up -d` | exit 0: the project's container (`trialpulse-postgres-1`) was already running |
| `uv run alembic upgrade head` | exit 0 in 10 s |
| `uv run pytest -q -m "slow or not slow"` | exit 0 in 577 s: **1,695 passed, 15 skipped** (the tests that need the gated data, the LLM sample or Evidently skip and say why) |

The quickstart worked on the first pass, so the README needed no fix. Not run: the gated-dataset block (it needs Aakrisht's Hugging Face token and accepted terms) and the local API and dashboard block. **Not deleted:** the harness refuses to remove a top-level folder of the drive (`E:\tp-fresh`, the clone and its environment only); Aakrisht removes it with `Remove-Item -Recurse -Force E:\tp-fresh`.

### Item 13: security and hygiene audit (2026-11-17; report only, nothing that runs in production changed)

| Finding | Evidence | Recommendation |
| --- | --- | --- |
| **No secret in the git history.** Patterns searched over every commit of every branch: Hugging Face tokens, GitHub tokens, Groq keys, AWS key ids, private key blocks, credentialed Postgres URLs, MLflow passwords and sponsor-key assignments | 0 commits for every token and key pattern. Two commits match a Neon host pattern (`1904b45` (now `cf82ede`), `6dbbd4d` (now `61dffca`)): both are invented test hosts (`ep-quiet-lake-...`, `ep-cool-name-...`). Every credentialed Postgres URL in the history names `127.0.0.1`, `localhost`, `host.docker.internal`, a placeholder or an invented `ep-x`, `ep-example` or `ep-cool-name` host | None. The scan is repeatable with `git log --all -G<pattern>`; keep test hosts visibly invented |
| **Workflow permissions are least privilege.** | `ci.yml`, `daily.yml`, `grade.yml`, `timing.yml` set `contents: read` at the top; `issues: write` appears only on the three jobs that open issues (`daily.yml`'s alerts, drift and notify; `grade.yml`'s notify) | None |
| **Every action is pinned to a commit SHA.** | `actions/checkout@3d3c42e5...` (v7.0.1), `astral-sh/setup-uv@c18668ad...` (v10.2.0), `actions/upload-artifact@cf430e03...` (v7.0.2); `persist-credentials: false` on all four checkouts | Keep the SHA and its version comment in step when updating |
| **Known vulnerabilities in the locked dependencies** (`uvx pip-audit` on `uv export --frozen`, main groups and the drift group; no dependency added) | Main: 75 advisories in 7 of 128 packages: pillow 12.3.0 (42, fixed in 13.0.0), filelock 4.0.1 (14, fixed in 4.2.1), virtualenv 21.10.0 (11, fixed in 21.14.9), pyasn1 0.6.4 (4, fixed in 0.6.5), certifi 2026.7.22 (2, fixed in 2026.10.18), gitpython 3.2.0 (1, fixed in 3.2.1), opentelemetry-api 1.45.1 (1, fixed in 1.45.2). Drift group: certifi and filelock as above (16 in 2 of 81). Reports in `data/logs/pip_audit_*_20261117.json` | One commit that upgrades these with `uv lock --upgrade-package` for each, then the full suite and CI before main. The production paths: certifi (TLS roots, every HTTPS call) and pillow (the dashboard's images) first; filelock, virtualenv, gitpython and pyasn1 are tooling and MLflow dependencies. Not done tonight: it changes what production runs |
| **.gitignore covers the sensitive paths.** | `git check-ignore`: `.env`, `data/`, `.streamlit/secrets.toml` and `.venv-drift/` are ignored, with `*.parquet`, `*.duckdb` and `mlruns/` | None |
| **No dataset-derived row file is tracked.** | Tracked data-like files: `labels/gold_labels.csv` (400 rows of trial id, text SHA-256, split and label: no text, as Section 11 asks), `docs/feasibility_manual_check.csv` (10 rows of id, result, notes) and `config/drift_reference.json` (shares and bin edges only, ADR 0040) | None |

### Items 1 to 4 and 6 to 12

| Item | Done | Evidence |
| --- | --- | --- |
| 1. Realistic drift magnitudes | ADR 0076 amended with a table: `enrollment_count` times 1.2 flags (PSI 0.1683), `n_versions` plus 1 flags (2.5207), `planned_duration_months` plus 3 flags (0.2526), each risk times 1.2 does not (0.0219 and 0.0247); all four at once flag 3 of 52 features, under the alert's 20% | `50ae421` (now `3ba00cb`) |
| 2. The "Next step" line | Kept current through the run; Step 17 approved in the status table | `4f858f3` (now `6c68865`) and after |
| 3. README | `readme-cloud` had been merged in PR #8 (and its fixes in PR #9) and deleted on GitHub, so nothing was left to merge. Brought up to date: the live loop since 2026-11-08, a monitoring and gate paragraph, the architecture diagram with grading and the laptop's retrain and backup, the Step 17 row, the false limitation "Not live yet" replaced by two current ones, and the demo GIF. The README tests pass | `5506427` (now `549d1f7`), `c969014` (now `4b1db12`) |
| 4. CHANGELOG.md | One entry per step with its date, from the status table and the ADRs | `9c281a3` (now `43233fe`) |
| 6. Demo GIF | `docs/figures/demo.gif`, 9 frames, 283 KB, recorded by `scripts/demo_gif.py` from the local dashboard on the live API: Overview, Pfizer's Portfolio, NCT06447662's risk, drivers and timeline, Model health; each page checked for the notice and for personal titles (none). The frames show the API's data as 4 days old on 2026-11-17 (data date 2026-11-13: GitHub had not started the scheduled runs of 2026-11-16 by then) | `c969014` (now `4b1db12`) |
| 7. Links | `scripts/check_links.py`: 71 relative links and anchors in 107 documents, 0 broken; the 45 external links all answered when asked by hand (HEAD, then GET); `tests/test_links.py` (3 tests, offline) | `2bd45d2` (now `fd519ae`) |
| 8. ADRs | Every ADR file has a status. ADR 0001 (accepted) was missing from SPEC.md's Amendments and is listed now. **Still Proposed: ADR 0027** (the recalibration of M4), whose measurement failed its rule (ADR 0032 records that nothing was adopted); its status is Aakrisht's to change | `6224507` (now `8e1e39f`) |
| 9. Resume bullets | `docs/resume_bullets.md`, 5 bullets, every number on the source line its comment cites (checked by grep) | `6b04441` (now `d8497f6`) |
| 10. Cards | Model card: a section "The live system: monitoring, not registered results" (the served `trialpulse-m4/1`, grading, the replay, drift and its sensitivity, the gate) and two limitations (failed-review versions, versions the live feed never sees). Data card: the live API v2 feed since 2026-11-08 and item 10, what it hides (parity 5b). The registered numbers unchanged; `tests/test_cards.py` reads the monitoring numbers from ADRs 0076, 0078 and 0041, which now record them | `609b73e` (now `13b7b9f`), `3db5a9d` (now `dcff5c7`) |
| 11. Interview guide | `docs/interview_guide.md`: a 2-minute pitch, a 10-minute walkthrough, 25 questions, a numbers sheet with each number's source line (checked by grep) | `50601bf` (now `69af7c5`) |
| 12. Coverage | Line coverage over the full suite (pytest-cov): **87.47% before** (15,163 of 17,146 lines, 1,710 tests), **87.73% after** (15,212, 1,715 tests). New tests for production paths: `monitor/alerts.py` 63.1% to 95.4% (the daily job's read of the monitoring tables and the alert kinds it writes, a newer replay grade never read as live), `live/registry.py` 60.0% to 83.8% (the command that fetches the champion), `monitor/retrain.py` 32.3% to 38.6% (the window comparison's glue). The 15 lowest before: `nlp/labeling_app.py` 0.0, `monitor/replay.py` 26.1, `monitor/retrain.py` 32.3, `live/reasons.py` 40.0, `gap/parity.py` 45.8, `feasibility/spike.py` 46.0, `scoring/champion.py` 47.5, `scoring/checks.py` 50.5, `live/parity_5a.py` 51.8, `gap/rebootstrap.py` 52.4, `scoring/score.py` 57.4, `live/dayzero.py` 59.2, `live/statement.py` 60.0, `live/registry.py` 60.0, `monitor/alerts.py` 63.1. The rest are laptop jobs over the gated data or Neon (fits, parity layers, the spike, Step 13's checks, one-time loads), covered by their recorded runs, and the Streamlit labeling tool. No bug found; one fragility noted: `retrain.window_comparison` writes its grades into a folder that only the fit creates (true in production, so not a bug) | `5ae3c07` (now `3e44663`) |

## Aakrisht's decisions of 2026-11-17 (Step 18)

Verified by Aakrisht before this run: ruff and mypy clean, `pytest -q` 1,457 passed in 246 s, the 70 targeted tests pass, CI green on `4e20314` (now `50c2729`), the last 3 daily runs succeeded, the fresh clone deleted. No Neon in this run (Wi-Fi).

**The 109 documents.** `scripts/check_links.py` reads README.md, SPEC.md, CHANGELOG.md and every `.md` under docs/. All 109 are tracked by git; no untracked local file is read. The overnight report's 107 was the count at `2bd45d2` (now `fd519ae`) (item 7, when the checker was written); items 9 and 11 then added `docs/resume_bullets.md` and `docs/interview_guide.md`, and the report repeated the old number.

| Item | Result | Commit |
| --- | --- | --- |
| 1. Drift alert on the top features | `alerts.drift_top_features` in config/project.yaml (enrollment_count, sponsor_stop_rate, planned_duration_months, landmark_index, sponsor_class); `monitor.alerts.check` raises `drift` when one of them drifted, at any share, and names it in the log; `sponsor_stop_rate`, which has no drift row, counts through its three inputs. 6 new tests (the table's top 5 against the config, every top feature watched by a reference column, both rules, the inputs of the sponsor rate, the drifted columns read from `monitoring.drift`). ADR 0081 amended and SPEC.md's line updated. ADR 0076's realistic cases through the alert logic, on the 88,759 trials served on 2026-11-09: **drift alert** for `enrollment_count` x1.2, `planned_duration_months` +3 and all four at once (the top rule; the share rule alone fires on none); **no alert** for `n_versions` +1 (not a top feature) and for either risk x1.2 (not features) | `cc5e39e` (now `67e7aa2`), `fdc8222` (now `42207ad`), `4335ca7` (now `a68c3d1`) |
| 2. Dependency upgrades | pillow 12.3.0 to 13.0.0, filelock 4.0.1 to 4.2.11, virtualenv 21.10.0 to 21.15.7, pyasn1 0.6.4 to 0.6.5, certifi 2026.7.22 to 2026.10.23, gitpython 3.2.0 to 3.2.1, opentelemetry-api 1.45.1 to 1.45.2 (with opentelemetry-sdk 1.45.2 and semantic conventions 0.66b2), by `uv lock --upgrade-package`, one lock for every group. Streamlit 1.64 requires pillow below 13, so streamlit moved to 1.67.0 (app/requirements.txt follows), toml and httptools left streamlit's tree (uvicorn still brings httptools to the API image). Changelogs: pillow 13's breaking changes (Python 3.10 dropped, I-mode PNG, fromarray's mode, removed private and long-deprecated names) touch nothing here (matplotlib writes RGBA PNGs; our scripts open, resize, quantize and save GIFs); streamlit 1.65 to 1.67 broke one test, since AppTest now reads a single query parameter as a str (streamlit PR 17191), so its assertion takes that shape; its new agent API and MCP endpoint are off unless `server.enableAgentApi` is set, which .streamlit/config.toml does not. The API image changes in opentelemetry-api only; built and run locally against local Postgres: `/health` 200, `/docs` 200 (12 paths), a scored trial's risk 200 with `trialpulse-m4/1` and drivers. pip-audit again: **no known vulnerabilities** in the main groups (126 packages) or the drift group (82). Drift environment: 17 passed. No registered figure regenerated | `8f61666` (now `c569f8c`) |
| 3. ADR 0027 | Status: Rejected 2026-11-17 by Aakrisht (the measurement failed its own rule; ADR 0032 took over), the original status kept below it. It was never listed in SPEC.md's Amendments, so that list is unchanged | `f556c74` (now `df0788d`) |
| 4. Resume bullets | Aakrisht's 5 bullets verbatim, the dashboard note at the top, each followed by a comment citing its source lines. Rounding checked: 4,444,542 to 4.4M holds; **604,583 to 604K does not round that way** (it rounds to 605K; 604K cuts it to its thousands); 0.730 and 0.723 to 0.72 to 0.73, 3.23 and 3.06 to 3.1 to 3.2x, 88,667 to about 89,000, 0.7506 to 0.75, 0.842 and 0.769 to 0.84 and 0.77 all hold | `3d5d672` (now `ac4e771`) |
| 5. Next step line | Fixed (the line above) | `ad6f70e` (now `a6a32ce`) and this commit |

**On main:** once this commit is on main, the next nightly daily run (cron 21:30 UTC on 2026-11-17) is the first on the new dependencies; Aakrisht checks it on 2026-11-18. The commit, CI run and Render deployment are in his report of this run.

## The run of 2026-11-17, afternoon (Step 18)

Verified by Aakrisht before this run: ruff and mypy clean, `pytest -q` 1,463 passed, the alert, app and README tests 112 passed, the drift environment 17 passed, `check_links` 0 broken, `check_dashboard` 7 of 7 on the deployed app, pip-audit no known vulnerabilities, CI green on `26314e4` (now `fb90795`). No Neon (Wi-Fi).

| Item | Result | Commit |
| --- | --- | --- |
| 1. Resume fix | The first bullet reads "about 605K trials" (604,583 rounded to the nearest thousand), its comment updated. Full suite on that tree 1,721 passed, 3 skipped, 674 s; pushed | `075eb09` (now `a2f21f9`) |
| 2. DeepHit skipped | Stretch item 1 is not built (decided by Aakrisht 2026-11-17): it adds PyTorch and a long training job, a gain over the discrete-time LightGBM on these tabular features is unlikely, and any comparison would be on the development origins only, since the locked test is spent. ADR 0083, listed in SPEC.md's Amendments | this commit |
| 3. Alert issues | An alert's issue gets a comment only when its state changes (raised, cleared, raised again) or the key of its details changes, never twice for the same state. `monitor.alerts` writes `alert_states` (every kind, raised or not, with a key that leaves out daily noise: the stale data date, the drift rules and top features, the graded prediction date, no key for a quarantine); `monitor.alert_issues` (standard library and the GitHub CLI only) reads the last state from a hidden marker in the bot's own issue or comments and writes only on a change; the alerts job runs whenever the alerts step answered, so a clear is recorded, and an unreadable step changes nothing. 22 new tests (19 for the helper: the decision table, a many-run simulation on an in-memory GitHub where a lasting alert is one issue and no comment, separate kinds, closed issues, issues from before the change, foreign markers, unreadable states, a standard-library-only import; 2 for the keys; 1 for the workflow), the command test extended to the new output, and the install test allowing that one command. ADR 0081 amended | `cc2e02a` (now `0c19d97`), `a7eedfd` (now `d746cf7`), `3649da4` (now `fcd4dd7`) |
| 4. The crons | `daily.yml` at 21:43 and 00:47 UTC (was 21:30 and 00:30), same order and the same second-cron rule. The backup waits out 21:43 to 00:47 UTC, the retrain 21:43 to 08:00 UTC; a new test holds both scripts to the crons. ADR 0045 amended; SPEC.md Section 12 and its ADR 0045 line, docs/deploy.md Parts 4 and 5 updated. No retention reminder names a time (none was built, line 3034). Records of earlier days that name 21:30 are left as written. **The effect is measured over the next two weeks**: the start times of the scheduled runs from 2026-11-18 to 2026-12-01 against the 3.6 to 7.1 hours of delay seen at :30 (`gh run list --workflow daily.yml --event schedule --json createdAt,startedAt`) | `51a0ac6` (now `5394162`), `7077708` (now `93adbe2`) |
| 5. API latency | `scripts/api_latency.py` (by hand, never in tests): 50 different scored trials of one portfolio, one request every 1.2 s after a warm-up, from one client machine: **p50 250 ms, p95 305 ms, maximum 837 ms**, minimum 240 ms, 50 of 50 answered 200 scored. Cold start not observed: after 16 minutes without requests 1,763 ms (a redeploy at 09:44:37 UTC had left the instance about 13 minutes idle), and after 17 minutes with nothing deployed 1,328 ms; the instance had not spun down. Recorded in ADR 0065 and the README's Status table | `34f4106` (now `80baa7f`), `f2175c0` (now `bfbaf96`) |
| 6. Risk memo plan | `docs/memo_plan.md`: nine numbered decisions, each with options and a recommendation (a separate `memo.yml`; the top 100 unflagged plus movers of 0.05, regenerated on a payload hash of the values as shown; Groq `openai/gpt-oss-120b` at about 1,800 tokens a memo, about 110 a day under the free 200,000; stored values only; a deterministic number, date and language check; the latest memo only, about 1 MB; a collapsed, labeled section on Trial detail; offline tests with fabricated memos; 3 to 4 sessions). No code | `f73d171` (now `abb705f`) |

## The README at a glance, and how this compares (2026-11-22, docs only)

Aakrisht's request of 2026-11-22: a recruiter understands the project in 30 seconds and an interviewer in 5 minutes. No change to src/, app/, workflows, Neon or production behaviour.

- **README:** a top that comes first: badges (CI, the Python version read from pyproject.toml, MIT, the live dashboard, the live API docs), one sentence on the problem and its users, the headline results copied from docs/results.md with their intervals, the live links and the demo GIF, and "What makes this different" (six one-line bullets, each linked to its ADR or document). The rest is kept, the memo paragraph moved under "What it does", a short "How this compares" section added, and the Status row says 8 of 8 dashboard pages.
- **docs/related_work.md:** four peer-reviewed, open-access studies of trial termination from ClinicalTrials.gov, each read in full text: Elkin and Zhu 2021 (Scientific Reports), Elkin and Zhu 2021 (PLoS ONE, COVID-19), Geletta, Follett and Laugerman 2019 (BMC Medical Informatics and Decision Making) and Qi, Yang, Zou and Hu 2024 (Quantitative Biology), with data, setup, metric and result quoted as reported and the key difference from TrialPulse. It states that the numbers are not comparable and claims to beat none of them. Left out: Kavalci and Hartshorn 2023 (its full text answered automated reads with a bot check or a login, so its numbers could not be checked) and arXiv 2411.17595 (it predicts trial success, not termination).
- **Links:** 0 broken relative links or anchors; of the external links, the Qi et al. DOI is shown as text, since the publisher answers automated checks with 403 (its open full text on PMC is linked), and the web.archive.org query of docs/fallback_options.md answers in about 44 s, past the checker's 30 s timeout (200 when asked by hand).
