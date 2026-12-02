# Progress log: Steps 6 and 8, why trials stop and the evaluation harness

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Steps 6 and 8 (merged from PR #1 on 2026-09-23)

Built during the overnight run under the extension's gate. The gate was not met (the dataset could not be downloaded), so only these two items were allowed, as code and tests. The files were committed to branch `provisional/step6-step8` on 2026-09-23 from main at `bd87054` (now `4c0cf79`), reviewed in PR #1, approved by Aakrisht, and merged into main the same day (merge commit `0d2248c` (now `2d9f876`)). The branch was then deleted. Steps 3, 4, 5, 7, 9 and 10 were not started: the gate blocked them, and Steps 9 and 10 also need Steps 4 and 7.

### Review of PR #1 (2026-09-23)

**Approved as proposed:**
- Step 8 decisions 1 to 5. The contract now states that `event_date` holds the censoring date when `event` is 0.
- Step 6 decisions 3 and 4.
- ADR 0008 and its Amendments line (both on main).

**Changes requested, and done on this branch:**

1. The gold sample comes from the API v2 cohort's current records: TERMINATED and WITHDRAWN trials with a non-blank why_stopped (`2a12318` (now `86287f6`)).
2. Texts are normalized and deduplicated before sampling, so each text appears once and in only one split (`2a12318` (now `86287f6`)).
3. Labels are keyed by `(nct_id, text_sha256)`, with a `source` column holding the pull date (`2a12318` (now `86287f6`)).
4. The new stop-year rule, and a dev/test split stratified by status (`2a12318` (now `86287f6`)).
5. The real sample is built, and the app loads all 400 texts. It shows "0 of 400 labeled", checked with Streamlit's test harness on the real file, with labels written to a throwaway file, so nothing was labeled.
6. Differential tests against lifelines and scikit-learn (`e5d4d52` (now `863a112`)).
7. The lock requires `prereg-v1` on origin at the same commit, tested with a local bare repository as origin. This is ADR 0009 (`72e054e` (now `1f6bea3`), tightened in `98824c5` (now `b609b8b`)).
8. The bootstrap fails with a clear error above 1% invalid resamples and always reports the count (`67e1701` (now `c66fa85`), with context added in `3d4f9db` (now `901cf03`)).

**Internal review.** Three independent reviewers checked the changes against the list above. Their confirmed findings are fixed:
- a bootstrap failure now names its origin, horizon, slice and metric, and the CLI exits with code 3 (`3d4f9db` (now `901cf03`));
- origin's tag must be the same annotated tag object, not only the same commit (`98824c5` (now `b609b8b`));
- the pull date is fixed when a pull starts, so a resumed pull keeps it, and the test checks the full cohort filter (`cb60d8f` (now `d7d59bb`));
- the API client scrubs personal data before caching, and tests now cover no-retry on a 404 and a mid-pull resume (`5dfc0a7` (now `85082ab`));
- this report is updated.

### Step 6 (partial): Why trials stop

Status: **in progress**. The gold set holds reference labels from an adjudicated model panel (ADR 0010). The LLM is scored on test; the LLM sample is partly labeled (daily token limit), and the distilled model is provisional until it is complete.

**Built:**

- `src/trialpulse/nlp/taxonomy.py`: the eight labels, their definitions and tie-break rules. The operational and scientific groups are read from `config/project.yaml`.
- `docs/labeling_guide.md`: definitions, paraphrased examples, seven tie-break rules, and how texts and labels are stored.
- `src/trialpulse/ingest/ctgov_api.py`: a minimal API v2 client. It stays at 40 requests per minute or less, retries with backoff, paginates by cursor, caches pages, and scrubs personal data before caching.
- `src/trialpulse/nlp/gold.py`:
  - pulls the current records of the cohort's early stops;
  - normalizes and deduplicates the why_stopped texts;
  - draws a seeded sample of 400, stratified by status and stop year;
  - splits it 100 dev and 300 test, stratified by status;
  - stores labels in `labels/gold_labels.csv` as `nct_id`, `text_sha256`, `split`, `label`, `source` and `labeled_at`, with no text.

  Command: `uv run python -m trialpulse.nlp.gold --build`.
- `src/trialpulse/nlp/labeling_app.py`: Streamlit app. It shows one text at a time, saves each label at once, can revise earlier labels, and shows the disclaimer and the text source.
- Tests: 21 in `tests/nlp/` (including an AppTest run) and 7 in `tests/ingest/`.
- Dependency: streamlit (locked stack).

**The real sample** (pulled 2026-09-23, API data timestamp 2026-09-22T09:00:04, 40 requests):

- 38,482 early stops in the cohort, 35,198 with a non-blank reason, 24,534 distinct normalized texts;
- 400 sampled: 272 TERMINATED and 128 WITHDRAWN;
- dev: 68 TERMINATED and 32 WITHDRAWN; test: 204 and 96;
- all 400 hashes are distinct and match their texts;
- the texts are in `data/nlp/gold_sample.csv` (gitignored).

**Acceptance (Step 6):**

| Criterion | Result |
| --- | --- |
| Gold-test results for the LLM and the distilled model | LLM: met (accuracy 0.847, macro-F1 0.842 with CI 0.791 to 0.883, kappa 0.817, per-label F1 and confusion matrix in `docs/reason_labeling.md`). Distilled model: pending the full 10,000 labels |
| LLM macro-F1 >= 0.80 on gold-test | Met on the point estimate (0.842); the 95% interval's lower end is 0.791 |
| Gold-test never used for tuning | Met: prompt work used dev only; the final prompt was committed (`16ba93f` (now `baf61dd`)) before any test item was labeled; each model is scored on test once |
| The 400-text gold set labeled | Met: 400 reference labels from an adjudicated model panel (ADR 0010), `labels/gold_labels.csv` |

**Decisions from the review (Aakrisht, 2026-09-23):**

1. The gold texts come from the current API v2 records, not the history dataset. This replaces the overnight decision to use event-version texts.
2. Texts are normalized (lowercase, collapsed whitespace, surrounding punctuation trimmed) and deduplicated before sampling.
3. Labels are keyed by `(nct_id, text_sha256)` plus a `source` column with the pull date.
4. **Stop-year rule:** the year of the actual completion date when present, otherwise the year of the last update post date. The dev/test split is also stratified by status. This replaces the overnight decision on strata and the split.
5. Approved: file locations; `efficacy` covers early proof of benefit; the app hides the split.

**Decisions approved (Aakrisht, 2026-09-23, PR #1 review):**

1. **A fresh pull instead of the part g cache.** The part g cache has the why_stopped texts but no completion date or completion type, which the stop-year rule needs. So the approved fresh pull was used: the cohort's early stops only, 40 requests at 40 per minute. Compared with part g, it has the same 38,482 trials, with 0 status differences and 0 why_stopped differences.
2. **Location of the API client.** It is in `src/trialpulse/ingest/ctgov_api.py`, the Step 14 location, because production code may not import the feasibility spike (a test enforces this). It repeats a little of the spike's code by design.
3. **Repeated texts.** The trial with the lowest NCT ID represents the text, and the app shows that trial's own wording.
4. **Normalization details.** Only whitespace and Unicode punctuation (category P) are trimmed at the ends. Symbols such as "<" or "+" stay.

**Also approved** (the three remaining decisions, approved later on 2026-09-23):

5. **Source value.** It reads "ctgov-api-v2 pulled YYYY-MM-DD". The pull date and data timestamp are saved in `pull.json` when the pull starts.
6. **Dev share per status** uses proportional allocation, as above.

**Decision (Aakrisht, 2026-09-23): keep the 14 texts with a stop year before 2008** (1996 to 2007). They are trials registered after they had already ended, and their reasons are valid labeling material. Step 4's at-risk rule keeps such trials out of the landmarks, since they are never open after registration.

**Recorded for later in Step 6:** every normalized gold text, matched by `text_sha256`, must be excluded from the LLM-labeled training sample, and a test must enforce it.

### Step 6 labeling plan (changed by Aakrisht on 2026-09-23)

**Superseded later the same day by ADR 0010** (reference labels from an adjudicated model panel, below). Kept as a record.

The goal is to save labeling time without touching the test set's independence.

- **Order:** the app serves all 300 test texts first, then the 100 dev texts.
- **Blind test texts:** no suggestion is ever shown for a test item. Three things enforce it:
  - suggestions load for dev items only;
  - `save_label` refuses `assisted` for any item that is not dev;
  - an app test uses a suggestion file that also holds test-item rows and checks that nothing is shown for them.
- **Dev suggestions:** the development session suggested labels for the 100 dev texts only, saved in `data/nlp/dev_suggestions.csv` (gitignored). The app shows a suggestion on dev items, and Aakrisht confirms or changes it. `labels/gold_labels.csv` gains an `assisted` column.
- **One click per text:** clicking a label saves it and moves on. **Back** revises an earlier text, and **Next unlabeled** returns to where labeling stopped.

**How the suggestions were made:**

1. Three independent labelers followed `docs/labeling_guide.md` and worked from a scratch file holding the 100 dev texts only; no test text was shown to them.
2. 95 of the 100 texts were unanimous, 5 were decided 2 to 1, and none had three different labels. Pairwise agreement was 96 to 97 of 100.
3. The development session read all 100 and adjudicated the 5 split cases:
   - #43 "Change of Trial Sponsor": administrative, keeping the majority;
   - "no patients included": other, keeping the majority and matching the unanimous "Study never recruited";
   - "The study did not enroll participants...": accrual, keeping the majority;
   - an interim analysis that "will not adequately inform the clinical development programme": efficacy, keeping the majority (borderline);
   - "postponed pending the completion of other ongoing pre-clinical and clinical work": **business**, overriding the majority's other, because deferring a trial behind other development work is a strategic program decision.
4. The suggestions are: accrual 32, other 20, administrative 18, business 11, efficacy 9, funding 6, covid19 2, safety 2.

**Verified on the real files, without labeling anything:**

- positions 1 to 300 are test texts and 301 to 400 are dev texts;
- no test item has a suggestion;
- the app serves a test item first, with no suggestion shown;
- a dev item shows its suggestion, matching the file;
- no labels file was written.

**Decisions approved (Aakrisht, 2026-09-23, labeling plan):**

1. `assisted` is `true` when a suggestion was shown for the item at the time its label was saved. Revising a dev item keeps it `true`, and test labels are always `false`.
2. The suggestions came from three independent labelers plus the development session's adjudication, not a single pass.
3. A **Next unlabeled** button sits beside **Back**.
4. The earlier decision that the app hides the split no longer holds in practice: the order and the suggestions reveal the split, by design of this plan.

### Step 6 reference labels (ADR 0010, 2026-09-23)

Aakrisht decided not to label the gold set by hand. It now holds **reference labels from an adjudicated model panel**, never described as human-labeled (ADR 0010). The full run record, with the exact prompts, is in `docs/reference_panel.md`.

**Built:**

- `docs/adr/0010-reference-labels-from-an-adjudicated-model-panel.md`, and its line in the SPEC.md Amendments section (nothing else in SPEC.md changed).
- `docs/labeling_guide.md`: the careful-annotator rules in "How to label", and "How the reference labels are made". The label definitions and tie-break rules are unchanged. Committed in `b076f71` (now `3373299`) before the panel ran.
- `src/trialpulse/nlp/panel.py`:
  - prepares the panel inputs (opaque ids, text only);
  - reads and checks the votes, adjudications and consistency relabels;
  - resolves each text's label and panel outcome;
  - writes `labels/gold_labels.csv` and the report;
  - `check_graded_model` refuses a Claude model as the graded LLM.
- `src/trialpulse/nlp/holdout.py` and `src/trialpulse/nlp/prompts/README.md`: the guard that keeps test texts out of the LLM prompt files.
- `src/trialpulse/nlp/gold.py`: the labels file gains `method` and `panel_outcome`; `write_labels` is shared; `save_label` writes method `manual` and refuses to overwrite a panel label.
- `src/trialpulse/nlp/labeling_app.py`: now an optional review tool for the dev texts only (it never shows a test text), writing to `data/nlp/review_labels.csv`.
- `labels/gold_labels.csv`: 400 reference labels (ids, hashes and labels only, no text), `assisted` false, method `model-panel-v1`.
- `docs/reference_panel.md`: the run record.
- Tests: `tests/nlp/test_panel.py` (17, including an end-to-end run of every command) and `tests/nlp/test_holdout.py` (25, including the real check on the committed test hashes and 16 ways of embedding a text in a prompt), two new tests in `tests/nlp/test_gold.py` and one replaced (the test-first serving order became the dev-only review order), and `tests/nlp/test_labeling_app.py` rewritten for the dev-only review tool. The suite has 225 tests.

**The protocol as run:**

1. **Labeling.** 12 labeler agents (`claude-opus-5-5`) worked on 4 batches of 100 texts, 3 per batch, each labeler with its own seeded order. Each labeler returned a label, the deciding words and a one-line justification for every text.
2. **Adjudication.** A fresh adjudicator agent that labeled nothing decided the 25 splits from the text, the guide and the three justifications, and recorded a rationale for each.
3. **Consistency.** After that, a fresh labeler relabeled a seeded 10% (40 texts) under the labelers' conditions.
4. **Isolation.** Every agent was shown only the guide and the text. An audit of all 14 transcripts found only two reads per agent (the guide and its own input file) and no other tool calls. The development session, orchestrating, never viewed a test text or test label: the workflows and collectors returned counts only.
5. **Order.** The test labels are committed here, before any work on the LLM prompt. No prompt file exists yet.

**Report:**

| Split | Texts | Unanimous | Majority | Adjudicated |
| --- | --- | --- | --- | --- |
| All | 400 | 375 (93.8%) | 22 (5.5%) | 3 (0.8%) |
| Dev | 100 | 96 | 4 | 0 |
| Test | 300 | 279 | 18 | 3 |

| Label | All | Dev | Test |
| --- | --- | --- | --- |
| accrual | 106 | 34 | 72 |
| other | 86 | 20 | 66 |
| administrative | 66 | 17 | 49 |
| business | 42 | 10 | 32 |
| funding | 33 | 6 | 27 |
| efficacy | 31 | 9 | 22 |
| covid19 | 24 | 2 | 22 |
| safety | 12 | 2 | 10 |

- **Consistency agreement:** 39 of 40 (97.5%), Cohen's kappa 0.969.
- **Pairwise agreement** between labelers of the same text: 95.8% (1,150 of 1,200 pairs). All 25 splits were 2 to 1.
- **Deciding words** were quoted verbatim, as whole words, in 1,200 of 1,200 answers.

**Adjudicator decisions (examples).** The adjudicator decided the 25 split texts: 4 dev and 21 test. The 4 dev decisions are below. The requested 10 are in `data/nlp/panel/adjudicated_examples.md` (gitignored), written by `uv run python -m trialpulse.nlp.panel --report --examples 10`: these 4, the 3 test texts the adjudicator overturned, and a seeded 3 of the 18 test texts where it kept the majority. The development session did not open that file, so the later prompt work never sees a test text.

1. p018, votes safety, safety, accrual; decision **safety** (majority). Text: "Due to unproven issues associated with hydroxychloroquine use and safety, further complicated by media and political misinformation which in effect rendered all global studies on HCQ to stop enrolling participants." Rationale: the stated cause is safety concerns about the study drug; "unproven" qualifies them but does not negate them. "Stop enrolling" is the halt the concerns caused, not a recruitment failure, and COVID-19 is never mentioned.
2. p170, votes other, other, administrative; decision **other** (majority). Text: "The clinical trial number for this study was previously assigned. This was done in error." Rationale: this describes a registry numbering error, not a reason a trial stopped; no regulatory or paperwork problem stopped a study.
3. p326, votes business, efficacy, efficacy; decision **efficacy** (majority). Text: an interim analysis showing the study "will not adequately inform the clinical development programme ... in the way that the study was intended", with "no concerns regarding participant safety". Rationale: an interim result showing the study cannot meet its objective is a futility-type finding (tie-break 4); safety is explicitly negated; tie-break 3 gives a data-driven named reason its own label instead of business.
4. p365, votes business, business, other; decision **business** (majority). Text: "Due to changes to the standard of care within the proposed market for CS-7017." Rationale: a market and strategy reason for the product's development is business; the reason is stated and placeable even though "sponsor" does not appear.

**Finding for the prompt work.** A count-only check found that 2 test texts appear word for word in the label table of `docs/labeling_guide.md`, one in a definition and one in an example (generic phrases; the guide predates the sample). An earlier version of this line said both were example phrases; a per-section count on 2026-09-26 corrected it. The LLM prompt therefore cannot copy every guide example verbatim; the guard names any leak by hash prefix only. A scan of all 70 tracked text files with the guard found test texts in only two, both written before the sample existed: the guide (2) and one synthetic string in `tests/nlp/test_gold.py` (1). Neither is a prompt file, and none of the docs written in this run contains a test text.

**Decisions made in this step (all eight approved by Aakrisht on 2026-09-26):**

1. **Panel outcome definitions.** Every split goes to the adjudicator, as the protocol says. `majority` means the adjudicator kept the two-labeler label; `adjudicated` means it chose a label no two labelers gave. Alternative: `majority` for every 2-to-1 split whatever the adjudicator decided, and `adjudicated` only for three-way splits.
2. **Panel composition.** All labelers are independent agents of one model (`claude-opus-5-5`) in separate contexts, 100 texts per agent, with different seeded orders. Alternative: mix Claude models for more diverse errors, at some cost in label quality.
3. **One adjudicator, at effort `xhigh`,** for all 25 splits. It saw the other split texts in its file, and one rationale refers to another split item.
4. **Consistency sample.** A seeded 10% of all 400 texts (31 test, 9 dev; 5 were splits), compared with the final reference labels.
5. **The labeling app is kept** as an optional review tool for the dev texts only, writing to `data/nlp/review_labels.csv`, and `save_label` refuses to overwrite a panel label. Alternative: delete the app, its tests and the dev suggestions.
6. **Prompt guard.** Prompts live in `src/trialpulse/nlp/prompts/`, and every file there is checked, as written, with escapes decoded and without Markdown line prefixes. In CI, every run of words up to 250 characters (the why_stopped limit) is hashed against the 300 committed test hashes, also with characters fused to its first or last word cut away. Where the gitignored sample is present, the normalized test texts are also searched for directly. It catches verbatim copies, not paraphrases. The Step 6 labeler must also run it on the rendered prompt.
7. **Model-family check.** `check_graded_model` refuses any model id containing "claude" or "anthropic".
8. **The 10 examples** (above): 4 dev in this report; the 6 test examples only in a gitignored file that the development session did not open.

**Internal review.** Three independent reviewers checked the code and docs before the commit, without access to `data/` or `labels/`. Their confirmed findings are fixed:

- **The prompt guard missed common embeddings.** The CI hash check split on whitespace only. It missed a test text inside compact JSON, backticks, table pipes, links, arrows, `key="..."`, escaped strings (`\n` in JSON or Python) and wrapped blockquotes. It now checks decoded and Markdown-stripped variants and cuts fused characters, and a test covers all 16 cases with the hash check alone.
- **The guard only saw files.** `prompt_leaks` now checks any rendered prompt. The prompts README and ADR 0010 require the Step 6 labeler to run it on the prompt it sends, and warn that the labeling guide holds 2 test texts in its label table.
- **The review app opened test texts.** It served the 300 test texts first. It now shows dev texts only, and a test keeps a test item and its suggestion in the sample and checks that the app never shows them.
- **The 10 examples were not reproducible.** A scratch script chose them. The selection is now `decision_examples` in `panel.py`, behind `--report --examples 10`, and it picks the same 10 ids.
- **Consistency relabels were not validated.** `check_consistency` now requires exactly the seeded sample, one valid label per text, and a labeler that was not on that text's panel. The real relabels pass.
- **The verbatim check matched parts of words.** It now matches whole words only. The real result is unchanged (1,200 of 1,200).
- **Untested paths.** New tests cover every command end to end (including a panel with no splits), the report's kappa and shares, a non-zero verbatim share, stray adjudications, input-file determinism and old-schema rows in `write_labels`.
- **Two wording fixes:** an interview note wrongly said the agents returned counts only, and the report used "adjudicated" for all 25 splits, clashing with the panel outcome of that name.

The labels file is byte-identical after the fixes.

**Recorded for later in Step 6:** the LLM labeler builds its prompt only from `src/trialpulse/nlp/prompts/` and dev items, calls `check_graded_model` on its model id, and a test runs `prompt_leaks` on the rendered prompt against the committed test hashes. The prompt must not paste the labeling guide whole. Done on 2026-09-26 (below).

### Step 6 LLM labels and distillation (2026-09-26)

Aakrisht approved the eight panel decisions and asked for two follow-ups, then for the rest of Step 6. The full results are in `docs/reason_labeling.md`.

**Follow-ups:**

- ADR 0010 and `docs/reference_panel.md` now state that all panel members are the same model, so panel agreement and the consistency relabel measure the model's consistency with itself and are an upper bound on label reliability.
- `data/nlp/dev_suggestions.csv` is deleted. It was sent to the Windows Recycle Bin rather than erased, so it can be restored.

**Built:**

- `src/trialpulse/nlp/llm_labeler.py`: labels texts with `openai/gpt-oss-120b` on Groq's OpenAI-compatible API.
  - Temperature 0, strict JSON-schema output validated again in code, 25 texts per request.
  - Every valid answer is cached under a hash of the full request, so reruns make no repeat call and resume after a stop.
  - Per-minute budgets are read from the rate-limit headers; a daily limit (named by the provider as TPD or RPD) stops the run cleanly.
  - Before any call it checks the rendered prompt for gold-test texts (`prompt_leaks`), the model against the panel's family, and, for test items, that the final prompt is committed and unchanged.
  - It builds the 10,000-text sample: stratified by status and stop year, all 400 gold texts excluded after normalization, stored in a seeded random order.
- `src/trialpulse/nlp/evaluate.py`: accuracy, macro-F1 with a bootstrap interval (1,000 resamples), Cohen's kappa, per-label precision, recall and F1, and the confusion matrix. A second test scoring of the same model is refused, and test results print aggregate numbers only.
- `src/trialpulse/nlp/distill.py`: TF-IDF plus logistic regression. C and class weighting are chosen by 5-fold cross-validation on the LLM-labeled training texts only, and a gold text in training is refused. It also labels every early stop, writing CSV and Parquet.
- `src/trialpulse/nlp/prompts/reason_v1.md` and `reason_v2.md` (final, commit `16ba93f` (now `baf61dd`)).
- `pyproject.toml`: scikit-learn moves to the runtime dependencies (locked stack).
- `docs/reason_labeling.md`: the results.
- `docs/results/test_llm.json`: the LLM's single test result (aggregate only), tracked in git.
- Tests: `tests/nlp/test_llm_labeler.py` (26), `tests/nlp/test_evaluate.py` (13), `tests/nlp/test_distill.py` (7). The suite has 271 tests.

**Results:**

| Step | Result |
| --- | --- |
| Prompt v1 on dev | macro-F1 0.858 (95% CI 0.718 to 0.925), accuracy 0.860, kappa 0.825 |
| Prompt v2 on dev | macro-F1 0.980 (0.945 to 1.000), accuracy 0.980, kappa 0.975; final by the declared rule |
| **LLM on test (once)** | **macro-F1 0.842 (0.791 to 0.883), accuracy 0.847, kappa 0.817. The point estimate meets 0.80; the interval's lower end is 0.791.** |
| LLM sample | 1,375 of 10,000 labeled, 0 failures; about 129 tokens per text; the daily token limit stopped the run |
| Distilled model (provisional, 1,375 labels) | cross-validated macro-F1 0.748 against the LLM labels; dev macro-F1 0.732 (0.561 to 0.842); not scored on test |
| All early stops | 35,198 labeled with the provisional model: 27,128 operational, 3,076 scientific, 4,994 other |

**Test isolation:** the development session saw only aggregate test numbers. Dev errors were read for prompt work, as ADR 0010 allows.

**Decisions made in this step.** Review of 2026-09-26: the report listed seven decisions, and Aakrisht approved its 1 to 5 and 7, which are items 1 to 5 and 7 below (7 together with the move of scikit-learn to the runtime dependencies). The report's decision 6 is item 8. Item 6 was not in the report; Aakrisht approved it on 2026-09-29, together with the exit codes (2 for refusals, 4 for limit or outage stops) and `--status` refusing without a sample.

1. **httpx instead of the Groq SDK.** It calls Groq's OpenAI-compatible endpoint with the HTTP client the project already uses, so there is no new dependency, respx mocks it in tests, and the provider is configurable by base URL. Alternative: the Groq SDK (in the locked stack for Step 6).
2. **Request settings:** reasoning effort medium, reasoning text not returned, at most 4,096 completion tokens, strict JSON schema. They were fixed before the first dev run and never changed.
3. **Two prompt iterations, not three.** The two dev errors left after v2 are single hard cases, and a rule for them would fit the dev items. v2 is final by the rule declared before the first run (highest dev macro-F1, ties to the earlier version).
4. **The distilled model's single test scoring waits for the full 10,000 labels.** Scoring the provisional model now would spend the one test look on a model that will be replaced. The code enforces it (see the review below). The provisional model labeled all 35,198 early stops to prove the pipeline; those rows name `n=1375` in their `model` column and will be replaced.
5. **Distillation design:** word 1- and 2-grams plus character 3- to 5-grams; grid C in {0.5, 2, 8, 32} and class weight in {none, balanced}; 5-fold cross-validation against the LLM labels. C = 32 was added after the first provisional fit put the best C at the top of the grid; C = 8 stayed best.
6. **The sample is drawn from distinct texts with a known stop year** (24,534, minus the 400 gold texts), because the strata need a stop year. The final labeling covers all 35,198 early stops with a reason, stop year or not.
7. **Outputs** go to `data/nlp/llm/` (sample, cache, labels), `data/nlp/models/`, `data/nlp/results/` (dev results and test predictions) and `data/nlp/reasons/`, all gitignored. Test results go to `docs/results/`, tracked in git, so the once-only rule survives a cleanup of `data/`.
8. **v2's clarifications stay in the prompt only (Aakrisht, 2026-09-26).** The labeling guide is unchanged: it is the standard the reference labels were made under. The clarifications are prompt-level guidance consistent with the guide, documented in `docs/reason_labeling.md`.

**A bug found and fixed during the run:** the first sample run treated any 429 wait over 2 minutes as a daily limit. The labeler now reads the limit type the provider names (TPD, RPD, TPM, RPM), stops only on a daily one, and waits out per-minute limits up to 15 minutes. A probe between the runs made one tiny request (91 tokens) and printed only the limit type and counts. The resumed run stopped on a named TPD limit, so the result for the day did not change.

**Internal review.** Three independent reviewers checked the code and docs before the commit, without access to `data/`, `labels/` or `.env`. Their confirmed findings are fixed:

- **Split batches were invisible on a rerun.** A batch split after invalid answers was cached only under its halves, so a rerun sent the full batch again and the status count missed it. A split now leaves a marker under the full batch's key. No batch split in today's run (all 55 were full 25-text batches), so no data changed.
- **The key could reach a traceback.** A key with a space or control character would be quoted in the HTTP library's error. The key is now stripped and checked, and network and server errors are re-raised without the original message.
- **A provider 400 aborted the run.** Groq's `json_validate_failed` (for example, a completion that hits the token cap) is now treated as an invalid answer, so the batch is retried and then split. Any other provider error stops the run cleanly and keeps every label so far.
- **Sample-size edge cases.** `--sample 0` passed the final-prompt check, a first `--sample N` with a small N built a small sample, and a small N overwrote the teacher labels. Now N must be 1 to 10,000, the sample file is always the full 10,000, and the labels file always holds every sample text labeled so far.
- **The distilled model's one test scoring could be misspent.** Stale test predictions could be scored under a newer model's metadata, and nothing stopped a provisional model from using the single scoring. `--predict-test` now records the model's file hash and training size, and both it and `evaluate --test distilled` refuse a provisional model or a mismatch.
- **The once-only rule rested on a gitignored file.** Test results are now saved in `docs/results/` and committed, and a second scoring is refused if the file exists or ever existed in git history. The LLM's result moved there.
- **Smaller fixes.** `confidence` is numeric in the Parquet file. The printed interval names the configured level. `distill` with no flag trains, so the SPEC.md Step 6 verify command works. In the docs: business precision is 0.848 (it had been rounded twice), efficacy (not "scientific labels") is the weakest label, and v2's rules are described as drawn from the dev errors, not from the guide.

**Blocked or deferred:**

- **8,625 sample texts remain**, about 5.5 more days at the free tier's 200,000 tokens per day. Run `uv run python -m trialpulse.nlp.llm_labeler --sample 10000` once a day; it resumes from the cache.
- **After the sample is complete:** train the final distilled model, score it once on test, and relabel all 35,198 early stops (commands in `docs/reason_labeling.md`).
- **The warehouse reasons table and the reasons addendum in `docs/eda.md`** (Step 6 build list) wait for the Step 3 warehouse and the Step 5 EDA, which do not exist yet.

**CI duration (question from Aakrisht).** The run for `f288c78` (now `352c558`) took 10 min 6 s, but its job ran for 52 s (types 23 s, tests 16 s, against 15 s and 11 s in the previous run, with 44 more tests). The rest was on GitHub's side: about 4 minutes queued before a runner started the job, and about 5 minutes between the job finishing and the run being marked complete. GitHub's status page shows an incident with delayed processing on API requests from 10:11 UTC on 2026-09-23 to 04:55 UTC the next day, which covers that run. Nothing in the code or the workflow caused it, so nothing was changed.

### Step 6 review and follow-ups (2026-09-26, later)

**Aakrisht's verification on his machine (2026-09-26), all as expected:**

- `uv sync` clean;
- 271 tests passed;
- `llm_labeler --status` showed 1,375 of 10,000 labeled, with no API calls;
- the v2 dev score reproduces (macro-F1 0.980);
- the provisional distilled model reproduces (dev macro-F1 0.732);
- CI green on the latest commit;
- `evaluate --test llm` correctly refused to score the test split a second time.

**Fix: expected refusals print one line, not a traceback.** That refusal printed a full Python traceback. Every expected refusal in the Step 6 commands now prints one line to stderr and exits non-zero, with no traceback (`src/trialpulse/cli.py`):

- `refused: <reason>`, exit code 2 (the Step 8 test lock's code): a test split already scored, a provisional model sent to test scoring, test predictions from another model, an uncommitted or non-final prompt, a bad `--sample` size, a missing key or input, a gold text in training, and panel files that break the protocol;
- `stopped: <reason>`, exit code 4: a run stopped by a provider limit or outage (the daily token limit, a long rate limit, or network or server errors that outlasted the retries), after it saves its labels and prints its summary. A client error such as a wrong key or model is a refusal (exit code 2), because trying again later will not fix it.

The domain errors subclass both the refusal and their former built-in type, so library callers are unaffected; any other exception is a bug and keeps its traceback. `llm_labeler --status` now refuses when there is no LLM sample yet, instead of building one from the network.

**Tests.** Each case is run through the real entry point and checked for one stderr line, the exit code and no traceback:

- `tests/nlp/test_refusals.py`: a test split already scored, a provisional model (for `distill --predict-test` and `evaluate --test distilled`), test predictions from another model, an uncommitted prompt, the daily limit (exit code 4, with the summary still printed and the labels saved), a client error (401, exit code 2), a missing key, `--status` without a sample (no network call), a gold text in training, no labels yet, a panel file with a label outside the taxonomy, and missing inputs (model, dev labels, gold sample, panel files);
- `tests/nlp/test_llm_labeler.py`: a non-final prompt and a bad `--sample` size.

Checked in PowerShell on the real repo: `evaluate --test llm` and `distill --predict-test` each print one `refused:` line and exit with code 2. An independent two-reviewer check after the first version found the gaps fixed here (client errors exiting 4, several missing-input tracebacks, `--status` reaching the network, and an overstated coverage line). The suite has 284 tests. The first push of this fix (`3437ab4` (now `319b919`)) failed CI: two refusal tests depended on the gitignored gold sample, which exists on the development machine but not in CI. `a675571` (now `07d2f10`) fixed it (the most fundamental refusal is checked first, and the tests point the gold-sample path at a missing file). Before that push, the full suite also ran in a clean worktree without `data/` (283 passed, 1 skipped), and CI is green on `a675571` (now `07d2f10`).

**Daily sample labeling.** Aakrisht runs `uv run python -m trialpulse.nlp.llm_labeler --sample 10000` once a day until the sample reaches 10,000. The development session does not run it.

**Hugging Face access (checked 2026-09-26): still pending.** One read-only call (`HfApi.auth_check` on `brbk/clinical_trials_history`, the token never printed) raised `GatedRepoError`. Step 2 parts a to d were not run.

### Step 8: Evaluation harness and test lock

Status: **approved** by Aakrisht on 2026-09-23. The real M0 run on development origins waits for the Step 4 landmark table.

**Built:**

- `src/trialpulse/eval/ipcw.py`: Kaplan-Meier, the censoring survival G, and case and control labels with IPC weights at a horizon (a scalar or one per row).
- `src/trialpulse/eval/metrics.py`:
  - IPCW AUC (O(n log n), ties count half) and IPCW Brier score;
  - lift at the top fraction;
  - calibration slope and intercept by IPCW logistic recalibration;
  - a calibration table against Aalen-Johansen by risk decile.
- `src/trialpulse/eval/bootstrap.py`: cluster bootstrap over trials with percentile intervals. It always reports `invalid_resamples`, and raises `BootstrapError` when more than 1% of resamples are invalid.
- `src/trialpulse/eval/lock.py`: the lock of ADR 0004 and ADR 0009. It checks:
  - the flag;
  - the annotated local `prereg-v1` tag;
  - the `Registered:` date;
  - the placeholder list;
  - the ancestor rule;
  - that the same annotated tag object is on origin at the same commit.

  It returns the hashes and only reads git state.
- `src/trialpulse/eval/walkforward.py`:
  - origins, with training rows censored at T;
  - evaluation rows with T <= L < T + 12 months;
  - per-row calendar-month horizons;
  - metrics pooled and per landmark index, with intervals, written as JSON.

  The lock is checked before any data is loaded. A bootstrap failure names its slice and metric.
- `src/trialpulse/models/aalen_johansen.py`: the Aalen-Johansen CIF and M0 (one curve per stratum, pooled curve for unseen strata).
- `src/trialpulse/dates.py`: calendar-month arithmetic with month-end clamping.
- Tests: 60 in `tests/eval/`. They include differential tests on seeded random data with censoring and competing events:
  - Kaplan-Meier matches lifelines to 1e-12, with and without tied times;
  - Aalen-Johansen matches lifelines to 1e-10 on continuous times;
  - IPCW AUC matches scikit-learn's `roc_auc_score` with the IPCW weights to 1e-12;
  - the IPCW weights and Brier score match a direct computation on lifelines' Kaplan-Meier.
- Dependencies: numpy (approved 2026-09-23); lifelines and scikit-learn (dev group, locked stack).

**Acceptance (Step 8):**

| Criterion | Result |
| --- | --- |
| Perfect scores give AUC 1 | Met: `test_perfect_scores_give_auc_one` |
| Random scores give about 0.5 | Met: 20,000 censored rows, within 0.02 |
| No censoring makes IPCW equal to unweighted | Met: AUC and Brier (`test_no_censoring_makes_ipcw_equal_to_unweighted`) |
| Constructed censoring patterns give known values | Met: hand-worked example, AUC 0.625 against 2/3 unweighted, Brier 0.253 |
| M0 runs end to end on development origins | **Not met on real data**: it needs the Step 4 landmark table. It runs end to end on synthetic landmark rows |
| Locked origins refused without the flag and a committed preregistration | Met. Refused for test, stress, all, 2018, 2019 and 2020, with and without the flag, before any data is read. Also refused: the Step 1 stub, a lightweight tag, placeholders, a bad date, a non-ancestor tag, a missing origin, a tag not pushed, a lightweight tag on origin, a tag on origin at another commit, a tag re-created after publishing, and the CLI |

No `prereg-v1` tag was created in this repository, nothing was pushed to a tag, `--unlock-test` was never passed, and no locked origin was evaluated. The lock tests use throwaway repositories, including bare ones as origin, under pytest's temporary directory.

**Decisions approved (Aakrisht, 2026-09-23):**

1. Rows censored at or before the horizon get weight 0. Controls are rows event-free at H (weight 1/G(H)) and completions by H (weight 1/G(T-)).
2. Calibration slope and intercept come from an IPCW-weighted logistic recalibration on logit(p). The calibration table uses the median per-row horizon.
3. Horizons are per-row calendar months converted to days. Training outcomes dated on or after the origin are censored at the origin.
4. Kaplan-Meier, Aalen-Johansen and the weighted AUC are small numpy implementations. They are now also checked against lifelines and scikit-learn.
5. The input contract for Step 4 is one row per (trial, landmark), in `data/cohort/landmarks.parquet`, with:
   - `trial_id`, `landmark_index`, `landmark_date`, `event` and `event_date`, plus feature columns;
   - `event_date` holding the date of the event when `event` is 1 or 2, and the censoring date when `event` is 0.

Also from the review: ADR 0009 (the tag must be on origin), and the 1% bootstrap rule.

**Decisions approved (Aakrisht, 2026-09-23, PR #1 review):**

1. **Dependency group.** lifelines and scikit-learn are in the dev group, since only tests use them so far; the first model step that needs them moves them to runtime dependencies. lifelines requires pandas below 3, so pandas moved from 3.0.6 to 2.3.3. The Streamlit tests pass.
2. **ADR number.** ADR 0009 is numbered after main's 0005 to 0008. On merge, ADR 0009 is added to the Amendments section of SPEC.md.
3. **Stricter origin check.** The lock requires the same annotated tag object on origin, not only the same commit. That is stricter than requested; the review found that a re-created tag would otherwise pass with an unpublished hash.

**Also approved** (the three remaining decisions, approved later on 2026-09-23):

4. **Failure behavior.** A bootstrap failure stops the walk-forward run with a message naming origin, horizon, slice and metric. The CLI exits with code 3.

**Logged for later (Step 11), and replaced on 2026-10-07 by ADR 0017:** the note was a sensitivity check that estimates the censoring weights separately by sponsor class. Aakrisht decided the reverse in the Step 5 review: censoring weights by sponsor class are the primary method, and the single curve is the sensitivity check.

### Verify (PowerShell, on main)

```powershell
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest -q
uv run python -m trialpulse.nlp.gold --build
uv run streamlit run src/trialpulse/nlp/labeling_app.py
```

`gold --build` reads the cached pull under `data/nlp/api_pull/` (on a fresh clone it makes about 40 requests). The app shows "0 of 400 labeled".
