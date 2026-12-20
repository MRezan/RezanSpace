# Actions failure audit — 20 December 2026

The repository had 205 runs at the start of this review. Hourly publishing had
131 failures and 10 cancellations. Automation checks passed all 43 runs. The
other failures were two deployments and two single-topic publishing runs.
Cancelled and skipped runs are distinct from failed runs. All 135 failed-run
logs were retrieved and checked; transient GitHub API 502 responses during
retrieval were retried successfully.

## Changes

- Translation review retries now receive the rejected response and the exact
  invalid field, with instructions to use short verbatim evidence quotes.
  Previously the reviewer repeatedly invented the same quote or exceeded its
  length limit. Exhaustion identifies the scope, reason and field without
  logging draft text; incomplete drafts remain checkpointed. A real preview
  showed prompt-only repair still repeated invented quotes, so subsequent
  retries now constrain quote generation to bounded verbatim passages from
  each supplied packet using bounded integer references. Local lookup restores
  verbatim quotes and runs the same grounding validation. Long Unicode quote
  enums caused a Japanese request to take about 15 minutes; the native grammar
  now contains only small integer choices. Finding-specific
  schema branches also require nonempty evidence on both sides of a changed
  fact, or the appropriate side of an addition/omission. Grounded semantic
  rejections still block publishing.
- Source HTTP requests retry connection/timeouts and 429/500/502/503/504 three
  times. TLS failures fail immediately, each redirect still checks the host
  allowlist, and responses close even when streaming or validation fails.
- All workflow pip installs now have explicit download retry and timeout limits
  to address wheel download HTTP 504 failures.
- Browser dependency installation retries three times for runner DNS/package
  mirror outages, preserving a nonzero exit status when retries are exhausted.

- Image-model loading now retries Hub throttling and transient download errors,
  including errors wrapped by the model library. Authentication, TLS and model
  configuration errors still fail immediately.

- Trusted text-runtime exceptions retain their static reason (for example,
  context budget or model verification) instead of reporting only the class
  name. Arbitrary exceptions still expose only their class at the CLI boundary.

- Scoped repairs now regenerate the rejected heading as well as paragraphs.
  Translation repair packets exclude rejected translated quotes, which the
  small model was copying into its replacement. Approved sections remain intact.
  Safe scope/progress counters make long CPU reviews diagnosable.
- Translation body context now uses only reviewed English titles/headings.
  Rejected translated metadata is excluded from regeneration feedback. A
  culinary glossary for Japanese/Vietnamese distinguishes turkey/chicken and
  refrigeration/freezing; it does not apply to travel or other categories.
  The reviewer receives the same equivalences to prevent false species
  rejections. Rejected food sections translate each original sentence in
  order and reassemble paragraphs, reducing dropped ingredients/instructions.

## Historical failures and existing protections

Older runs also failed English-length constraints on translations, native JSON
inference, language/factual review, exhausted source feeds and stale live pages.
The current baseline already includes translation-specific schemas, lossless
paragraph rebalancing, per-section checkpoints, scoped factual repair, source
publisher fallback, and live page verification retries. Regression coverage for
these is retained. No evidence or language-quality gate has been disabled.
Inspection of the Italian checkpoint also confirmed real translation defects:
turkey was substituted with chicken and cooking instructions were omitted.
The quality gate must reject these; an invalid reviewer response previously
prevented the scoped correction path from receiving a grounded rejection.

A publisher with no fresh approved evidence still cannot safely generate a new
article. Persistent external outages and rejected model output must remain
visible failures rather than being reported as successful publication.

## Validation

Python automation suite: 126 tests passed, including new regression cases for
review-response repair, bounded source retries, TLS/redirect protection and
browser install recovery/exhaustion. Node transport, live verification and SEO
export gate suites: 12 passed. Additional category, article presentation, sitemap and multilingual build/backend
suites passed locally. PHP publishing recovery and 36 Firebase checks passed.
Recovery previews reuse main run 50563199159 to verify the changed reviewer
against the failed checkpoints. The latest preview and CI outcome are linked
in [PR #1](https://github.com/MRezan/RezanSpace/pull/1); unit tests
cannot guarantee future model output or external service availability.
