# Progress log: Working notes and guidance for later steps

Part of the progress record of TrialPulse. Until 2026-12-02 the record was one file, `docs/progress.md`; it was then split into the logs of this folder, and [docs/progress.md](../progress.md) kept the status of every step and an index of the logs ([ADR 0087](../adr/0087-a-neutral-charter-a-split-log-and-no-personal-notes.md)). The text below is unchanged. Where it says "this file", "above" or "below", it means the single file, whose section order the index keeps.

## Working notes

- **Main is production** (Aakrisht, 2026-11-16): `daily.yml` runs whatever is on main. Nothing is pushed to main unless the full suite (slow tests included, Postgres required) passed locally on that exact tree. If CI goes red, the next push is the fix and nothing else. Why: CI was red on four pushes of Step 17 (from `19955a6` (now `c048470`) to `d6ac893` (now `e51864a`), pushed without waiting for CI), Render deployed none of them, and two daily-job tests without respx called the live ClinicalTrials.gov API. Since `5e3ef4f` (now `4301221`), tests/conftest.py refuses every connection and name lookup to another machine and fails a test that tried one (tests/test_network_guard.py proves it).
- **Usage limits:** commit after every small finished change, keep the "Next step" line above current, and never start a Neon write, a migration or a push that a cut-off would leave half done.

## Guidance for later steps (recorded 2026-09-30)

**Added 2026-10-26 (review of Step 12):** the dataset's new location, `anamnesis-data/clinical_trials_history`, lists `phases`, `conditions`, `arm_groups` and `locations` tables, and its page does not say whether they are per version. Using any of them would be a post-test change: an ADR, a per-version check like ADR 0020's, and the Step 17 promotion gate, never part of the registered results. Nothing is built for it now.

Aakrisht's guidance from the Step 2 review. Each item is formalized with an ADR when its step starts; until then it is guidance, not a locked definition.

1. **Step 4: the population is decided point-in-time.** A landmark row exists only if the version effective at that landmark says INTERVENTIONAL. This covers the 7,409 trials whose study type changed between versions. (Step 2's counts use each trial's latest version, which is right for the spike only.)
2. **Steps 4 and 14: do not rely on the registry's UNKNOWN status**, since it can appear without a new version. Apply the registry's own rule from versioned fields instead: an open trial whose completion date has passed and whose status has not been verified for 2 years is treated as unknown, and censored at its status verified date. Use the same rule offline and live.
3. **Step 7: evaluate the new `interventions` config.** If it is per version, intervention type becomes a candidate feature, adopted through an ADR.
4. **Step 7: individual sponsors fall back to the class-level rate** (Aakrisht, 2026-09-30, Step 3 instruction). The warehouse stores no name or key for an individual sponsor (class INDIV, and, under ADR 0012, a person's name with a degree title under another class), so the sponsor track record feature uses the smoothed class-level early-stop rate for them, and their prior-registration count is not computed per person.
5. **Step 7: sponsor renames are aliases, not new sponsors** (Aakrisht, 2026-09-30, Step 3 review). When the registry renames a trial's lead sponsor without a new version (the Step 3 parity sample found two, for example Endo Pharmaceuticals to "Endo USA Inc., a Keenova Therapeutics Company"), names that replace each other on the same trial are treated as aliases of one sponsor, so a rename does not start a new track record. Formalized with an ADR in Step 7.

Added on 2026-10-07, from Aakrisht's review of Steps 4 and 5:

6. **Step 7: enrollment type joins the amendment family.** The enrollment count is a target while its type is ESTIMATED and the number enrolled once it is ACTUAL (`docs/eda.md`, finding 4). The target change is computed only while the count is ESTIMATED, and "enrolled below the first target" is its own signal once it is ACTUAL.
7. **Step 7: every date-based feature is computed at calendar-month precision,** so that the 2017 change in the registry's date precision (month through 2016, mostly day afterwards) cannot become a signal.
8. **Step 10: sponsor class enters M2 and M3,** so that each rung of the ladder contains the one before: M0 sponsor class, M2 plus design, M3 plus amendment signals, M4 plus everything else. To be recorded as an ADR in Step 10 (it changes Section 9).
9. **Step 11: the pre-registration discloses** that the COVID hypothesis came from descriptive aggregates of the stress-test period (`docs/eda.md`, section 7).
10. **Step 14: the content hash covers the submitted status,** not the registry's computed UNKNOWN, so that a record the registry flips to UNKNOWN without a new version does not hash as a new version. Implemented at the start of Step 14 with its ADR; it changes the Step 3 contract and needs a warehouse rebuild.

Added on 2026-10-07, from Aakrisht's review of the follow-up:

11. **Step 9: M1's training weights use censoring curves by sponsor class,** fitted on its own training rows, so that training and evaluation make the same assumption (ADR 0017).
12. **Step 9 starts with a diagnosis of the calibration shift,** before any model is compared: M0's 24-month calibration slopes are 1.458 and 1.490 with labels as of each origin (they were 1.217 and 1.320 with hindsight labels). Start with whether the censoring of lapsed trials as of the origin explains it. Diagnosis only, no fix yet.

Added on 2026-10-10, from Aakrisht's review of Step 7:

13. **Step 14: intervention types join the canonical version schema,** with a parity test between the dataset path and the API v2 path (ADR 0020).
14. **Step 6: the labeling batch runs once per development session,** in the background; it stops at the provider's daily limit. When the sample reaches 10,000, Step 6 is finished as specified.

Added on 2026-10-10, from Aakrisht's review of Step 9:

15. **Step 10: model differences come with a paired bootstrap** (the same resampled trials for both models), including M4 against M1 at registration.
16. **Step 10: calibration is reported by registration year and by sponsor class,** including the small classes where M1 overpredicts about twofold, and those tables are used to recommend a calibration remedy. Recommend only; none is applied.
17. **Step 10: every run is logged to DagsHub.** Development origins only; the lock stays.
18. **Analysis that informs a modeling decision ends on 2018-01-01,** also inside a diagnosis: the later-fate table of the calibration diagnosis was cut there (Section 10).

Added on 2026-10-19, from Aakrisht's review of Step 10:

19. **Step 11: one job per origin and per comparison pair, all from one clean commit** recorded in every result file.
20. **A job expected to pass an hour is estimated and proposed first,** except the jobs of Step 11 under item 19.
21. **The locked test waits for Step 6,** so that the operational and scientific results use the final labels.
22. **Step 6: the Windows scheduled task "TrialPulse labeling batch" runs the batch daily** (since 2026-10-19; it replaces item 14's batch once per session). When the sample reaches 10,000, Step 6 is finished as specified and the task is removed. Done: the sample was complete on 2026-10-21, Step 6 was finished and the task removed that day.

Added on 2026-10-31, from Aakrisht's review of Step 13:

23. **Step 17: the replay scores with a model fitted as of its start** (origin 2023-01-01, under ADR 0016's rules, with its own sponsor priors), never the served champion: it was trained on outcomes through 2026-09-25, so its replay scores would be in-sample. The replay's 79 weekly scorings get a cost estimate first, under the one-hour rule.
24. **Steps 15 and 16: the API and every dashboard page that shows a score carry the "outside the validated range" flag and the reason codes,** and say that flagged scores (21% of those served at the cutoff) ran above the observed risk in development.
