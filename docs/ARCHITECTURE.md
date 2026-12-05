# Architecture and decisions
## Invariants
Git repositories, issues, pull requests, decision records and versioned handoffs are authoritative. Conversation histories and retrieval indexes are auxiliary. Context packets identify task, scope, acceptance criteria, base/head revision, relevant source references, tests, unresolved findings and next owner. Never transfer secrets or unrelated project content. Agents work in isolated branches or sessions; the owner approves merges and major methodology changes.

Keep the independent review harness separate from this project. Consume its outputs read-only; no consumer pin, workflow, review policy or credential changes are required. The current opposite-family reviewer rule is not relaxed. With two eligible model families, reviewer family is determined by author family; routing primarily concerns implementation, model version and reasoning effort. Manual cloud handoff is the default until supported subscription-only dispatch is independently verified. No paid API or extra-usage fallback.


## Roadmap and gates
1. Design and disclosure review before first public push; owner approval before merge.
2. Separately approved cloud MVP: read-only archive aggregator and descriptive scorecards, run in each project's existing ephemeral cloud environment. No new CI jobs, credentials, schemas or schedules. Validate against independent hand counts.
3. Only if useful, add missing implementation telemetry with explicit consent; then advisory recommendations with abstention. No automated assignments. Keep actual choices and recommendations distinct.
4. Selective matched trials only when an important decision could change; use bounded subscription sessions, not additional CI experiments. Measure total retries, quota and owner reading/intervention effort.
5. Autonomous dispatch deferred until supported interfaces, benefit, atomic ownership, idempotency and approval are demonstrated. Contextual bandits are research-only until sufficient overlap, volume, stationarity and decision-specific power/precision justify them.
6. Local deployment documentation only; no speculative adapters, workers or service provisioning until explicit activation after hardware purchase.

Every project adopts explicitly, independently and reversibly. The initial advisory pilot should be a low-risk documentation-oriented project, chosen with owner approval. No project identifiers or real metrics belong in this public design. Model families, providers and hardware choices are replaceable; do not bind core policy to a specific vendor.
