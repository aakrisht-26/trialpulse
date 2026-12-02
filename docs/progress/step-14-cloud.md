# Progress log: Step 14, the decisions and the cloud build

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Review of Steps 14 to 16, and its fixes (2026-11-01, branch `step-14-16-fixes`)

Status: **the fixes Aakrisht ordered are built, tested and merged; finding 2 (where the API runs) is his decision, researched below with no code; finding 6 (the daily workflow firing before go-live) he handles himself.** Evidence is from the cloud session's shell on Linux with Postgres 16; it is not a claim about the laptop.

### The review

An independent review of PRs aakrisht-26/trialpulse#3 to aakrisht-26/trialpulse#7, made in a cloud session with no `data/`, no laptop and no Neon. Its baseline reproduced the recorded count (1,291 passed, 11 skipped). Every claim below was checked against the code, by experiments on a local Postgres 16 and by 14 deliberate faults in a scratch copy outside the repository. Platform facts were read on each platform's own pages on 2026-11-01.

| # | Severity | Finding | Evidence |
| --- | --- | --- | --- |
| 1 | Critical | On Neon, every full daily run and the first catch-up run would fail | Neon ends a session idle inside a transaction after 5 minutes (`idle_in_transaction_session_timeout = 300000` on its compatibility page). The job held a transaction open through the pull, the conversion and the drivers (14 to 23 minutes on a runner, Part 5 below). With the limit scaled to 2 seconds, two runs in a row failed at publication, stayed `running`, wrote no data date or score file, and stayed full runs |
| 2 | Critical | The API cannot run on Hugging Face Spaces as planned | Spaces allow outbound requests on ports 80, 443 and 8080 only ("any requests going to other ports will be blocked"); Neon listens on 5432. Docker Spaces now need a paid plan (PRO) to create |
| 3 | High | ADR 0044's rule showed some people's names | Initials, surname first, other degrees, four or more words and person names under public or industry classes were all shown; 31 distinct person-like names in 20,000 live records (masked shapes only) |
| 4 | High | The bootstrap command does not exist, and its core is unmeasured | `seed` holds every version as a Python dict (about 6 GB for 4.44M versions, estimated from synthetic rows); `load_bootstrap(rebuild=True)` cleared 4 tables of 13 |
| 5 | Medium | A long laptop job's lease could be taken over while it ran | A row older than 120 minutes by its start was marked stale and a second job started; the first job's finish then wrote `succeeded` over `stale lease` |
| 6 | Medium | `daily.yml` fires on main from 2026-11-01 21:30 UTC with no secrets | The fetch of the champion falls back to a local MLflow store and fails; the notify job opens a public issue and comments twice a day |
| 7 | Medium | A wrong password or a missing grant answered "the database is waking up" forever | Experiments: both gave 503 with `Retry-After`; nothing was logged; fault R05 (every database error retried) got through |
| 8 | Medium-low | An unhandled API error answered plain text without the notice | A missing grant on a score table gave `text/plain` "Internal Server Error" |
| 9 | Medium-low | The dashboard cached a 200 that was not the API's | A platform's HTML 200 made the trial page fail with `KeyError` and kept it failing for 15 minutes |
| 10 | Low-medium | Migrating Neon had no command, and tests could act on Neon | Alembic read only DATABASE_URL; the test fixtures create and drop databases on DATABASE_URL's server |
| 11 | Low-medium | Removing a hidden sponsor's earlier name was untested | Fault R02 got through: the test built the hiding record and never saved it |
| 12 | Low | Untested population bound and data-date order; a weak password check; a wrong file name; a caption | Faults R08 and R09 got through; Neon refuses SQL-made roles below 60 bits of password entropy; ADR 0049 named `scripts/api_role.sql`; the bootstrap's cutoff score is each trial's first point, before go-live |

Faults that the tests already caught: R03 (a failed run not recorded), R06 (a short pull accepted), R07 (a scoped run deleting every other score), R10 (failures cached), R12 (no retry for a waking database), R13 (a stale lease never released), R14 (`/health` not called first). R01, R04 and R11 got through but were harmless (another layer already blocks them).

### The fixes, in the order Aakrisht set

