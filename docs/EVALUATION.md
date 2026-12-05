# Evaluation and cloud MVP
## Minimal deliverable
A single-command, read-only aggregator operating on a project's existing review archives, decision records and review harness minutes tooling. Reuse existing fields: model/reviewer identity, harness revision, attempts, token counts where available, invalid output, adjusted verdict, partial coverage and input limits. No cross-repository credentials; each project runs its own copy under existing permissions. Combine counts privately only with authorization. See the [offline evaluator usage guide](CLOUD_EVAL.md).

Report review counts, retries, invalid runs, findings and decision counts, rounds per PR, context coverage gaps and estimated minutes. Match the upstream rounds counting rules: exclude response records, project-scope reviews, invalid envelopes and envelopes without a review; count each archive record once by archive filename. Preserve invalid attempts as separate diagnostic counts. Label partial coverage and input limit explicitly, not as evidence of complete review. Report estimated billed minutes separately from independently supplied actual billing records. Deduplicate using stable record identity; preserve exact source revision, observation window, counting rule version and missingness. Never impute missing data as zero. Report ambiguous decisions separately; acceptance/rejection is a subjective proxy, not ground truth. Do not rank implementers using reviewer-only data.


## Acceptance tests
- One offline command reproduces independently hand-checked counts for three explicitly opted-in projects, each checked in its own authorized environment.
- Synthetic fixtures cover invalid/response records, duplicates, malformed archives, missing fields, partial coverage, input limits, repeated reviews, stale revisions and conflicting decisions.
- Estimated versus actual billing is labeled; absent actual billing is unknown.
- No writes, external API calls, new CI usage, secrets, new schedules or private data in public outputs.
- Counts and limitations are reproducible at the same input snapshot; failure/unknown states are explicit.

## Evaluation methodology
Separate reviewer and implementer profiles; stratify by task risk, category, complexity, model version, effort, harness and environment when evidence supports it. Report denominators, uncertainty, coverage and recency; pool cautiously and abstain for sparse strata. Objective acceptance tests and independently verified defects take priority. Delayed regressions count only with supported attribution. Review acceptance, merge and verdict are not correctness labels. Passive observations do not establish counterfactual superiority; use selective randomized matched trials with identical inputs, protected held-out tests, predeclared endpoints and blinded adjudication where feasible. Track cost, latency, rework and owner intervention separately from quality; safety and quality are hard gates. No fabricated quota precision. New model configurations are challengers, not automatically promoted. A model's correlated missed defects with the author and incremental detection value must be assessed before any future change to reviewer eligibility.
