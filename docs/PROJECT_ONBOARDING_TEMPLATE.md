# Coordinator onboarding template

**Status:** proposed documentation. Filling this out does not authorize execution, publication, monitoring, or adoption.

Start with one project, one coordinator and one named deputy. Use the [coordination reliability guide](COORDINATION_RELIABILITY.md) and its pinned handoff template for authority, ownership and independent review. Use the [coordinator playbook](COORDINATOR_PLAYBOOK.md) for the routine. Leave unknown fields blank and block the affected step, not unrelated work.

| Field | Record before opting in |
| --- | --- |
| Scope and authority | Repository or authoritative record, permitted workstreams, coordinator, deputy, approval owner, and who can publish or merge. |
| Coverage | Approved channels or records, exact read route, check cadence or event scope, primary owner inbox, and sources not covered. |
| Evidence and permissions | Allowed evidence classes, recipients, storage/transport, independent verifier, and checks required before any disclosure. |
| Review and readiness | Exact-head checks and finding dispositions, independence, draft-to-ready gate, merge gate, and any separate budget approval. |
| Handoff and fallback | Current task and attempt, intended recipient, expected outcome and checkpoint, permitted fallback, stop condition, and what a receipt proves. |
| Operating limits | Budget ceiling, existing schedules to reuse, escalation criteria, rollback owner and how to stop the route. |

## Record an action

Copy the pinned handoff record, then add the check cutoff, source event time, next expected evidence, exact current revision/attempt, owner-facing action (if any), and checked/unknown states. Keep separate timestamps for destination readback, acknowledgment, execution, independent verification and closure. For revisions, record whether the check compared exact bytes, matching content, or only the substance. Classify the outcome as action, suppressed with reason, pending, blocked, or unknown.

## Verify the smallest useful scope

Before an approved project opts in, verify a visible read, a permitted send and readback in the actual destination separately. If historical coverage or the recipient's access cannot be checked, label it unknown. Do not substitute a provider, expand access, add polling or send a synthetic test into a live channel without approval.

Desk cases below use fictional revisions and do not test a live route.

| Case | Expected disposition |
| --- | --- |
| A request appears in the intended inbox, with no reply | Delivery verified; acknowledgment and execution unknown. |
| A reviewer cannot open the artifact | Block verification. Try one authorized fallback if available; otherwise name the blocker and stop. |
| A review binds revision A; revision B is now current | Retain A for audit; no readiness notice for B until applicable delta and check gates are met. |
| Two sources describe the same still-gated action | Keep both observations; do not duplicate the action or ask the owner for a decision not yet due. |
| A result on current revision B has independent evidence, passed checks and required approvals | Record verified, then close only when the authoritative record shows the required final state. |

Review these cases independently. Record a bad or missed recommendation as well as a correct one; silence is not automatically a pass. Approve implementation or project rollout separately.