| Item | Finding | What changed | ADR | Commit |
| --- | --- | --- | --- | --- |
| 1 | 1 | The daily job's connection runs in autocommit, every write in a short explicit transaction; the pull, conversion, sponsor pass, features, scores and drivers run with no transaction open; a failure is recorded on a fresh connection. Retention exports and verifies with no transaction open and deletes in one short transaction that must return exactly the exported rows | 0058 | `5c88fb9` (now `122fbd9`) |
| 2 | 3, 11 | Display names by an allowlist: shown only with a word of the committed list (`live/organization_words.py`, twelve languages, legal forms, dotted forms), or as a single word, or for INDUSTRY, NIH, FED, OTHER_GOV and NETWORK sponsors leading at least 5 live trials; decided when rows are saved and again when a sponsor's trial leaves | 0059 (amends 0044) | `774eb70` (now `d9a9bdd`) |
| 3 | 5 | Migration 0006 (`renewed_at`): a job renews its lease at every stage and first in every write, including inside `serving.publish`; staleness counts from the last renewal; `finish_run` ends only a running row; a job that lost its lease writes nothing and skips VACUUM | 0060 | `c380f17` (now `d6a05b2`) |
| 4 | 7, 8 | Only connection failures and timeouts answer 503 "waking up"; any other database error answers a JSON 500 with the notice and is logged by its SQLSTATE (connect-time refusals read from the server's `FATAL:` text); an unreadable data date follows the same rule; every unhandled error is a JSON 500 with the notice | 0061 | `f9fad35` (now `d0fec12`) |
| 5 | 10 | Test fixtures fail for any host but `localhost` and `127.0.0.1` (CI's service, held by a test); Alembic refuses a non-local DATABASE_URL; `trialpulse.live.migrate` migrates Neon from a URL asked at a prompt, refuses a pooled host, never reads DATABASE_URL; `.env.example` says NEON_DATABASE_URL is the direct URL | 0062 | `3ed0a95` (now `8b05ead`) |
| 6 | 9 | The dashboard never returns or caches a 200 or 404 that is not the API's JSON; it waits it out like a start, with its own message | 0063 | `fd2b09b` (now `9048115`), `bb16622` (now `bd5f657`) |
| 7 | 4 (no data needed) | `load_bootstrap(rebuild=True)` takes the lease, then clears every table the daily job writes (held by a test to the daily path's SQL), every other run's row and the daily columns of `serving.data_status` | none | `fb8c745` (now `3542ff1`) |
| 8 | 12 | Tests for R08 and R09; `api_role` makes its own 256-bit password and prints `API_DATABASE_URL` once; ADR 0049's command name; the timeline note says the first point is the cutoff score | 0064 | `6dbbd4d` (now `61dffca`) |

**The faults again, after the fixes.** Each fault that got through before was put back into the fixed code and run against the new tests: R02 (2 tests fail), R05 (4 fail), R08 (1 fails), R09 (1 fails), and the dashboard without its envelope check (12 fail). The new idle-limit tests fail on the previous `daily.py` and `retention.py` and pass on the new ones; the review's two-run reproduction is now a test that passes.

### Item 2: the display names on real records

The 20 pages of the review (20,000 of the 222,417 live API v2 records) and then every live record, pulled at no more than 40 requests a minute, sponsor fields only. Nothing was stored, and only counts and masked shapes were printed (every letter group masked as "Aaaa", initials and punctuation kept). "Leads at least 5 trials" is counted over the live-status records, close to but not exactly the live trials of `serving.trial_display`.

| Distinct sponsors (by key and class) | First 20 pages | Every live record |
| --- | --- | --- |
| Sponsors | 6,483 | 29,831 |
| Shown under ADR 0044 | 5,412 | 21,827 |
| Shown under ADR 0059 | 5,299 | 20,001 |
| Hidden under ADR 0059 | 1,184 | 9,830 |
| Shown by an organization word / a single word / class and 5 trials | 5,059 / 189 / 51 | 18,859 / 1,050 / 92 |
| Person-like names the review found shown | 31 | 336 |
| of those, now hidden | 25 | 298 |
| of those, still shown | 6 | 38 |

- **Shapes now hidden** (first 20 pages): "Aaaa A. Aaaa" under OTHER (12), "Aaaa A. Aaaa-Aaaa" (2), "Aaaa, Aaaa" (2), "Aaaa Aaaa, Aaaa" (2), and one each of "Aaaa A. Aaaa, Aa.A." (FED), "Aaaa A. Aaaa" (INDUSTRY), "A Aaaa Aaaa, A.A" (INDUSTRY), "A. Aaaa", "Aaa A. Aaaa Aa.", "Aaaa A. A. Aaaa" and "Aaaa Aaaa Aaaa, Aaaa" (OTHER).
- **Why 38 person-like shapes are still shown** (every live record): each passes by a listed word, in shapes such as "Aaaa Aaaa A. Aaaa" with *azienda*, "Aaaa A. Aaaa" with *ospedal* or IRCCS, "Aaaa Aaaa A. Aaa Aaaa" with *istitut*, "Aaaa Aaaa Aaaa Aaaa A. a A. Aaaa" with *centro*, and company forms (*Ltd*, *plc*, *Oy*, *JSC*, *A/S*, *Co.*, *S.p.A.*), or by the single-word or 5-trial rule. These are the shapes of hospitals, institutes and companies named after a person; the names themselves were not looked at, so this is a reading of shapes, not a check of each name.
- **Shown without an organization word** (first 20 pages, 499 records in 43 masked shapes): mostly single words under INDUSTRY ("Aaaa", 274 records) and OTHER (48), and two- or three-word names of INDUSTRY or OTHER_GOV sponsors that lead at least 5 trials ("Aaaa Aaaa", 42).
- **The cost:** 1,826 more sponsors hidden registry-wide (21,827 shown before, 20,001 now): organizations of class OTHER, UNKNOWN or AMBIG whose names hold no listed word, and small sponsors of the listed classes. Their trials keep their scores and show the sponsor's class only.

### Item 7: the rule for the bootstrap command (finding 4)

The bootstrap command is still to be written on the laptop. It must:

- **stream the warehouse's versions in chunks**, never holding all 4.44M as Python dicts (about 6 GB estimated from synthetic rows, before sorting), for example trial by trial in `nct_id` order, since `seed` works trial by trial;
- **keep every transaction short**: compute with no transaction open, and write in transactions that never wait on computation, so none is idle for Neon's 5 minutes (ADR 0058). `store.load_bootstrap` writes the seeded state in the caller's one transaction, so the caller must have everything computed before it opens it, and must check that the write itself stays well under the limit at the cutoff's size (measured first, under the one-hour rule);
- **take the lease** before writing (it does, through `load_bootstrap`), and use `rebuild=True` only to start the live state again; a rebuild now clears every table the daily job writes.

### Aakrisht's decisions (2026-11-04)

- **The nine decisions made without asking** in the fixes session (pull request aakrisht-26/trialpulse#10, listed below) are approved.
- **Finding 2: the API runs on Render's free web service** (ADR 0065, amending Section 13 and Step 15), because Hugging Face Spaces block outbound connections to port 5432 (their Spaces overview page) and a Docker Space needs a paid plan. Render's X-Forwarded-For behaviour is measured once the API is deployed, before the per-client rate limit is relied on.

### Finding 2: where the API can run (research only, no code)

What the API needs: a container (`Dockerfile.api`) or a Python ASGI app; outbound TCP to Neon on port 5432; no payment card; a wake that the dashboard's 3-minute budget covers; terms that allow a non-commercial research demo. Read on each host's own pages on 2026-11-01.

| | Render (Free web service) | Vercel (Hobby, Python functions) | Koyeb (free instance) | Hugging Face Spaces (as planned) |
| --- | --- | --- | --- | --- |
| Outbound to Neon on 5432 | Yes: free services are blocked only on ports 25, 465 and 587 | Yes: functions open TCP connections; Neon documents connecting from Vercel | Not checked (fails on the card) | **No**: only 80, 443 and 8080 |
| Docker or Python | Docker from a Dockerfile at any path (`Dockerfile.api` as is), or a native Python runtime | Python (ASGI, FastAPI detected) as serverless functions; no Docker; bundle limit 500 MB, 300 s per request | Docker | Docker Spaces need a paid plan to create |
| Payment card | Not required: without a payment method, free services are suspended for the month when the bandwidth is used up | Not required | **Required** (a $29 authorization hold) | PRO for a Docker Space |
| Sleep and wake | Spins down after 15 minutes without inbound traffic; spinning up takes about a minute, and browsers see a loading page meanwhile (the dashboard's client now waits out such a page, ADR 0063); 750 free instance hours a month | Serverless: an instance starts on demand (its start time not measured here); in-process state (the answer cache, the data clock, the rate limit) lives per instance and may vanish between requests | Scales to zero after 1 hour, wakes in 1 to 5 seconds (Koyeb's scale-to-zero page, as quoted by a search; not read directly) | Sleeps after a period without use |
| Terms | Free instances are for hobby and test projects ("do not use them for production"); the terms grant use "for own use only" and forbid reselling the service | Hobby is restricted to "non-commercial, personal use only", which matches SPEC.md Section 2 | Not checked | Not checked |

**Recommendation: Render's free web service, built from `Dockerfile.api`.** It is the only option checked that meets every condition with the image as built: outbound 5432 is open, no card is needed, and its one-minute wake fits inside the dashboard's 3-minute budget. Vercel is the alternative if Render's terms or limits change. It needs no card and its terms match the project's non-commercial rule, but its serverless model defeats ADR 0049's in-process cache and rate limit (each instance keeps its own), and every cold instance reaches Neon. It also needs a deployment that installs only the `api` group, since the project's default dependencies would exceed the 500 MB bundle. Koyeb is out because it needs a card. Spaces are out because of the port rule, and a Docker Space now needs PRO.

**To check at deployment, if Render is chosen:** Render's proxy and its client-IP header are not documented. Render's staff say the first `X-Forwarded-For` entry is the client, Render sits behind Cloudflare, and the header can be spoofed, so `api.trusted_proxies` must be measured on the deployed service before the per-client rate limit is relied on. The README's deployment links, ADR 0049's "pooled URL" and Section 13 change with the decision, through an ADR.

### Decisions made without asking (flagged)

1. **Retention (item 1)** gets the same rule as the daily job: it held a locked transaction open while it wrote its file. Its delete now returns the deleted rows and compares them with the export, value for value.
2. **A connect-time refusal (item 4)** is recognized from the server's `FATAL:` text, since psycopg gives no SQLSTATE before a connection exists; known texts map to their SQLSTATE in the log, transient ones (too many clients, starting up, shutting down) stay 503, and other database errors without a SQLSTATE are treated as refusals only when the server answered.
3. **The organization-word list (item 2)** is mine: twelve languages, legal forms, dotted forms and a few public abbreviations. It leaves out short forms that are also names ("Ab", "Co", "Sa", "Se", "Va") and stems that open common names ("care", "charit", "medic"). When several records of one sponsor arrive together, a name is shown only if every one allows it.
4. **The dashboard (item 6)** also refuses a 404 that is not the API's (the other status it caches), and waits such pages out like a start instead of failing at once, with its own message when the budget runs out.
5. **A rebuild (item 7)** keeps `serving.data_status.labeled_through`: it comes from the laptop's reason-count load, which a rebuild does not redo.
6. **The Neon migration command (item 5)** asks for the URL at a prompt instead of taking it as an argument, so the password never lands in the shell's history.
7. **`api_role` (item 8)** prints the finished `API_DATABASE_URL` once, with Neon's pooled host, since the generated password is never typed.
8. **Migration 0006** was needed for the renewable lease (item 3); the daily job refuses a database not at 0006, so Neon is migrated with the new command before the first run.
9. **One style commit** (`bb16622` (now `bd5f657`)) followed item 6, whose commit went out with a line too long; the checks are now run before every commit.

### Left for the laptop, and why

| Item | Why not here |
| --- | --- |
| Finding 2: the deployment to Render (decided on 2026-11-04, ADR 0065) | Needs Aakrisht's Render account and Neon |
| Finding 6: disabling `daily.yml` until go-live (`gh workflow disable daily.yml`) | Aakrisht handles it |
| Writing the bootstrap command under the rule above, and measuring it at the cutoff's size | Needs `data/` |
| Migrating Neon to 0006 (`uv run python -m trialpulse.live.migrate`), then the API role (`uv run python -m trialpulse.live.api_role --target neon`) | Needs Neon |

### Checks

Run the CI way, with `TRIALPULSE_REQUIRE_POSTGRES=1` on this VM's Postgres 16: `ruff check .` clean, `ruff format --check .` clean (343 files), `mypy src app` clean (135 files), `pytest -q -m "slow or not slow"`: **1,406 passed, 11 skipped** (the 11 of before: 10 need `data/`, one needs Windows). The review's baseline was 1,291 passed: 115 tests were added.

### Verify (PowerShell, on main after the merge)

```powershell
git fetch origin
git checkout main
git pull
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src app
docker compose up -d
uv run alembic upgrade head
uv run pytest -q -m "slow or not slow"
```

`alembic upgrade head` takes the local database to 0006. To migrate Neon later (it asks for the direct URL and never prints it):

```powershell
uv run python -m trialpulse.live.migrate
```

### The three checks

1. **Acceptance:** each of the eight items is built with a test that fails without it (the checks above); the review's two-run reproduction passes. Finding 2 is researched with a recommendation and no code, as asked.
2. **Decisions made without asking:** the nine above.
3. **Blocked, skipped or deferred:** finding 2 (Aakrisht's decision), finding 6 (Aakrisht), the bootstrap command (needs `data/`); no test, threshold or definition was weakened. Two tests changed their expectation with a decision Aakrisht made: the daily test now expects "Example Sponsor Organization" to be shown (it holds an organization word, ADR 0059), and the lease test ages `renewed_at` instead of `started_at` (ADR 0060).

## Step 14: Live ingestion and daily workflow

### The cloud build (2026-11-01, branch `step-14-cloud`)

Status: **the parts that need neither `data/` nor Neon are built and tested in a cloud session; waiting for review.** Aakrisht decided the options below on 2026-11-01: Option 3, Parity C, Grades 1 with replay rows on the laptop, compact rows with the export adapter, his reading of rule 2 (the retrain and the gate move to the laptop), Gap (b), the census on four conditions, markers with the risk line from go-live, keyed sponsor ids with a display-name rule, and the defaults of decisions 10 to 14 (backups by a weekly scheduled task on the laptop). The session had no `data/`, no laptop and no Neon. Evidence below is from its shell on Linux with Postgres 16; it is not a claim about the laptop.

**ADRs first.** ADRs 0037 to 0045 record the 14 decisions, each with its Amendments line in SPEC.md, in the first commit of the branch (`e47cbf2` (now `d00a9e0`)), before any code.

**What was built**

| Part | Where | Held by |
| --- | --- | --- |
| The `normalize_text` fix: a Markdown line that is only an HTML comment is a blank line; HTML texts keep their path | `contracts/text.py` | Two tests: the API form and the HTML form of the same criteria normalize alike; an HTML text with a comment is unchanged |
| Migration 0004: the wide `live.trial_state`, compact `live.study_versions`, `live.sponsor_file`, a unique quarantine payload hash, the kind of an outcome event (status, lapsed, reopened), compact serving rows (drivers as four arrays, hashes as bytes, `run_id` on history), `serving.amendment_markers`, aggregate `monitoring.graded_predictions`, `monitoring.score_files`, `data_timestamp` and `run_kind` on runs, one running job at a time | `alembic/versions/0004_compact_live_state.py` | Upgrade, downgrade, upgrade on Postgres 16; Step 13's served rows converted both ways (tested); the compact columns held to the live contract and the feature numbers to the registry |
| The compact live row: the fields served features read, the submitted status, the resolved title phase, distinct intervention pairs, the keyed sponsor id (HMAC-SHA256 under `SPONSOR_ID_KEY`), the feature hash, marker codes and the display-name rule | `live/contract.py` | A field no feature reads never moves the hash; one a feature reads always does; the id is keyed and only for a sponsor with an identity; 15 display-name cases |
| The shared final SELECT: `feature_select_sql` reads one relation of feature inputs; the offline build joins its at-landmark rows into it | `features/select.py`, `features/build.py` | The offline feature table of the synthetic registry is byte-identical to the one before the change, with and without text (digest pinned in a test) |
| The resumable sponsor pass: `track_records` runs through `SponsorPass`, which saves and restores its whole state | `features/sponsor.py` | Stopped and restored every 40th day of the synthetic registry: the answers of one pass |
| State accumulation and event derivation: the decision table of Part 1, outcome events, lapse exits, markers | `live/state.py`, `live/engine.py` | Hand-worked fixtures: a new version, a same-date replacement, an earlier record, a closed trial refetched and reopened, a trial that ends, a new trial and a new key, a late record, a lapse exit, a record after d refused |
| The sponsor file: thin data per trial, the pass, a queue for records posted on d, events derived per state and ordered by the ids' text | `live/sponsors.py` | Parity C below, and a rename after the seed date checked on each day around its link day |
| The seed: live state from a full version history as of a date (the core of the bootstrap) | `live/seed.py` | Parity C below |
| Live features: the population, the open count and the inputs as of d, through the shared SELECT | `live/features.py` | **Parity C, layer 1:** live equals offline on the same feed, on every served feature and row, at every day after a posting day of a 300-trial synthetic registry (runs on each posting day and the day after), at spread dates with most runs missed, and around a rename's link day. A mutation that applies sponsor events one day late fails the last test; one that counts two versions for one fails the first |
| The export adapter: compact rows back into what the offline code reads | `live/export.py` | The offline feature code on exported rows equals it on the original canonical rows, at every landmark of a 150-trial registry |
| The API v2 delta client: the date from `dataTimestamp`, the `RANGE[since,d]` filter, the live `fields`, paging to the last token, failure on zero records or a short count, quarantine by payload hash with the failed checks only | `live/pull.py` | Two recorded pages and `/version` (scrubbed, in `tests/live/fixtures/`); seven changed API shapes quarantine with the check and never the value; a renamed optional field reads as NULL. As first written this cell also said the gate catches it, which no test showed (review finding 3); tests of the gate were added after the review |
| Run control: the weekend rule, the watermark, the NULL gate, the overlap check, the full-run rule, the scope | `live/runs.py` | As first written: "through the daily tests", which was not true of the gate, the overlap check or a model change in the scope (review findings 3 and 5). Unit and daily-job tests of each were added after the review |
| The store and the daily job: three transactions (ingest, the sponsor pass, publication), the lease, failures recorded as stage, type and SQLSTATE only, the month's score file, VACUUM at the end | `live/store.py`, `live/daily.py`, `scoring/serving.py` (a scope, `run_id` and a date for `publish`) | On Postgres: a run publishes; the second cron is a no-op; a forced rerun changes no live or serving table (it adds its own row to `monitoring.pipeline_runs` and moves the sponsor file's `last_run_id`, which the comparison leaves out; corrected after the review, finding 11); the crash matrix (fail after each committed stage, rerun) equals an uninterrupted run; quarantine ends the run in failure after publishing; the lease and a stale lease; no bootstrap refuses; a weekend does nothing; records that differ only in fields no feature reads change no table (ADR 0042, condition 4) |
| The retention alerts: recorded at 600 MB, the run ends non-zero at 700 so the issue opens; nothing is deleted by the job | `live/daily.py` | One test per threshold |
| `daily.yml`: the Section 12 cron and a second one 3 hours later, one run at a time, killed at 90 minutes, a warning past 60, and a separate notify job (on failure or cancel, main only, `issues: write` only) that reuses one open issue and carries the run link and the error class only | `.github/workflows/daily.yml` | `tests/test_workflows.py` |
| The dispatch timing job of rule 3: the champion's predictions and drivers on rows generated from the feature types, `lscpu`, `/version` and one page from the runner | `.github/workflows/timing.yml`, `live/timing.py`, `live/registry.py` | Generated rows go through the real prediction and driver pass on a small fitted M4; the API check reports counts only |
| The rule 2 guards: the dataset download refuses under GitHub Actions; every module a workflow starts is imported in a fresh interpreter and must not load `ingest.history`, `warehouse.build`, `features.build` or `huggingface_hub`; no workflow names a Hugging Face address, `data/raw` or the token; every action is pinned to a commit | `ingest/history.py`, `tests/test_workflows.py` | To pass, the pieces the daily job shares with Step 13 moved into modules that read no dataset (`features.select`, `features.arrays`, `scoring.predict`, `scoring.bundle`); the old modules re-export every name |
| The connection check of `tests/scoring/test_publish.py` waits 10 seconds, as `alembic/env.py` does | | |

About 5,850 lines of code and tests were added (366 removed) in 9 commits after the ADRs.

**Checks run in the session (Linux, Python 3.12, Postgres 16 on this VM, as CI does)**

- `ruff check .`: all checks passed. `ruff format --check .`: 277 files already formatted. `mypy src` (strict): no issues in 111 source files.
- `pytest -q -m "slow or not slow"` with `DATABASE_URL` on this VM's Postgres: **1,131 passed, 12 skipped** in 5 minutes 28 seconds. The skip of `tests/eval/test_results.py` was this clone's missing tag: after `git fetch --tags` its 23 tests pass. The other 11 skip because their inputs exist only on the laptop:

| Skipped test | Needs |
| --- | --- |
| `tests/eda/test_report.py` (2) | the warehouse, the cohort and the current-record snapshot in `data/` |
| `tests/eval/test_hypotheses.py` (1) | the reason labels in `data/` |
| `tests/models/test_discrete_time.py` (2) | the cohort in `data/` |
| `tests/models/test_tuned_files.py` (3) | the Optuna study in `data/` |
| `tests/nlp/test_llm_labeler.py` (1) | the LLM sample in `data/` |
| `tests/scoring/test_parity.py` (1) | the real data and the cached 2016 development model |
| `tests/test_cli.py` (1) | Windows (not data) |

- `alembic upgrade head`, `downgrade base`, `upgrade head` on this VM's Postgres: clean.

**Acceptance of Step 14: not met yet, by design of this session.** None of the four criteria can be met without the laptop and Neon: the first live run and the same-day no-op on Neon, the census (ADR 0042, replacing the 50 trials), and the storage estimate (Part 3) checked on Neon. What this session shows is the code those criteria will run, and its behavior on synthetic histories and recorded pages.

**Left for the laptop, and why**

| Item | Why not here |
| --- | --- |
| Items 10 and 13 in the warehouse: the content hash over the submitted status and intervention types in the canonical schema, then the rebuild, guarded by an old-against-new comparison of every column (which also shows whether any dataset text in plain form had a comment line), the feature build's "Identical to the previous build" and Step 13's risks and drivers | Needs `data/`. The live path already hashes the submitted status and carries intervention types in its own compact contract, so it does not wait on the rebuild; the warehouse's own `content_hash` is unchanged |
| The bootstrap command: compact rows of every version from the warehouse and the interventions config, `live.seed`, the cutoff's scores regenerated with the feature hash as the content hash, the stop-reason labels, the amendment markers, one transaction with `store.load_bootstrap` | Needs `data/` and Neon. `seed` is plain Python over dicts and was run on hundreds of trials only; 4.4M versions may need chunking or a DuckDB form, to be measured first under the one-hour rule |
| The gap read of ADR 0041 (an adapter for the new layout, at a pinned commit), after the real API pull from the cutoff | Needs the laptop's Hugging Face access and `data/` |
| Parity layers 2 (the replay on the real warehouse), 3 (the cutoff reproduced), 4 (the census) and 5a/5b | Need `data/`; layer 3 on a runner also needs Neon and the registered bundle |
| Neon: the project, `NEON_DATABASE_URL`, `SPONSOR_ID_KEY` (new in Section 17, ADR 0044) and the three MLflow names as GitHub secrets, `gh secret list` | Needs Aakrisht's accounts |
| Registering the ADR 0034 decisions (`step13_checks.json`) with the champion, so `live.daily` finds them in the fetched bundle | Needs the laptop's `data/` and DagsHub |
| Dispatching `timing.yml` | Needs the MLflow secrets in GitHub |
| The weekly backup scheduled task, and running the retention command | Run on the laptop against Neon. The command itself was built in the last cloud task (below) |
| ~~Moving `huggingface-hub` out of the default dependencies (ADR 0040 item 5)~~ | Done in the last cloud task (below) |

**Decisions made without asking (flagged)**

1. **The branch** is `step-14-cloud`, as Aakrisht asked, not the session's default branch name.
2. **The serving `content_hash` becomes the feature hash** of ADR 0037 on both paths, so the bootstrap's regenerated cutoff scores must carry it. Step 13's local serving rows keep their old hashes until then; the first live run would read every one of them as a record change.
3. **The marker codes** (status 1, dates 2 including the verification date, enrollment 4, design 8, sponsor 16, title phase or interventions 32) are mine; ADR 0043 states them.
4. **Compact drivers:** contributions are `real` rounded to 3 decimals (a sign survives), values are text (categories are values too), feature numbers are positions in `registry.model_columns()`, frozen in the migration and held by a test.
5. **Migration 0004 drops the old `live` tables and `live.texts`** (built empty in Step 3 and never written) and converts the serving rows both ways instead of dropping them.
6. **A closed trial whose last version came from the dataset** has no stored hash for that date, so a record with that date counts as a refetch. A change between two terminal statuses of a closed trial is recorded only when a live version holds the earlier one.
7. **t0 on the live path** is the latest record's `study_first_post_date` (the offline path takes version 0's; the registry keeps it constant).
8. **What a daily run reads:** the population through SQL, wide rows only for the scope, the sponsor file whole. Not measured against Part 3's transfer estimate.
9. **The alarm at 60 minutes** is a warning annotation at the end of the job; the 90-minute kill is the workflow's timeout.
10. **The retention alert at 700 MB** ends the run with exit code 3 after it succeeded, so the issue opens; 600 MB is recorded only.
11. **Recording the fixtures** took five requests to API v2 from the VM (two checks, then `/version` and two pages, all under the rate limit; the report first said six, corrected after the review, finding 11). The pages were trimmed and scrubbed before they were written (organization names only, no email, no personal-data key).
12. **The scoring split** for ADR 0040 moved Step 13 code into four new modules; every old name is re-exported, the tests pass unchanged.
13. **The stop-reason table** of Part 3's sizing is not in migration 0004: decision 10 defers new labels to Step 15, so its table comes with them.

**The three checks**

1. **Acceptance:** not met; no criterion is claimed. The evidence is the table above and the checks run here.
2. **Decisions made without asking:** the 13 above.
3. **Blocked, skipped or deferred:** everything in "Left for the laptop", each with its reason. No test, threshold or definition was weakened; condition 3 of ADR 0042 is Aakrisht's decision.

**Verify (PowerShell, on the branch)**

```powershell
git fetch origin
git checkout step-14-cloud
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src
docker compose up -d
uv run alembic upgrade head
uv run pytest -q -m "slow or not slow"
```

`alembic upgrade head` converts the Step 13 rows in local Postgres to the compact form; `alembic downgrade 0003` converts them back.

### The review of the cloud build and its fixes (2026-11-01)

After PR aakrisht-26/trialpulse#3 was merged (merge commit `e542a52` (now `a4bc3c9`), CI on main green), Aakrisht asked for an independent review of it: every claim checked against the code and the test output, and deliberate faults put into a scratch copy outside the repository to see whether the tests catch them. The review changed nothing. Aakrisht then approved fixing all 11 findings on branch `step-14-fixes`.

**The faults.** 27 faults went into the scratch copy. 19 were caught and 8 got through. The review's report said 18 and 9, a miscount found when the fixes began. The 8 were rerun against the new tests, again in a scratch copy of the branch outside the repository:

| Fault | Before the fixes | After |
| --- | --- | --- |
| M07: the pull stops removing personal-data keys | Got through | Caught |
| M08: the NULL gate never fires | Got through | Caught |
| M09: the overlap check never fails | Got through | Caught |
| M10: the scope ignores a new model | Got through | Caught |
| M11: a quarantine reason carries the sponsor's name | Got through | Caught |
| M17: records posted after the run's date are not deferred | Got through | Caught |
| M18: the migration head is never checked | Got through | Caught |
| M22: a same-day rerun rewrites history rows for the new run id | Got through | Caught |

Each fix was also undone on its own to check that its test fails: the database error re-raised with its message (finding 1), conversion without the per-record guard (2), quarantined trials not loaded for the gate (the bug below), booleans not strict (7) and the spike's download unguarded (10) were all caught. Undoing the CI rule of finding 4 at first made its test skip instead of fail; the test was changed to check the outcome's type, and it then failed as it should.

**The findings and what was done**

| # | Severity | Finding | Evidence | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium-high | A database error printed the failing row to the log | A CheckViolation in publication left `cli.run` with `DETAIL: Failing row contains (NCT…, …)` in its message | Every exception leaving the daily job becomes a `JobFailedError`: the stage, the type, the SQLSTATE, the message only of the job's own exceptions (fields and counts) and file:line locations; `cli.run` prints it as one line. The failure issue gets the original class. A test sends the same CheckViolation through `daily.main` and `cli.run` and checks that no trial id, hash, date or model reaches stdout, stderr, the run ledger or the workflow output |
| 2 | Medium | One malformed record stopped the whole run | An enrollment count of "about 40" raised `ValueError` for the batch | A record whose conversion fails is quarantined with the field's name (or the exception's type) and the run goes on; quarantined records count toward the 1% gate as having lost every field their stored row had (ADR 0045, refined). Tested in `pull.convert` and through the daily job |
| 3 | Medium | The gate and the overlap check were never exercised, though the report said so | Faults M08 and M09 got through | Unit tests (the 1% share, the boundary, quarantined records) and daily-job tests: a field turned NULL, quarantined refetches and a short overlap each stop the run before any write. **The new tests found a bug:** stored rows were loaded only for converted records, so refetches that were all quarantined never reached the gate, and the overlap check counted them as not returned. Both now see them |
| 4 | Medium-low | The database tests skipped silently without Postgres | 19 skips and exit code 0 with the server down | The scratch-database fixture moves into `tests/conftest.py`; where `TRIALPULSE_REQUIRE_POSTGRES` is set, which only `ci.yml` does, an unreachable server fails the test. Tested, and held in `ci.yml` by a test |
| 5 | Medium-low | A model change was untested in the daily scope | Fault M10 got through | A daily (not full) run with a new model rescores every served trial with the history reason `new_model`. The job also refuses scores whose model version is not the scoped model's |
| 6 | Low-medium | The pull's personal-data scrub and the reasons' "no value" rule were barely tested | Faults M07 and M11 got through | A page with contacts, officials and an investigator loses them all in the pull; no free-text string of a quarantined record appears in its reason, and a reason is only `field: check` items |
| 7 | Low | The text "false" became `True` | `healthyVolunteers: "false"` was stored as true | API v2 booleans accept only JSON true or false and counts only JSON integers; any other type fails the record's contract (`FieldTypeError`) |
| 8 | Low | Two ADR 0038 layer 1 checks were missing | No whitelist test of the live state; no population invariant | Every live column declares its source fields and a test holds them to the feature whitelist; after every daily run in the tests, the served rows plus the not-scored rows are the population, each trial once |
| 9 | Low | Three paths were untested | Faults M17, M18 and M22 got through | Tests: a record posted after the run's date waits and the next run applies it; a database at another revision is refused; a same-day rerun with the same scores keeps the history rows and their run |
| 10 | Low | The spike's download had no runner guard | `feasibility/dataset.py` called `snapshot_download` unguarded | It refuses under GitHub Actions before importing Hugging Face, tested |
| 11 | Low | Two statements of this section were wrong | Five requests, not six; a forced rerun adds a ledger row | Both corrected above, with the two overclaims of finding 3 |

**Checks** (this VM, Python 3.12, Postgres 16, run the CI way with `TRIALPULSE_REQUIRE_POSTGRES=1`): `ruff check .` clean, `ruff format --check .` clean (278 files), `mypy src` clean (111 files), `pytest -q -m "slow or not slow"`: **1,169 passed, 11 skipped**. The 11 are those of the cloud build less the tag test, which runs once the tags are fetched: 10 need `data/` and one needs Windows.

**Decisions made without asking (flagged)**

1. **Every exception, not only database errors,** leaves the daily job as a one-line `JobFailedError` without its message, unless it is one of the job's own (gate, pull, lease, schema, refusals), whose messages name fields and counts only. A bug's message could hold a value too; the file:line locations keep it debuggable.
2. **How quarantined records count toward the gate:** a quarantined record that matches a stored row (same trial and post date) counts as having lost every field that row had set; records of new trials do not count. This is how "quarantined records count toward the 1% gate" was read.
3. **The job refuses scores of another model version** than the scope was computed for (found while writing the model-change test, whose stand-in scorer named a fixed version).
4. **A quarantined refetch counts as returned** in the overlap check, so one bad record is not counted twice.

**Files touched:** `src/trialpulse/live/daily.py`, `live/pull.py`, `live/runs.py`, `live/contract.py`, `contracts/versions.py`, `feasibility/dataset.py`, `.github/workflows/ci.yml`, `tests/conftest.py`, `tests/test_workflows.py`, `tests/live/test_daily.py`, `tests/live/test_pull.py`, `tests/live/test_runs.py` (new), `tests/live/test_contract.py`, `tests/scoring/test_publish.py`, `tests/feasibility/test_dataset.py`, `docs/adr/0045-run-control-backups-and-retention.md`, `docs/progress.md`, `docs/interview_notes.md`.

**Verify (PowerShell, on main after the merge)**

```powershell
git fetch origin
git checkout main
git pull
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src
docker compose up -d
uv run pytest -q -m "slow or not slow"
```

### The last cloud task (2026-11-01, branch `step-14-last`)

Approved by Aakrisht with the four decisions of the fixes. Three items:

**1. The retention command of ADR 0045** (`src/trialpulse/live/retention.py`):

```powershell
uv run python -m trialpulse.live.retention --target neon
```

- **What it exports:** the score history and live versions older than `live.retention_months` (12) before `--as-of` (default today), to `data/live_exports/` as Parquet, with a JSON manifest.
- **Verification before any delete:** each file is read back from disk and compared with the database rows by count and by a SHA-256 over every value. Only then are the rows deleted, by the same condition. The delete must remove exactly the exported count, or the transaction is rolled back and nothing is deleted.
- **Transactions and the lease:** each table is one transaction, under the job lease, so it never overlaps a daily run.
- **What it keeps:**
  - each trial's newest history row, which the next publication compares with;
  - each trial's newest live version, which ingest compares a record with;
  - any version the sponsor pass has not consumed.
- **Options and limits:** `--export-only` stops after the check. It refuses on a runner.
- **Tests on this VM's Postgres:**
  - the right rows are exported and deleted, every value intact in the file;
  - a second run finds nothing;
  - export-only keeps the rows;
  - a file that lost a row, or changed a value, deletes nothing and records a failed run;
  - the lease and the runner refusal.
- **Faults:** three faults against these tests were all caught: deleting without the check, not keeping the newest history row, and not protecting unconsumed versions.

**2. The dataset client off the runners** (ADR 0040 item 5, now done):

- **The move:** `huggingface-hub` is no longer a dependency of the package. It is the dependency group `dataset`, set as a default group with `dev`, so a plain `uv sync` on the laptop (and in CI, where `mypy src` needs it) installs it exactly as before, and no laptop command changes.
- **The runners:** `daily.yml` and `timing.yml` install with `uv sync --locked --no-dev --no-group dataset`.
- **`datasets`:** never a dependency of this project (it is not in `pyproject.toml` or `uv.lock`), so there was nothing to move.
- **The lockfile:** `uv lock` changed only the group of `huggingface-hub`; no version moved.
- **Checked by a real install:** the runners' install into a scratch environment outside the repository imports `trialpulse.live.daily`, `.timing` and `.registry` with neither `huggingface_hub` nor the dev tools installed. A plain `uv sync` installs both.
- **Held by `tests/test_workflows.py`:**
  - the package's dependencies hold no dataset package, and the `dataset` group is a default group;
  - every `uv sync` of the live workflows has `--locked --no-dev --no-group dataset`;
  - those workflows run nothing but that sync and the project's own modules;
  - the lockfile's export for the runners holds no dataset package, while the laptop's holds `huggingface-hub`.

**3. Regenerating the cutoff over the converted Step 13 rows** (`tests/scoring/test_publish.py`):

- **The setup:** the test writes Step 13-shaped rows at revision 0003 (the cutoff, every row a first score, canonical content hashes, JSON drivers), lets migration 0004 convert them, and then publishes the cutoff's regenerated scores with feature hashes.
- **The result:** no history row says `record_change`. A later run with the same records writes no history row, and a real record change still shows.
- **It passed without a fix.** The regeneration is dated the cutoff, the same day as the Step 13 rows, and history compares only with rows of earlier days, so the converted rows are replaced as first scores.
- **A condition for the bootstrap:** it must regenerate at the cutoff date, as ADR 0040 item 2 says. A regeneration dated later would compare each new feature hash with an old canonical hash and mark every trial as a record change.

**Decisions made without asking (flagged)**

1. **What retention keeps:**
   - each trial's newest history row and newest live version, even when older than 12 months, because the next run compares with them;
   - every version the sponsor pass has not consumed.
2. **One transaction per table,** so a failure in the second table leaves the first table's verified export and delete in place.
3. **`--export-only`** was added to stop after the check; the default does all three steps, as asked.
4. **The runner refusal of retention** uses its own message: the rows are live rows, not the dataset, but the files belong on the laptop.

**Checks** (this VM, run the CI way with `TRIALPULSE_REQUIRE_POSTGRES=1`): `ruff check .` clean, `ruff format --check .` clean (280 files), `mypy src` clean (112 files), `pytest -q -m "slow or not slow"`: **1,180 passed, 11 skipped** (10 need `data/`, one needs Windows).

**Files touched:** `pyproject.toml`, `uv.lock`, `.github/workflows/daily.yml`, `.github/workflows/timing.yml`, `src/trialpulse/live/retention.py` (new), `tests/live/test_retention.py` (new), `tests/test_workflows.py`, `tests/scoring/test_publish.py`, `docs/adr/0040-the-gated-dataset-stays-on-the-laptop.md`, `docs/progress.md`.

### The options (2026-11-01, before the decisions)

Date: 2026-11-01. Status: **options only, waiting for Aakrisht's decisions (rule 1 of his review).** Nothing is built: no code, migration, workflow or ADR, and no Neon project exists. "Measured" below means run on this laptop on real data, or against the public API. Nothing has run on Neon or on a GitHub runner. Neon's and GitHub's limits were read on their own pages on 2026-10-31 and 2026-11-01. Sizes assume go-live on 2026-12-01, 67 days after the data cutoff. "Part N" is a part of this section, "Section N" a section of SPEC.md, and "item N" an item of "Guidance for later steps" above.

The evidence is a design pass, four attacks on it (parity, failure, sizing, fairness of the options), a census of API v2 and two rounds of independent checks of this text. None gives a reason to change a recommendation below.

### In short

| Question | Recommendation | Main evidence |
| --- | --- | --- |
| Computing the 54 features | **Option 3:** compact state in Neon, the sponsor record resumed from a stored file, one final SELECT shared with the offline path | A prototype equal to the offline path on 30 of 54 features at 3 dates on 2 feeds, 0 differences; the other 24 were checked separately or are still to test (Part 1) |
| Testing parity | **Parity C:** one rule on any feed, five layers | The rule is what a replay can honestly promise; what the API hides is reported apart as the accepted loss |
| Neon after 12 months | **512 to 534 MB,** 47% to 49% headroom against 1 GB, with compact rows and row-level grades outside Neon's tables | Row sizes from local Postgres 16; history growth from 4 weeks of real scoring |
| Replay rows | **They do not fit:** 14.22M rows and 2,341 MB row by row, 584 MB compact | The total would be 2,853 to 2,875 MB, or 1,096 to 1,118 MB |
| Row-level grades | **Aggregates in Neon, one small score file per month in Neon, replay rows on this laptop** | The Model health page needs aggregates only; the promotion gate must run on the laptop anyway |
| Rule 2 | Would be held by no token, no dataset package on the runner, allowlisted uploads and a test. Its literal words need a reading from Aakrisht | Decision 5 |
| Rule 3 | A runner job on 5,000 generated rows before Neon exists, then every stage of a weekly run timed | Estimated 21 to 41 minutes a week; nothing has run on a runner |

### Part 1. Computing the 54 features (decision 1)

| Features | Count | Needs on a scoring day d |
| --- | --- | --- |
| Design, status, classes, title phase, interventions, dates against d | 39 | The latest record and d |
| Date slips and enrollment ratios | 5 | Also the five version-0 values |
| `n_versions`, `ever_suspended`, `n_versions_recent` | 3 | Update history |
| Sponsor track record | 4 | Every sponsor's record with aliases, and the priors from MLflow |
| `open_interventional_trials` | 1 | Every trial's current state |
| `landmark_index`, `months_since_t0` | 2 | t0 and d |

API v2 gives the latest record of a changed trial and nothing else, so the options differ in where the rest comes from.

| | Option 1: versions in Neon, offline SQL on the runner | Option 2: compact state, expanded into the offline tables | **Option 3: compact state, shared final SELECT (recommended)** |
| --- | --- | --- | --- |
| Neon holds | Every version of open or lapsed trials, all study types (1,218,844 rows at the cutoff) | One wide row per trial that can still be scored or counted; thin data for every trial; sponsor state | Same as Option 2 |
| Version-0 values, history | Read from version rows | Columns on the wide row | Same as Option 2 |
| Runner reads | About 1.2M version rows a week, 27% of the dataset's rows | About 66 MB a week, 5.9 MB a day | Same as Option 2 |
| Approved offline code | `build_states` and `build_at_landmark` unchanged; `compute_features` gains injection points, because its sponsor and competition steps read every trial | About eight places: `build_states` gains a seed, and an `expand` step writes blank per-day rows for `build_at_landmark` | `build_states` and `build_at_landmark` unchanged; the final SELECT moves into a function both paths call |
| New logic held by tests | Sponsor pass, events | Sponsor pass, events, expansion, export adapter | Sponsor pass, events, state update, a small at-landmark query, export adapter |
| Evidence | No prototype | 0 of 88,895 rows differ on 30 features, with no feed and with every version fed; blank rows gave silent NULL features when state ran ahead of d | 0 differences on 30 features at 3 dates, on a feed of 244 daily pulls and one with 7 missed, against offline on the same feed |
| Month 12, MB | 689 to 710 if a trial's versions are deleted when it closes; 748 to 770 if append-only, as Section 12 says | 512 to 534 | 512 to 534 |
| Transfer of 5 GB, CU-hours of 100, a month (estimated) | About 1.9 GB, 2.4 to 8.6 | About 0.63 GB, 2.3 to 6.1 | Same as Option 2 |
| Rule 2 | Closest to rows that amount to the dataset. Rule 1 says "update history", so the reading is Aakrisht's | Per-trial summaries, no version rows from the dataset | Same as Option 2 |
| Its merit | Amendment markers and any future history feature come free | Accumulation stays in approved SQL | No blank rows; approved accumulation code untouched |

All three use the same sponsor file and monthly score files.

**Recommendation: Option 3.** Options 2 and 3 store the same rows, and neither holds by construction: the 54 expressions keep one definition, but state accumulation, title phase at ingest, intervention pairs, reversal from state, the open count and event derivation are new code in both. The replay test is the real protection. Option 3 reaches that test with less change to approved code than Option 2, and it cannot land on a blank row. Option 1 is the honest alternative: it keeps the most offline code and gets markers free, but it sits at or past the 700 MB line at month 12 and puts 27% of the dataset's row count on a runner every week. Expect 3,000 to 4,000 lines with tests for Option 3 (my estimate; Step 13 alone was 2,569), and fewer for Option 1.

**A run under Option 3, in order:** read the API's `dataTimestamp` as d; pull the delta; update state in Neon and commit; advance the sponsor pass to d and commit its file; load the rows in scope, the sponsor file and the open count into DuckDB on the runner; build one row per trial as of d with a small at-landmark query; run the shared final SELECT for the 54 features; score and compute drivers with the champion from MLflow; publish. No connection stays open across the driver pass.

**What Option 3 stores.**

- A wide row for about 218,000 trials (236,565 after a year): the 217,306 never terminal and first posted from 2008, the 512 open with a reversal, and the 218 open from before 2008. Each holds 26 latest-record fields API v2 also gives, and 8 values only the dataset can give at bootstrap: five version-0 values, `n_versions`, `ever_suspended`, and post dates of the last 185 days (the longest window is 184). The first date a state counts as lapsed is stored with it.
- For all 604,583 trials, the last post date, the current sponsor key, the sponsor key at registration, an ended code (open, stopped, completed) and a flag for ever having been terminal; and for about 52,000 sponsor keys their counts and the alias rule's running totals (ADR 0018). These go in one stored file of about 6 MB, which the pass reads and rewrites each day. It takes up to 12 MB in Neon, because a rewrite and VACUUM alternate between one and two copies. The measured file left out the post date and the flag, which should add a few MB at most.
- Versions appended from API v2 after go-live, every study type, because the alias rule reads them all: 296,069 a year. These rows are compact (decision 4): `title_phase` stands in for the titles, types for the interventions, a sponsor id for the key. So exported rows need a small adapter before layer 5a or Step 17's laptop retrain can read them; through unchanged offline code the joins would silently blank 14 of the 54 features.

No version row from the dataset is stored, and no eligibility, summary or `why_stopped` text. Display rows (titles, sponsor display names, area codes) come from API v2 only, never from the dataset: one bulk pull when Step 15 needs them, then each record's delta, inside the 40 MB allowance of Part 3.

**What each incoming record does.**

| Record against state | Action |
| --- | --- |
| Unknown trial | New registration: its values are version 0 |
| Later post date, wide row exists | New version: count + 1, add the post date, update flags and latest columns, queue sponsor events |
| Later post date, closed trial | Update thin data; a wide row only if it reopened; a reversal, counted but never scored (30,053 of 294,798 states in 12 months land on closed trials, and 331 of them reopen one) |
| Same post date, same hash | Overlap refetch: nothing |
| Same post date, new hash | Replace latest columns, keep the count and the version-0 values, update `ever_suspended`; a key change is a replacement on the day seen (ADR 0018) |
| Earlier post date | Ignore and count (393 trials open or UNKNOWN in the API are behind the dataset today) |

**Each group, measured on real data:**

- Sponsor records resumed from a dumped state: 134,860 of 134,860 queries of the last 12 months match. Resuming daily, a key first seen on its query day, and late records are not yet tested.
- The eight history-based amendment features: 12,230 of 12,230 landmark rows match.
- The open count from current state alone: 3 of 3 stored dates match.
- 30 row-level features through the prototype: 0 differences, above.
- Interventions on all 146,982 unchanged trials: the distinct (name, type) count matches on 146,980 and the type set on 146,981. API v2 repeats pairs on 2,009 of them, so the live path counts distinct pairs on exact strings, as the dataset does.
- `title_phase`: 123 unchanged trials differ on a title, and the stated phase moves on 0 of them.

**Rejected by evidence:**

- **No dataset-derived values in Neon at all.** With all 8 dataset-only values unknown, the median risk moves 0.006 at 12 months and 0.013 at 24, 33% and 61% of rows move by 0.01 or more, mean risk rises 31% and 33%, and only 66% to 67% of the top decile stays there (5,000 rows).
- **A weekly bulk pull instead of deltas.** 44,262 hidden versions in 12 months against 1,271.
- **A second implementation of the 54 expressions.** No reason to carry it.
- **The internal history endpoint.** Section 7 forbids it in production.

### Part 2. Testing serving parity (decision 2)

A feed is what the live path is given: the versions up to a seed date, then what the API would have shown.

| | What | Cost | Weakness |
| --- | --- | --- | --- |
| Parity A | CI, the day-0 check and the census only (layers 1, 3 and 4 below) | Least: no replay to build | Nothing tests accumulation over time, the sponsor pass resumed daily, or the open count on a later date. A bug that shows on day 30 passes all three |
| Parity B | Two legs: with every version fed the result must be exact, and on an API-shaped feed the differing rows must be exactly the trials with a hidden version | A replay on warehouse rows | The real update rule keeps the count on a same-date record, so the first leg either fails or tests code the runner never runs. The second checks only `n_versions`, and it is wrong with missed runs, where a hidden version moves sponsor counts on other trials |
| **Parity C (recommended)** | The rule below through local Postgres, plus layers 1, 3, 4 and 5 | The replay harness, and 30 to 45 minutes a run on the laptop (my estimate) | It cannot see what the API hides, because both sides read the same feed. That is why the loss is reported apart and layer 5b exists |

**The rule of Parity C:** for any feed F that holds at most one record per trial and post date, and in which every record is seen before the sponsor pass goes past its post date, live(F) equals offline(F) on all 54 features and all rows, on several dates. offline(F) is `compute_served` on a view of the warehouse filtered to F, and the difference between offline(all) and offline(F) is reported separately as the accepted loss. A same-date replacement and a late record have no offline twin (tested on the real functions with synthetic rows), so they sit outside the rule, each with a layer 1 fixture whose answer is worked by hand.

| Layer | Where, when | Time | What it does | Mainly catches |
| --- | --- | --- | --- | --- |
| 1 | CI, every push; no data, no network | Minutes | Synthetic registry and recorded API pages through the real path to the final SELECT, with fixtures for NULL keys, a late record, a same-date replacement, a new key, a closed trial, a lapse exit, a weekend date and mutated API shapes. Crash matrix: fail after each write, rerun, tables equal an uninterrupted run. After any sequence, `latest` plus `trials_not_scored` equals the population. The feature whitelist test covers the columns of the live state | Run control, shape changes |
| 2 | Laptop, slow test, before go-live | 30 to 45 minutes (my estimate) | The rule above. Feeds: no misses, 1 in 30 missed, and the gap of decision 6. Dates: month crossing, weekend, landmark | Accumulation, sponsors, the open count |
| 3 | Laptop, then one runner, before go-live | About 5 minutes on the laptop, 14 to 22 on a runner (estimated) | State at the cutoff plus live code reproduces Step 13's risks and drivers for all 88,895 trials. Exact on the laptop. On a runner the tolerance is declared before the run (1e-9 proposed, since LightGBM's output can differ across operating systems), and it logs counts and the largest difference only | The refactor; the runner's own arithmetic |
| 4 | Laptop, at bootstrap | About 12 minutes as run | Census: every unchanged trial, API path against dataset path (decision 7) | API mapping on real records |
| 5a | Laptop, after go-live | Minutes | Offline path on pinned plus exported live versions, compared on risks. Tests accumulation only, since both sides share the feed | Drift between the paths over time |
| 5b | Laptop, once, under Gap (b) | One read | The later dataset read (decision 6), run after the real API pull: what the API really hid | Versions the API never showed |

**What no test here can prove:**

- The mapping of API shapes not yet seen. Layer 1 mutates today's shapes, and the gate in Part 6 stops the rest.
- That the delta filter returns every record. A weekly check of (id, last post date) on the open set covers it: about 92 pages, about 2.5 minutes, and a later API date is then fetched and applied.
- Versions that never appeared in any pull, except once through layer 5b.
- A row not rescored on day d equals offline only on its own scoring date, so the API must say which date a score is from.

**Differences accepted and recorded.** Anything else fails a layer.

| Difference | Measured | Effect |
| --- | --- | --- |
| Same-day versions the API hides | 1,271 of 296,069 versions in 12 months; 411 of 88,895 scored rows differ at the cutoff (`n_versions` gap up to 6) | One version hidden: median risk move 0.0006 at 12 months, 1.3% of rows move 0.01 or more (24 months: 0.0010, 4.1%). Three hidden: 0.0016, 7.1% (24 months: 0.0027, 15.7%) |
| Missed runs | 520 rows with 7 of 244 posting days missed | Same kind |
| Bootstrap gap | At an analog of the 67 days to 2026-12-01: 17,748 hidden versions, 4,932 scored rows differ, 2,382 new trials with a hidden version 0 | Roughly 60 to 780 rows move 0.01 or more (my arithmetic from the first row). `n_versions` and first values stay wrong for good; `n_versions_recent` heals in 184 days. Decision 6 |
| Versions the API never showed | At least 1,249 trials, 553 in the last 12 months; 0 of 1,248 visible now; the dataset's last version differs on 645 | 324 or more are terminal in the dataset and open officially, 82 of them TERMINATED, 0.23% of 35,772 early stops. The new dataset card's note on versions that failed review fits this but does not prove the cause. The data card should say so |
| Silent registry edits | On 146,982 unchanged trials: lead sponsor name 1,384 rows (72 old keys, 5 of them hold 1,143), lead or organization class 40, titles on 123 trials, nearly all a change of case. No date, enrollment or design field on any row, and the submitted status on 0 rows | A delta pull cannot see them. They arrive with the trial's next version, as they do offline |
| Same-date replacement | Not measured live | The count and version-0 values stay, `ever_suspended` is an OR, and a key change is a replacement on the day seen |
| Late record | Not measured; indirect evidence suggests a few a day at most | Its sponsor events apply on the later of its post date and the pass's last day plus 1. Counts catch up within days, but an alias link can start later or differ for good |

### Part 3. Neon after 12 months (decisions 3, 4)

Against the Free plan: 1 GB per project, decimal (10^9 bytes), capped on `logical_size` across branches, so the line for 30% headroom is 700 MB. Row sizes are measured on local Postgres 16 with real rows. Neon's glossary defines logical data size as the database's tables, indexes, views and stored procedures and does not mention catalogs; I count them, the cautious choice. Parts are rounded.

| Schema | Parts, MB | Total, MB |
| --- | --- | --- |
| `live` | State rows 61.0; appended versions, every study type, 66.9; outcome events 14.5; lapse exits 2.8; sponsor file 11.4, plus about 3 for the post date and flag (estimate); quarantine 1.2; the 67 days from the cutoff to go-live 13.4; columns the sized row left out 1.4 (estimate) | 175.6 |
| `serving` | Latest 70.7; score history 153.2 to 174.9; new-model rows on a grown set 3.3; the first live run's history rows 10 (estimate); amendment markers 12 (decision 8); stop reasons 4.5; not scored 1.1; display allowance 40 (not measured) | 294.8 to 316.5 |
| `monitoring` | Runs, promotions, drift summary and aggregates (the replay's 0.40 included) 1.45; 12 monthly score files 7.4 | 8.9 |
| Catalogs | Postgres system catalogs | 32.5 |
| **Total** | | **511.8 to 533.5** |

- **Headroom:** 46.7% to 48.8%, or 166 to 188 MB under the 700 MB line. Without the markers the total is 500 to 522 MB. `run_id` on history (decision 11) would add up to 8 MB, not measured.
- **History and new-model rows:** 879,000 to 1,058,000 rows: the first 88,895, about 56,000 on the first live run (scaled from 23,329 rows over 28 real days), then 7,281 to 10,714 a week, then 4 quarterly promotions that each add a row per trial (the worst case). The history growth comes from 4 weeks of real scoring, one crossing a month, and was sized at 7,800 and 10,700 rows a week, so the low end is about 5 MB cautious.
- **Growth:** about 250 to 280 MB a year, so 700 MB falls around month 19 to 21 and 1 GB around month 32 to 35. Size only grows, so month 12 is that year's peak. A missed VACUUM adds 36 MB, and the worst stack on these figures, with weekly float32 files, is about 614 MB.
- **Compute and transfer (estimated):** 2.3 to 6.1 CU-hours of 100 and about 0.63 GB of 5 a month. A Neon keep-alive every 5 minutes or less would use the 100 CU-hours by day 16.7 and take the daily job down, so `/health` must never touch Neon, and `/v1` reads need a cache and a rate limit (Step 15).

**Compact rows are required (decision 4).** With today's serving rows the total passes 838 MB. `trial_scores_latest` is 1,664 bytes a row, and one rewrite doubles the table because plain VACUUM does not shrink it (148, 295.6, 440.4 MB). The compact row holds drivers as feature number, value and contribution to 3 decimals, with the sign as the direction (0 of 888,950 lost or wrong), and a date for each row. It is 382 bytes and settles at 67.3 MB. Ages stay double (float4 changes 69,054 and 38,708 values). The API expands the row on read, and the job runs VACUUM after publishing. Compact `live.study_versions` rows are 226 bytes against 841 to 870; full rows would add 182 to 191 MB and give 694 to 724 MB, past the line at the top of the range.

**Replay rows (79 dates, about 90,000 trials) do not fit in any row form:**

| Form | Rows | MB | Total with the above |
| --- | --- | --- | --- |
| Row by row, two horizons | 14.22M | 2,341 (2,204 to 2,537) | 2,853 to 2,875 |
| Compact, one row per trial and date | 7.11M | 584 | 1,096 to 1,118 |
| Aggregates per date and group | 2,844 | 0.40 | Counted above |

At the true scored set of about 79,000 a date it is still about 2,060 MB, or 515 MB compact. Live grades row by row would add 1,541 MB in 12 months.

**Where row-level grades live (decision 3):**

| Way | Neon, a year | Good | Bad |
| --- | --- | --- | --- |
| **Grades 1 (recommended).** Aggregates per prediction date, for all rows and flagged rows, per horizon and landmark index, in `monitoring`; one compressed Parquet per month in `monitoring`, from the month's last full run; replay row-level files in `data/` on this laptop | 0.67 MB plus 7.4 MB (15 MB at 24 months) | Exact served numbers, private, no new service. 4 decimals move AUC by 0.00000 and the slope by at most 0.00004. The replay files are 45 to 73 MB and can be regenerated | `graded_predictions` holds aggregates, so Section 12 changes by ADR |
| Grades 2. Rebuild grades from the change-only history plus exit rows | About 6 MB | Smallest | The 0.01 tolerance is half the median 12-month score. Uniform error of up to 0.01 moves AUC by up to 0.0098 and the slope by up to 0.13; 4 weeks of real staleness move them 0.0004 and 0.008. Never for the gate |
| Grades 3. MLflow artifacts on DagsHub | 0 | No Neon cost | Dataset-derived rows on a service reported public; breaks "No data rows" in `tracking.py` |
| Grades 4. A second Neon project | 0 here | Its own 1 GB | More moving parts for a problem Grades 1 solves |

Monthly rather than weekly, because Section 14 needs no weekly grade date: weekly files at 4 decimals would add 25 MB a year, and in float32 44 MB. The Model health page reads aggregates only. The promotion gate cannot use score files at all, because a challenger needs features at past dates, which Neon does not hold. It is a laptop job (about 13 dates at 47 s), and only its result reaches `monitoring.promotions`.

**Step 14 grades nothing:** the first 12-month predictions mature a year after go-live, and grading is built in Step 17, so Section 12's fifth daily step is deferred there. Step 14 records what grading and monitoring will need: from the first month, the score file (trial, prediction date, risks at 12 and 24 months to 4 decimals, sponsor class, landmark index, flagged, model version); lapse exits and status changes in `live.outcome_events`; and on every run in `pipeline_runs` the watermark, `dataTimestamp` (a new column, needed for ADR 0008 from day one), records fetched, versions added, records quarantined, trials rescored and stage durations.

### Part 4. Rule 2: the gated dataset

**Read literally, rule 2 forbids what it plainly does not mean to:** the warehouse rebuild that items 10 and 13 require, parity layers 2 to 4, the replay and the retrain all read the dataset on this laptop. Proposed reading, for Aakrisht to confirm (decision 5): *on this laptop the dataset may be read by any job he approves; the one-time bootstrap is the only path from it into the live system; after that, only aggregates, models and the summaries named in the ADR leave the laptop.*

**What crosses at bootstrap:** the per-trial state of Part 1, sponsor tables summed from all 4.4M versions, the cutoff's scores regenerated on the rebuilt warehouse (held to Step 13's risks and drivers, because the content hash must come from the same contract as the state), the stop-reason labels of 35,198 early stops, and, if decision 8 stands, amendment markers for 217,295 versions as one array per trial. No full version rows and no text. The markers are the closest of these to the version history itself, and the public timeline would show them, so decisions 5 and 8 go together.

**How it would be held (none of this exists yet):**

- No `HF_TOKEN` secret in GitHub, with `gh secret list` in verify. Today the repository has no secrets at all.
- `huggingface-hub` moves to its own default dependency group, because `mypy src` needs it. The daily job installs without that group, and every step sets `UV_NO_SYNC=1`, because `uv run` would reinstall a default group (tested on uv 0.11.26, on Windows). `HF_HUB_OFFLINE=1` as well.
- `ingest.history` and the bootstrap refuse under `GITHUB_ACTIONS`.
- A test walks the imports from every `python -m` in the workflows and fails on `ingest.history`, `warehouse.build` or `features.build`. Today `scoring.serving`, `scoring.champion` and `scoring.features` reach all three, so they must be split.
- The same test scans strings for `hf://`, `huggingface.co` and `data/raw`, and allows only named `uses:` actions. `log_run` gets a suffix allowlist and a size limit.
- Failure paths log step, exception type and SQLSTATE only, because a failed COPY's message holds the row twice and `split_valid` can re-raise with values. A test forces both on a sentinel row, and the failure issue carries only the run id and error class. Run logs of a public repository are readable by any logged-in GitHub user, for 90 days by default.
- Caches hold dependencies and the model bundle only: GitHub says anyone with read access can reach a cache through a pull request.

This guards against accidents, not intent. The real barriers are no token, no data on the runner and allowlisted uploads. `GITHUB_ACTIONS` can simply be unset.

**Checked and clean today:** the champion bundle (4 files, 12 MB, no ids), the decisions file (5.4 KB, no ids), the git history (no data file ever added), `live.quarantine` (hash and reasons only).

**Not designed yet, each a rule 2 risk in a later step:** the Evidently reference (5,000 values per feature, columns shuffled independently, no ids, under 1 MB, built on the laptop); the reason model (3.3 MB, vocabulary from dataset text, not on DagsHub); a `.dockerignore`, which does not exist while `data/` is 6.7 GB and `.env` sits in the build context.

### Part 5. Rule 3: driver cost on a runner

**To be measured first, before Neon exists.** A manual dispatch job loads the real bundle from MLflow, times the driver pass and predictions on 5,000 rows generated from the feature types, and logs `lscpu`. Driver time did not depend on feature values here (25.0 s with every feature shuffled, 24.8 s real), so no dataset-derived row needs to reach a runner. That test shuffled real values, so the generated rows are an assumption the first full run replaces. The same job calls `/version` and one real API page, because no request has ever gone from a GitHub runner to ClinicalTrials.gov. If that address is blocked, Section 12's host fails, whichever option is chosen.

**Then every stage of a full weekly run is timed** against the hour, on a public repository's standard runner (4 CPU, 16 GB, 14 GB SSD). The job alarms at 60 minutes and is killed at 90. A full run is due when the last succeeded one is 7 or more days old, so a failure repeats the next day rather than losing a week.

| Laptop, 5,000 rows, otherwise idle, opt-out accepted | Seconds |
| --- | --- |
| 16 threads | 13.2 to 13.5 |
| 4 threads on 2 P cores with their SMT siblings (closest to a runner) | 41.5 to 42.1 |
| 1 thread | 98.0 |

**Estimate, none of it run on a runner:** drivers 14 to 23 minutes; everything else 7 to 18 (rough); weekly total 21 to 41; daily under 30 s of drivers on an ordinary day; the first run adds 2 to 4 minutes. Converting a record costs about 20 ms on this laptop, nearly all of it pandas hashing one row at a time, and the daily path will use the batch `content_hashes`, which exists. Passing the hour would take two driver passes in one job, a re-tune to many more leaves, losing ADR 0035, or unmeasured stalls on Neon. If it passes, the first move is a 4-way matrix by trial number; anything further comes back as a proposal, since carrying drivers forward would reopen a closed option.

### Part 6. Run control, common to every option

These are the rules I would build. Their numbers are in decision 13.

- **The date.** d is the date of the API's `dataTimestamp`, read once at the start and passed everywhere. Records dated after d wait. Weekend runs do nothing, and a weekend month crossing is scored on Monday.
- **The pull** starts at the last stored watermark minus 3 days, never today minus 3. The watermark is the earlier of the latest stored post date and d. It fails on zero rows (a future date answers 200 with totalCount 0), on a total that differs from totalCount, and when stored live rows of the overlap come back neither with their date nor with a later one, beyond a small count. The first run skips that last check, because about 9 dataset rows of its overlap are versions the API never showed.
- **A gate before any write:** among overlap rows with the same trial and post date, stop if a field turned NULL in more than a set share. Six of ten API shape changes passed validation silently, and one crashed the run. Records get a per-record try that quarantines, a strict bool, and a refusal of any NULL status or NULL join key: API rows have no version number, so the join at `features/build.py:280-281` would silently zero 13 intervention features. Intervention types move onto the state row.
- **New categories.** A value outside the contract quarantines its record, so the trial keeps its old state and score. The run therefore ends in failure after publishing, and opens the issue with column and count. Intervention types are checked the same way. A value the contract accepts but the model never saw (today `ECT` and `AMBIG`, on 0 of 88,895 scored rows) reaches the trees as NaN, so the run counts such rows and a test holds the contract's lists against `levels.json`.
- **Scope is computed, not remembered.** The population on d is first posted from 2008-01-01 through d, and open, interventional and unlapsed on d. A run touches its trials with no row in `latest` or `trials_not_scored`, or with a different hash, uncapped landmark index or model, plus rows outside it. So failed runs heal, and the roughly 15,000 lapse exits a year, about 13,500 of them on the first of a month, leave on the day. Exits go to `live.outcome_events` with to_status LAPSED.
- **Three stages, each its own transaction:** ingest, the sponsor pass, publication. The pass has one commit point, the write of its file, which holds the thin data, the last day reached and the last consumed run id. So state may run ahead of the file but never the reverse, and a rerun reads only later runs' rows. Applying a replacement twice would merge two sponsors a year later, so this matters. Publication refuses when the pass is behind d minus 1. `publish` takes a scope: every delete stays inside it, and an empty scope writes nothing.
- **The sponsor file** starts through the cutoff minus 1, with the cutoff day's rows queued (1,369 states). A late record applies on the later of its post date and the pass's last day plus 1.
- **The model.** `model_version` comes from the registry at load, and a run whose model differs must be full. The band decisions of ADR 0034 (`step13_checks.json`, 5.4 KB, no ids) join the registered run as a fifth file, because the runner has no `data/` and `served_decisions` refuses without them. If the registry is down: cached bundle plus the version in Neon, while ingest and exits still run.
- **Writers.** A lease by a partial unique index on running jobs, with a stale rule. Quarantine has a unique key on the payload hash and a `--since` backfill. Bootstrap loads in one transaction and writes a `job='bootstrap'` row; the daily job refuses without it; the bootstrap refuses over live rows unless told to rebuild. Migrations run by hand, and the job refuses when `alembic_version` is not head. No page cache in the daily path. VACUUM runs after publish, in a finally step.
- **Failure.** A separate notify job needs the daily job and runs on `always() && (needs.daily.result == 'failure' || needs.daily.result == 'cancelled')`, because GitHub's pages say a job at its timeout is cancelled but do not say `failure()` or `cancelled()` then hold. It has `contents: read` and `issues: write`, reuses one open issue, and runs only on main.

### Part 7. Decisions for Aakrisht

Each has a recommendation. Decisions 1 to 9 change what gets built. Decisions 5, 6, 8 and 9 must be settled before the one-time bootstrap, because undoing them later means another dataset read or a rewrite of Neon. Decisions 10 to 14 are defaults I would build unless told otherwise.

| # | Decision | Recommendation |
| --- | --- | --- |
| 1 | Feature computation | Option 3 |
| 2 | Parity | Parity C. Layers 1 to 4 pass before go-live; the tolerance is declared before the first runner run |
| 3 | Row-level grades | Grades 1, monthly files. `graded_predictions` holds aggregates (Section 12 changes by ADR) |
| 4 | Compact rows | Yes, for serving rows and `live.study_versions`, with the export adapter of Part 1 |
| 5 | Rule 2 | Confirm the reading and the list of what crosses in Part 4, and the state in Part 1. This also means the retrain and the promotion gate run on this laptop, which changes Section 14 and Step 17 by ADR |
| 6 | Bootstrap gap | Gap (b): one later read of the `core` rows for the gap, once, before go-live, on this laptop, with the real API pull run first so the same read also serves as layer 5b. Fallback: Gap (a) |
| 7 | The 50-trial acceptance | Option 7b. This changes an acceptance criterion, so it is his call |
| 8 | Timeline before go-live | Store amendment markers as arrays (12 MB), and start the risk line at go-live |
| 9 | Sponsor keys in Neon | The pass needs equality only, so Neon and the sponsor file hold a hash, not the name; the replay must hold any tie that today sorts by key. Names appear only in the display table, and whether a sponsor that may be a person gets a display name is his rule, set before the bootstrap: 4,786 keys on 8,893 scored trials are two or three plain words (an upper bound that includes brand names), and ADR 0022 says the true number is unknown |
| 10 | Reason labels for new stops | Defer to Step 15. The text stays in the API record; store only labels, never `why_stopped` |
| 11 | Backups | A weekly pull of `live.study_versions` and score history to this laptop (3 to 4 MB a week), by hand on a set day or by a scheduled task, his choice; not a public artifact. `run_id` on history; the seed kept as a file here. Neon's restore reaches back 6 hours only |
| 12 | Missed runs | A second daily cron that does nothing if the day succeeded. Section 12 names one; the no-op test bypasses that check |
| 13 | Run-control numbers | Gate at 1% of overlap rows for any one field (no such field turned NULL on any census row); more than 5 missing overlap rows fail a run; alarm at 60 minutes, kill at 90; a full run after 7 days; a lease stale after 120 minutes; weekend runs do nothing; `outcome_events` also holds LAPSED exits. Job on the direct URL, API on the pooled one; a role created by SQL that lets the API read `serving` only, because roles made in Neon's Console, CLI or API can read and write all data |
| 14 | Retention | Alerts at 600 and 700 MB. The retention step goes in this step's ADR now, because at the cap deletes fail too: at 600 MB, export score history and `live.study_versions` older than 12 months to this laptop, confirm the export, then delete them from Neon |

**Decision 6 in detail.**

| Way | Effect | Cost |
| --- | --- | --- |
| **Gap (b), recommended.** One later read, before go-live | State exact to the release, minus a tail of 1 to 7 days. Also serves as layer 5b and measures the never-shown versions | Aakrisht requests access to `anamnesis-data/clinical_trials_history` (approvals do not carry over), an ADR, a pinned commit because tags can move, about 150 lines. The card lists breaking changes: `interventions` keyed by `ord`, with repeated pairs as separate rows; post date empty for failed-review versions; a new column; rich text now Markdown |
| Gap (a). Accept and record, with a flag per trial | No new read; layer 5b does not exist. The Part 2 table stands, and each week of delay adds about 600 to 700 differing rows | The flag covers about 5 to 7 times the rows affected. `n_versions` and first values stay wrong for good |
| Gap (c). A newer full pin | One clean revision | Loses the day-0 match to Step 13, ties the evidence of Steps 3 to 13 to the old pin, and the tail remains. Not recommended |

As of 2026-10-30, 21,483 records were posted after the cutoff, 4,995 of them new trials. The new card totals 609,579 trials and 4,473,881 versions, 29,339 versions past the pin, so about 7,856 are already hidden from the API.

**Decision 7 in detail.** Step 14 asks that 50 unchanged trials give identical canonical rows on both paths. I ran that comparison on every open or UNKNOWN interventional trial: 160,060 records, of which 146,982 are unchanged (the official post date equals the dataset's last version). "Unchanged" needs that definition, or the 393 trials behind the dataset fail for a reason unrelated to the mapping.

| Column group | Rows differing, of 146,982 | Cause |
| --- | --- | --- |
| 28 of 39 compared columns: every date, its precision and type, enrollment, ages, design fields, study type | 0 | None |
| Submitted status | 0 | The registry's UNKNOWN label differs on 8,901 rows, and item 10 keeps it out of the hash |
| Lead sponsor name or key | 1,384 | All raw differences: another name 1,376, case or punctuation 6, class changed with the same name 2. 0 rows with the same raw values and a different canonical value |
| Lead class 27, organization class 40 | 40 (the 27 are among the 40); 9 overlap the row above, 31 do not | Raw value changed |
| Official and brief titles | 123 trials | Case only on 114 and 79 fields, spread over 84 and 60 sponsors. `title_phase` moves on 0 |
| Eligibility 363, summary 58 | 421 fields | No served feature reads them. **288 are a bug:** API v2 writes `<!-- -->` between adjacent lists, and `normalize_text` keeps it. The rest are escapes, entities and list numbers that differ between the HTML and Markdown forms, and a handful of real edits |
| Distinct intervention count 2, type set 1 | At most 3 | The raw lists differ. Names differ in form on 6,443 more rows and match after `normalize_text`; the count is unaffected |

So 1,950 rows (1.33%) differ on something today, which gives a literal 50 a 49% chance of stopping on a known cause: 40.8% on a column a feature reads, and 16.8% outside the sponsor columns. If it passed, it would prove little: the comment bug sits on 0.2% of rows, a 50-trial sample misses it 91% of the time, and the 559 trials sampled in Step 3 missed it.

- **Option 7a, literal 50.** Stop on any difference. Honest, likely to stop for a known cause, weak if it passes.
- **Option 7b, census (recommended).** The same comparison on every unchanged trial, with the seeded 50 as a subset, so the literal check is reported too. A difference is explained only by its column's rule: for dates, numbers, enums and sponsors the raw value must differ, and the same raw value with a different canonical value is a bug with no exception; for titles `title_phase` must be equal; for summary and eligibility, which no served feature reads, differences are counted by cause and do not fail the run. That last clause is the weakening, and it is why this is his decision.
- **Rejected:** redrawing the sample until it passes.

The fix for the comments belongs in `contracts/text.py` on the Markdown path only, so the dataset's stored texts stay byte-identical and the locked text-family results are untouched. Tested on every unchanged trial and all five text fields, it fixes all 288 and breaks none. A wider rule for backslashes fixed 26 fields and broke 68, so I rejected it. After the fix, 133 summary and eligibility fields would still differ in form, and at most 14 text fields show changed words.

**Decision 8 in detail.** Rows before go-live do not exist in Option 3, so on day one `/v1/trials/{nct_id}/timeline` has one point per trial, and filling it later needs another dataset read. Options: leave it empty; add markers (12 MB as arrays, 23 MB as rows, recommended); or add scores at past landmarks (another 12 MB). No out-of-sample model covers recent landmarks, so such scores would be in-sample and must be labeled so, which is why I do not recommend them. Step 16's acceptance wording may need changing.

**Needed from Aakrisht to start:** a Neon Free project on Postgres 16, in an AWS US East region (the region cannot be changed later), with no child branches; `NEON_DATABASE_URL` (the direct URL) in `.env` and as a GitHub secret; the three MLflow names as GitHub secrets; access to the new dataset location if he chooses Gap (b). `HF_TOKEN` stays out of GitHub. Step 15 adds one name to Section 17 for the API's pooled, read-only URL. Step 14 adds no dependency outside the locked stack.

**Order of work if the recommendations stand:** ADRs; the contract changes of items 10 and 13, the comment fix and the warehouse rebuild, guarded by a comparison of old and new warehouse on every column but the hash and the new column, by the feature build's "Identical to the previous build" line (the warehouse build's own line will say no, by design) and by Step 13's risks and drivers; the refactors; the runner job of rule 3; the live path with layers 1 and 2; a seed at the cutoff with layers 3 and 4; the real API pull from the cutoff, kept on the laptop and written to no live table; the later read of Gap (b) inside the bootstrap, compared with that pull as layer 5b; the seed at the release loaded to Neon in the one bootstrap transaction; the first live run; `daily.yml`. Under Gap (a) the two steps of the later read drop out. Step 14's verify list gains a local bootstrap command before the two `--target local` runs, and `gh secret list`; both go in the ADR.

### Part 8. For later steps, no decision now

- **Step 17:** `retrain.yml` cannot run on a runner under rule 2, and a self-hosted runner is no escape, so its verify and acceptance change by ADR. The replay uses the origin-2023 model of item 23. Scoring alone is 62 minutes (79 dates at 47 s), 6.7 hours with drivers, and the model fit is extra, so its estimate comes back as a proposal; I would skip drivers. Under Option 3 the replay and the daily job share code from the final SELECT on, not before it, so Section 12's "same scoring and grading code" holds that far. The drift report needs the week's feature values, which exist only in the runner's memory during a full run, so it runs inside that job, against the hour, or recomputes them.
- **Step 18:** GitHub disables scheduled workflows in a public repository after 60 days without activity, and the daily job makes none. GitHub cannot alarm on its own silence.
- **Step 15:** `/health` and caching as in Part 3; a `.dockerignore` first; the Spaces token conflicts with the workflow scan, so deploy from the laptop or use a fine-grained token; API v2 returns no browse branches (0 of 88,504 scored trials), so area pages need a mapping from `ConditionAncestorTerm` (76.1% of scored trials have ancestors) with a periodic refresh; `/v1/model` needs a small table of headline metrics.

### Part 9. Not measured

- Anything on Neon: sizes are local Postgres 16. Whether `pg_database_size` matches `logical_size`, and whether freed space is reused across a suspend, is compared on bootstrap day.
- Anything on a GitHub runner, and COPY through Neon's pooler, which its page does not mention.
- The full path of Option 3 end to end. The prototype fed warehouse rows in DuckDB, with no API JSON, Postgres, sponsor pass or open count. 24 of 54 features were outside it: `title_phase`, 13 intervention features, 2 classes, 5 sponsor features, the open count and 2 time features. `compute_served` on a filtered view has not run: a first attempt was stopped unfinished after 12 minutes, so the 30 to 45 minutes of layer 2 is untested.
- How often same-date replacements and late records occur live; how long a post date takes to appear in the API; one weekend observation of `dataTimestamp`.
- What a restore costs. Neon's pages give the limit both as "1 GB of change history" and as "1 GB-month of changes". A restore creates a backup branch, which Neon says will "incur storage costs", and the cap sums `logical_size` across branches, so near 500 MB a restore could reach the cap until that branch is deleted.
- DagsHub repository visibility, taken from the design and unverified. Line counts, the 40 MB display allowance (29.3 MB measured with area indexes, plus 2 to 7 MB of names) and the marker bytes are estimates.

### The three checks

1. **Acceptance:** no Step 14 criterion is met or claimed, since nothing is built. The two items of rule 1 are answered above with options and a recommendation, and the sizing covers all three schemas after 12 months, with history growth, new-model rows and the replay rows, against 1 GB with 30% headroom.
2. **Decisions made without asking:** a census of every open or UNKNOWN interventional record: six pulls of 161 pages each, 966 requests at 30 a minute, plus 11 smaller requests. The first crashed after its column counts, one crashed on my typo, and the others traced causes and tried the text fix. Counts only, nothing stored. Assumed go-live on 2026-12-01. Named the options 1, 2, 3 so they do not clash with the closed driver options A, B, C. No ADR is written; ADRs come with the decisions. I also counted items in the Part 3 total that he did not list (lapse exits, the first run's history rows, markers), so the total is what would be built.
3. **Blocked, skipped or deferred:** three checks stopped at the session limit before reporting: the fifth attack, then all five first-round verifiers. I recovered what they had and reran the unfinished lenses (design, completeness, numbers), which all finished: 47 findings, none that changes a recommendation, all applied here. I reviewed each and checked the main ones against the code and logs; I did not rerun every script of theirs. The code and limits lenses of round one were not rerun, so their unfinished items were not checked. Parts 8 and 9 list the rest.
