# 0086. The history rewrite of 2026-11-30

- Date: 2026-12-01
- Status: **Accepted.** Decided by Aakrisht on 2026-12-01 (option 1 of three). Records a change made on 2026-11-30 that broke ADR 0004's rule that prereg-v1 never moves.

## Context

On 2026-11-30 the history of main was rewritten with `git filter-branch` and force-pushed. The rewrite removed commit metadata that credited an AI coding assistant: a `Co-Authored-By` trailer on 508 commits, a session-link trailer on 45, and the assistant's author and committer identity on those 45 (made in two web sessions on 2026-11-01, 35 and 10 commits), which now name Aakrisht. Each of the 516 commits keeps its tree, its author and committer dates and the rest of its message; the signatures of the old commits did not carry over (below). The annotated tag prereg-v1 was re-created on the new registration commit with the same tagger, date and message. Every commit ID changed, and so did the tag object:

| | Before the rewrite | Since the rewrite |
| --- | --- | --- |
| Tip of main | `bf408d4` | `5c58b2e` |
| prereg-v1, tag object | `b2af9c072fd1` | `7dcee6dd11f1` |
| prereg-v1, commit | `2ee8498a2fce` | `9b3ea16d49bd` |
| Tree of the registration commit | `8314d6b69485` | `8314d6b69485` |
| Record of the locked run (ADR 0031) | `4991ea5` and `9c635aa` | `7762415` and `e65a5db` |

A commit right after the rewrite (`f0f1256`) renamed the charter CLAUDE.md to SPEC.md and replaced the name in every file. That included one line of the registration (docs/preregistration.md) and one line of the record (docs/results.md), which ADR 0004 and ADR 0031 hold as committed.

What the rewrite left pointing at the old IDs:

- **The records.** The 27 result files of the locked run (gitignored) and their MLflow runs record tag object `b2af9c072fd1` on commit `2ee8498a2fce`, as ADRs 0004 and 0009 require. The tracked documents cited old IDs in 433 places: docs/progress.md 390, docs/results_dev.md 23, docs/results.md 6, ADR 0065 3, ADR 0031 2, the model card 2, the registration 2, and SPEC.md, ADR 0027, docs/explanations.md, docs/reason_labeling.md and docs/reference_panel.md 1 each. Of these, 54 are meant to be checked by a reader (the record of the locked run, which commit came first, verify commands), and 379 are evidence pointers and history notes. GitHub's Actions runs, Render's deploys and MLflow's runs are keyed by the old IDs.
- **ADRs 0004 and 0009.** ADR 0004 does not allow the tag to move (a new registration uses prereg-v2). ADR 0009 makes the recorded tag object the published one. Both no longer hold for the tag GitHub serves: a reader comparing it with docs/results.md finds another tag object on another commit.
- **Two tools.** `explain.report` refused the locked run's files, whose commit no longer equaled the one the lock returns, and `eval.results` would have named a wrong commit for the Results blocks, because the recorded commit is not an ancestor of HEAD.
- **What cannot be changed without another rewrite.** The commit messages of the new history cite 21 old IDs (23 citations). The new history has no signed commit: the 55 signatures of the old one (10 by GitHub on pull-request merges, 45 on the assistant's commits) stay with the old commits. The pages of pull requests 1 to 10 keep showing the old commits, since GitHub keeps pull-request refs read-only and removes them only for sensitive data.

The live system, the API, the dashboard, the memos and the workflows read no commit ID.

## Decision

1. **The rewritten main stays.**
2. **The original stays public under two tags that are not on main:** `archive/pre-rewrite` on the old tip of main (`bf408d4`), and `archive/prereg-v1-original`, the original tag object `b2af9c072fd1` itself. Every old ID resolves on GitHub and in any clone that fetches tags. A repository's contributor list counts commits on the default branch only (GitHub's documentation, and the list dropped the assistant after the rewrite although the pull-request refs still hold its commits), so neither tag changes that list.
3. **`config/commit_map.tsv` maps every old ID to its new one** (516 commits and the tag object). `trialpulse.commits` reads it. `eval.results` and `explain.report` translate a recorded ID through it before comparing it with the history, and the documents they and `eval.results_dev` write cite a rewritten ID as `old` (now `new`).
4. **Documents cite a rewritten ID as `old` (now `new`)**, so that either can be used: the old ID matches the result files, MLflow, the Actions runs and the deploys, and the new one matches the history of main. A command written before the rewrite keeps its old ID, with the new one beside it; a command in a verify block uses the new ID, so that it runs.
5. **The registration and the record keep their text as committed.** The rename's line in docs/preregistration.md and in docs/results.md (and the generator line that writes the latter) say CLAUDE.md again, the charter's name when they were made. docs/results.md's Registration line keeps the recorded IDs, and its note gives the current ones.

## Alternatives

- **Undo the rewrite** (push the old history and tag back, with the rename as a new commit): every record would be valid as published. Rejected by Aakrisht, because it restores the removed attribution.
- **Keep the rewrite without the archive tags:** 114 cited commits, among them the commits of the replay and retrain runs in MLflow, and the original tag object would be reachable from no ref on GitHub and would eventually be deleted by its garbage collection.
- **Push only the original prereg-v1 back:** its commit carries a removed trailer, is on no branch, and is not an ancestor of HEAD, so the lock (ADR 0004) would refuse every locked command.

## Consequences

- The tag GitHub serves as prereg-v1 was created on 2026-11-30. Its content is the original's: the same tree, tagger, date and message. The third-party timestamps of the registration are the CI runs of 2026-10-21 on the old commit (run 39608866688 for main and run 39608875008 for the tag, both on `2ee8498a2fce`).
- `tests/test_commits.py` holds the map to the history wherever the old history is fetched (the archive tags, or the laptop's backup ref): the map holds exactly the old commits, each new commit has the old one's tree and the new IDs of its parents, and the two tag objects differ only in the commit they point at.
- A clone made after the rewrite gets the new tag, and the lock opens on it, since the local and the published tag agree. In a clone made before, git refuses to update prereg-v1 without `--force`, and the lock there refuses: on the old main because the tag on origin points at another commit, and on the new main because the local tag's commit is not an ancestor of HEAD.
- Every document written from now on cites a commit made before 2026-11-30 as `old` (now `new`).

How to check the registration against the original (PowerShell, in a clone of the repository):

```
git fetch origin --tags --force
git rev-parse "archive/prereg-v1-original^{tree}" "prereg-v1^{tree}"
git cat-file -p archive/prereg-v1-original
git cat-file -p prereg-v1
```

The second command prints the same tree twice. The last two print the same tagger, date and message, and differ only in the commit line.
