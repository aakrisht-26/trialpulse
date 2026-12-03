# 0087. A neutral charter, a split progress log and no personal notes

- Date: 2026-12-02
- Status: **Accepted.** Decided by Aakrisht on 2026-12-02, on a review of the public repository. Seven accepted ADRs are reworded for authorship only, without a new ADR superseding them (ADR 0001); no decision, number or date in them changes.
- Refines SPEC.md Sections 1, 3, 4 and 16, Steps 1 and 18, and ADR 0011 (the optional spot check).

## Context

The repository is public, and people outside the project read it. A review of it on 2026-12-02 found documents that read as the notes of a working session rather than as the record of a project:

- Twelve lines of docs/progress.md and one line in each of ADRs 0001, 0017, 0019, 0022, 0024, 0026 and 0028 named a development tool, not the development session or the development machine, as the one who ran, built or decided things.
- SPEC.md Sections 3 and 4 were working rules for the development sessions: what to read at the start of a session, when to stop and wait for review, how a session's shell may differ from the owner's machine. Section 1 called the project a portfolio project and asked for explanations along the way.
- docs/resume_bullets.md, docs/interview_guide.md and docs/interview_notes.md were personal notes for job applications and interviews. SPEC.md asked for interview notes at the end of every step and for resume bullets in Step 18.
- docs/progress.md had grown to 763,484 bytes and 5,272 lines, too large for GitHub to render, so the README's two links to it showed raw Markdown. It opened with the overnight report of 2026-09-23 about a token in an uncommitted working copy of `.env.example`.
- ADR 0011 kept a human spot check of 10 trials as optional. It was never filled in, and the feasibility report read as if it were still to be done.

## Decision

1. **Authorship wording.** Those 19 lines now name the development session or the development machine, or say what was done without naming who did it. In the seven ADRs only the wording of who acted changes. Wording that describes a method stays as it is: the labeling panel's model (ADR 0010, docs/reference_panel.md, `trialpulse.nlp.panel`, and the four lines of the Step 6 log that describe the panel and its model-family check), ADR 0086 and the records of the history rewrite in the changelog and the log, and docs/results.md and docs/preregistration.md, which are held as committed (ADRs 0004 and 0031).
2. **A neutral charter.** SPEC.md Section 3 becomes "Development process" and Section 4 "How each step is reviewed": the project's rules in neutral terms (one roadmap step at a time, a report and a review at the end of each, options and an ADR for every decision with real trade-offs, the locked definitions changed only through an approved ADR, verify commands in PowerShell with `uv run`, the compute budget, no secrets or data files committed, the writing style and the definition of done). Section 1 loses its paragraph on a portfolio project and a learning exercise. Sections 5 to 18 keep their numbers. The working rules of the sessions are kept word for word outside the repository, in an untracked file on the development machine.
3. **No personal notes in the repository.** docs/resume_bullets.md, docs/interview_guide.md and docs/interview_notes.md leave the repository and are kept on the laptop, in the gitignored `data/` folder; git keeps their history. SPEC.md no longer asks for interview notes (Section 3, the definition of done, the layout of Section 16 and Step 1's build list) or for resume bullets (Step 18). The log's mentions of these files, in lists of files touched and in the records of Step 18, stay as history.
4. **A split progress log.** docs/progress.md keeps the current state (the current and next step, and the status table) and an index of the logs. The step-by-step log moves into `docs/progress/`, one file per roadmap step: Steps 4 and 5 share one, as do Steps 6 and 8, as their records do; Step 14 has three (the decisions and the cloud build, the phases on the laptop, and Neon, the gap read and go-live); the working notes with the guidance for later steps, the risk memo (Stretch item 2) and the work after the roadmap have one each. Every top-level section moves whole, its text unchanged apart from its relative links, which gain `../`. The overnight report of 2026-09-23 moves into the Step 2 log with a note that no token was ever committed: a scan of every blob in the repository's history on 2026-12-02 found none. A script built the logs and checked that the single file rebuilds from them byte for byte. The largest log is under 100 KB.
5. **The spot check, not done on purpose.** The automated version check of ADR 0011 replaced the optional spot check of 10 trials, which stays undone. The feasibility report says so, in its generator and in the committed report, and `docs/feasibility_manual_check.csv` stays empty.

## Alternatives

- **Keep the authorship lines as an open record.** ADR 0086 and the changelog already record the history rewrite. Not chosen: these lines name a tool as the one acting in documents the README links, where the development session or machine says the same thing.
- **Keep SPEC.md whole and mark Sections 3 and 4 as working rules.** Not chosen: the rules address a session in the second person, in a file the README and many documents cite.
- **Reframe docs/interview_notes.md as a record of design decisions,** each entry's question asked as one a reviewer may ask. Not chosen: its entries repeat the ADRs and the log, which already hold each decision and its rejected alternatives.
- **Move the whole log out of the repository** and keep only a status page. Not chosen: the README, the ADRs and the changelog cite the log's evidence, and its verify commands are how each step is checked.

## Consequences

- Accepted ADRs are edited here without a new ADR superseding them, as the record of ADR 0086 already did for commit citations. The edits change who is named as acting and nothing else; ADR 0001's rule otherwise stands.
- Documents written before 2026-12-02 cite sections of docs/progress.md by title. The index in docs/progress.md names the log of every top-level section. The two subsections cited by title are in `docs/progress/step-14-cloud.md` ("Finding 2: where the API can run", in the review of Steps 14 to 16) and `docs/progress/step-14-go-live.md` ("E. The Neon runbook"). In the moved logs, "this file", "above" and "below" refer to the single file, whose section order the index keeps.
- The committed feasibility report is edited as its generator now writes it, since regenerating it needs the dataset on the laptop; its generation date stays 2026-09-30.
- The working rules of the sessions are no longer in the public repository, so a session reads them from the development machine before SPEC.md.
