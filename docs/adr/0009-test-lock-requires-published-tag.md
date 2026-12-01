# 0009. Test lock: the prereg-v1 tag must also be on origin

- Date: 2026-09-23
- Status: Accepted (requested by Aakrisht in the review of PR #1 on 2026-09-23). Extends ADR 0004. The tag GitHub serves was re-created on 2026-11-30, so it is not the tag object the results record: see ADR 0086.

## Context

ADR 0004 unlocks the locked origins only with an annotated `prereg-v1` tag on a completed registration that is an ancestor of HEAD. A tag that exists only locally proves nothing to anyone else: it could be created, moved or deleted after a test result was seen, and nobody outside the machine could tell. The point of pre-registration is that the predictions are public before any locked result exists.

## Decision

The lock adds a fifth condition: `prereg-v1` must also exist on the remote `origin`, as the same annotated tag object as the local tag, pointing at the same commit. The harness checks it with `git ls-remote --tags origin`: `refs/tags/prereg-v1` gives the tag object, and the peeled `refs/tags/prereg-v1^{}` entry gives the commit (it exists only for annotated tags). Requiring the same tag object means the hash recorded with the results is the one that was published. The run is refused, and the failed condition named, when:

- the tags on origin cannot be listed (no origin, or no network);
- origin has no `prereg-v1`;
- origin's `prereg-v1` is a lightweight tag;
- origin's `prereg-v1` points at a different commit;
- origin's `prereg-v1` is a different tag object at the same commit (the tag was re-created after publishing).

The unlock record gains the remote's name, and it is stored with the results together with the tag and commit hashes (ADR 0004). The code only reads git state; it never pushes or creates tags. Tests use local bare repositories as origin.

## Alternatives

- **Local tag only (ADR 0004 as it was).** Simpler and works offline, but the registration is not provably public before the run.
- **Check the GitHub API for the tag.** Ties the lock to GitHub and needs a token; `git ls-remote` works with any remote.

## Consequences

- Unlocking needs network access to origin at evaluation time.
- Step 11 must push the tag (`git push origin prereg-v1`) before unlocking. The push timestamp on GitHub is public evidence of when the registration was made.
- When this branch is merged, ADR 0009 is added to the Amendments section of SPEC.md, next to ADR 0004.
