# FatoVia Watchdog

Cloudflare is an independent clock for the existing GitHub publisher, not a second
publisher. The GitHub recovery workflow and the Worker both run `supervise` from
`watchdog/src/index.mjs`. The primary `publish.yml` schedule is unchanged.

- Cloudflare ticks at :20, :25, :30, :35 and :40 in the five existing BRT windows
  (08h, 11h, 14h, 17h, 20h). Both Wrangler configurations are equivalent.
- The same read-only recovery rule checks a pinned branch, publication switch,
  run history, reservations, slot and quota. It recognizes the daily reviewed
  Muse receipt matching the edition and revision. This is a dispatch signal,
  not a second review or publication authority. The existing publisher retains
  exact media, evidence, branding, time, retry and Meta authorization checks.
- Both supervisors may request a run under a race. Neither contacts Meta; the
  single `fatovia-state` concurrency group, persisted final checkpoint before
  `media_publish` and reconciliation of uncertain deliveries prevent duplicate posts.
- Legacy Reel/Carousel authorship and editorial repair are not called by this
  Worker. Manual lab entries and the reviewed Reel continuation remain available.
- No public route or Meta credential. Cloudflare uses the existing scoped
  `GITHUB_TOKEN` binding and only dispatches `publish.yml` on `main`.
  `WATCHDOG_MODE=observe` disables dispatch. GitHub derives the publication switch
  from the repository variable and uses its job token.

## Verification

`node --test watchdog/test.mjs` replays the missing 14h trigger against actual Muse
receipt records and mock GitHub transport. The Python suite
(`python -m unittest discover -s tests -p test_publication_failure_replay.py`)
executes the original publisher against simulated Meta, including a lost
response after acceptance and a restarted second runner.
