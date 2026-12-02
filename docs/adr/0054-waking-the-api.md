# 0054. Waking the API: retries the viewer can see

- Date: 2026-11-01
- Status: **Accepted.** Decided by Aakrisht on 2026-11-01 (Step 16 decision 3: option a, with no keep-alive workflow).
- Amended 2026-12-02 (decided by Aakrisht): a keep-alive outside this repository opens the dashboard every 6 hours (see "Amendment of 2026-12-02").
- Refines SPEC.md Section 13 ("It calls the API only and handles API cold starts gracefully") and ADR 0049.

## Context

Two waits can stack on a first visit. A Hugging Face Space that slept restarts its container: while it starts, a request fails to connect or gets a 502, 503 or 504 from the platform's proxy. Then, while Neon wakes, the API itself answers 503 with `Retry-After` and its notice (ADR 0049). The dashboard on Streamlit Community Cloud sleeps when idle too.

## Decision

1. **One API client for every page.** Each attempt has a 30-second timeout. Connection errors, timeouts and 502, 503 and 504 answers are retried, as is 429; a `Retry-After` header sets the wait (at least 1 and at most 60 seconds), otherwise the wait grows 5, 10, 20 then 30 seconds. All attempts of one request stop within about 3 minutes.
2. **The wait is visible.** While it waits, the page says why and when it retries: the API service is starting (it sleeps when idle), or the database is waking up, or too many requests. A 503 that carries the API's notice comes from the database; any other failure comes from the service.
3. **`/health` first.** The first request of a viewer's session goes to `/health`, which never touches the database (ADR 0049), so the service's start and the database's wake are told apart and waited for in turn.
4. **After the limit,** the page says in plain words that the API did not answer and offers a "Try again" button. It never shows a traceback, and the notice, the attribution and the disclaimer stay on the page.
5. **Answers are cached for 15 minutes** in the dashboard's process, so moving between pages does not call the API again; failures are never cached.
6. **No keep-alive workflow.** Nothing calls the API on a schedule.

## Alternatives

- **One attempt, then the message and a button:** the simplest client, but nearly every first visit after an idle period fails once.
- **The same client plus a scheduled workflow that calls `/health` so the Space never sleeps:** no Space cold start, but one more workflow to own, and it does nothing for the dashboard's own sleep.

## Consequences

- A first visit after a long idle period can take a minute or more, with the reason on screen.
- The dashboard is one client address for the API's rate limit (60 requests a minute, ADR 0049); the 15-minute cache keeps a demo's traffic well under it, and a 429 is waited out like a wake.

## Amendment of 2026-12-02: the dashboard kept awake from outside the repository

Decided by Aakrisht on 2026-12-02. That day a visitor met Streamlit's sleep page at https://trialpulse-demo.streamlit.app, and the app took 3 to 4 minutes to wake. Decision 6 changes: from 2026-12-02 a keep-alive outside this repository, a scheduled job in Aakrisht's private repository that already keeps his DocAgent app awake, opens https://trialpulse-demo.streamlit.app every 6 hours. Unlike the scheduled `/health` call weighed above, it opens the dashboard itself, so it also keeps the dashboard's own app from sleeping. This repository gains no workflow and no secret, and nothing in it calls the API or the dashboard on a schedule.

Each visit of the keep-alive also wakes the API on Render and the database on Neon until they idle again. An estimate, not a measurement, from the free-plan facts the project already records: Render's free instance spins down after 15 minutes without traffic, and a workspace has 750 free instance hours a month (docs/deploy.md); Neon's free compute suspends after 5 minutes without a query (ADR 0072), and a compute kept awake all month would use its 100 compute-unit hours by day 16.7 (ADR 0049). Four visits a day keep the API up for about 15 to 20 minutes each, 30 to 40 hours a month, and the compute for about 5 to 10 minutes each, 10 to 20 hours a month, which at that rate is 2.5 to 5 compute-unit hours. The free plans absorb this beside the daily job and real visits.
