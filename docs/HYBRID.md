# Deferred hybrid deployment
ADR: cloud-only today; local backend deferred. No always-on personal device, new hosting, hardware purchase or speculative implementation is required. Preserve Git as authoritative state, human merge, current independent review and no paid fallback. Future optional local execution must not impair cloud operation when offline. Hardware, models, quantization, inference runtime and orchestration products must be revalidated at activation; no current product choice is a commitment.


## Activation checklist (owner approval required)
1. Confirm a suitable always-on host is available and obtain explicit owner activation approval; reassess demand, actual model capability, memory, storage, energy, depreciation and maintenance. Compare supported local inference and coding/orchestration tools against native cloud options; select at most one coordination authority.
2. Document actual backend capabilities and supported authentication, licenses and provider policies. Define an adapter only against real backends; unsupported submit/status/result/cancel/availability operations are explicit. Record full model, version, quantization, runtime, harness, context and tool configuration as a distinct candidate.
3. Secure private endpoints, least privilege, project ACLs, isolated worktrees and credentials, resource caps, memory headroom and concurrency. No public inference endpoint or credential material in prompts/logs. Retrieval index is rebuildable and project-scoped, with revision and source provenance.
4. Validate atomic ownership, fencing tokens, idempotent result publication, bounded retries and recovery: kill worker mid-job, expire/reclaim lease, reject stale writes, verify no duplicate publication and cloud workflow continuity. Test rollback and restore.
5. Run protected matched benchmarks with objective tests, compare full execution configurations and include local resource cost, escalations and owner effort. Start with reversible triage, extraction and preliminary review; implementation requires validated capability and opt-in. Do not substitute local models for current mandatory review. Future final reviewer eligibility requires competence, complementary defect detection (including correlated misses), and separate reviewed owner-approved governance change.
6. Pilot low-risk work, measure net utility, promote gradually only with evidence, and preserve manual/cloud fallback without paid APIs. Roll back independently per project. No automatic hardware or paid resource procurement.

## Persistent execution environment (proposed supplement)

Status: documentation proposal only; not adopted or activated. P0–P4 below are subphases of [architecture roadmap step 6](ARCHITECTURE.md#roadmap-and-gates), subject to the activation checklist above. Cloud/manual operation remains the default.

- Apply activation steps 1–2: evaluate native interfaces and existing control planes before adapters; select one runtime dispatch authority per task/session and one coordination authority. Verify atomic claims under step 4; issue assignment alone is not proof. Preserve independent opposite-family review and human merge approval.
- Before unattended execution, verify supported authentication, licensing, automation terms and billing. Mandatory reviews take priority; only owner-authorized spare capacity with measurable stop conditions may be used. Stop unattended dispatch if quota or billing cannot be verified. No paid fallback.
- Extend step 3 with enforced native sandboxes, separate administrative and agent identities, no agent privilege escalation or agent modification of enforced policy/tool binaries, and distinct execution trust boundaries for untrusted browsing/GUI versus privileged or credential-bearing workloads. Browser profiles alone are not isolation. Enforce appropriate network restrictions, protect credentials, encrypt backups and require human approval for sensitive actions. No public endpoints or unrestricted execution.
- Evaluate supported lifecycle controls first. Under step 4, verify graceful stop, task-owned cleanup, protection of shared resources and pending approvals, preservation of resumable records and reconciliation before retry. GUI access is attended and exclusive initially; greater autonomy requires separately approved enforcement and validation.
- Extend step 4 tests to interruption, network loss, restart, emergency stop and restore; record supported and unsupported operations, version provenance, resource limits and update policy. Follow [coordination reliability](COORDINATION_RELIABILITY.md) for distinct dispatch, acknowledgement, execution, verification, delivery and completion evidence.
- Under steps 5–6, only after a measured gap and separate approval, evaluate minimal adapters or optional model-assisted routing. Model outputs are advisory until evaluated and policy-validated. Deterministic/manual paths must work without the model. Preserve existing reviewer eligibility and governance.

### Proposed phase exits

- P0: independent architecture and disclosure review of exact proposed content and publication metadata before any public push; owner approval before merge.
- P1: secure interactive baseline; tested recovery, restore and emergency stop; observed usage within review budget.
- P2: bounded existing-interface evaluation; one authority selected; unsupported operations recorded.
- P3: isolated browser/GUI pilot; cleanup and adversarial tests passed; no unattended GUI by default.
- P4: measured gaps only, separately approved and independently tested; reversible project-by-project adoption.

No product selection, deployment settings, private integration names, operational evidence, hardware procurement, infrastructure implementation, CI changes or activation are authorized. Public examples must be synthetic. Apply [security and publication policy](SECURITY.md) to the complete diff, branch and commit metadata, PR body and history before any public push. Concrete runbooks and real validation records remain private.
