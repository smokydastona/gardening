# Illustration pilot report

**Status: NOT RUN.** No image has been generated, so no model comparison is claimed.

Blockers (verified 2026-11-29):

1. All 137 plants are `EVIDENCE_INCOMPLETE` (`reports/ILLUSTRATION_LIBRARY_STATUS.csv`): none has a
   human-verified taxon, filled diagnostic traits, two independent source hosts, or licensed
   reference photographs recorded as permitted for AI input. Supplying these is research and
   licensing work that must not be fabricated.
2. No `OPENAI_API_KEY` or `GEMINI_API_KEY` is available in the development sandbox. Generation
   may be dispatched from GitHub Actions where the `copilot` environment holds the secrets.

To run the pilot: complete evidence for five plants (a vegetable, herb, fruit, flowering
perennial and woody plant), then dispatch *Generate Illustration Candidates* for each provider,
review with `quality.comparison_sheet`, and record scores with `quality.score_candidate`.
