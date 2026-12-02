# Progress log: After the roadmap

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## The history rewrite (2026-11-30) and its record (2026-12-01)

Aakrisht's decision of 2026-12-01: option 1 of three (keep the rewritten main, keep the original public under archive tags, map every old ID to its new one), recorded as ADR 0086. No change to the live system, the API, the dashboard or the workflows.

- **What happened (2026-11-30):** the history of main was rewritten with `git filter-branch` and force-pushed (old tip `bf408d4`, new tip `5c58b2e`), removing commit metadata that credited an AI coding assistant; prereg-v1 was re-created on the new registration commit. Then `f0f1256` renamed CLAUDE.md to SPEC.md and every reference to it. CI passed on both and Render deployed both, but the full local suite with Postgres was not run before those pushes, against the main-is-production rule.
- **What it broke (assessed read-only on 2026-12-01):** 433 citations of old IDs in tracked files (43 records a reader checks, 11 commands, 111 evidence pointers, 268 history notes); `explain.report` refused the locked run's files; `eval.results` would have named a wrong commit for the Results blocks; `f0f1256` had changed one line of the registration and one line of the record. Nothing in the live system reads a commit ID.
- **Built:** `config/commit_map.tsv` (516 commits and the tag object, matched on tree and dates and checked against the first map); `trialpulse.commits` (read the map, translate an ID, cite it as old (now new)); `eval.results` reads the registration and the record through the current IDs, keeps the recorded IDs on the Registration line and cites old (now new) in its note and its Record line; `explain.report` translates the recorded commit before comparing it and cites it as old (now new), and `eval.results_dev` cites the recorded commits as old (now new); docs/results.md and docs/results_dev.md regenerated; the Model line of docs/explanations.md edited as its generator now writes it (`explain.report` would fit the models again); 391 citations in SPEC.md, this file, ADRs 0027, 0031 and 0065, the model card, docs/reason_labeling.md and docs/reference_panel.md converted to old (now new) by a script, and 10 inside 8 commands by hand; line 29 of the registration and line 5 of the record (with its generator line) restored as committed.
- **Checked:** `git diff 9b3ea16 -- docs/preregistration.md` equals the original `git diff 2ee8498 bf408d4 -- docs/preregistration.md` (the Results text only), and `git diff 7762415 -- docs/results.md` changes the same three places as before the rewrite (the note, the Record line, H1's reading).
- **Tests:** the map (one to one, full IDs, the known pairs) against the old history wherever it is fetched (exactly its commits, the same trees, the new IDs of the parents; the two tag objects differ only in their object line); the command reads the registration and the record through the current ID and keeps the recorded IDs on the Registration line; the record is found from the current ID, and the old ID would name the wrong Results commit; the note, the Record line, the runs table of docs/results_dev.md and the Model line of docs/explanations.md cite old (now new); saved scores accepted when their file names the old ID of the tagged commit.
- **Reviewed before the push:** an adversarial review of the change (three reviewers, one verifier, read-only) confirmed 16 findings (4 medium, 12 low, several of them duplicates) and refuted 1. All are fixed: the note of docs/results.md said the registration commit kept its message (it lost its trailer); the ADR misdescribed the lock's refusal and miscounted; the tests did not drive the command with an old ID and could pass on a wrong map; ADRs 0004 and 0009 did not point to ADR 0086; this file's "Next step" line was not current.
- **Archive tags:** `archive/pre-rewrite` on `bf408d4` and `archive/prereg-v1-original`, the original tag object, pushed before main.
- **Locally kept:** `refs/backup/pre-rewrite-main` and `refs/backup/prereg-v1-original` in the laptop's clone (never pushed).

Verify (PowerShell):

```
git fetch origin --tags --force
git diff 9b3ea16 -- docs/preregistration.md
git diff 7762415 -- docs/results.md
git rev-parse "archive/prereg-v1-original^{tree}" "prereg-v1^{tree}"
uv run pytest tests/test_commits.py tests/eval/test_results.py tests/explain/test_report.py -q
```
