# Coordinator playbook

**Status:** proposed documentation. It describes scoped practices, not a promise of automation or approval to change a project. Start with the [onboarding template](PROJECT_ONBOARDING_TEMPLATE.md) and reuse the [coordination reliability guide](COORDINATION_RELIABILITY.md).

## Run the existing check

1. Read the authoritative project record and the approved discussion roots. Cover from the last successful cutoff with the project's agreed overlap. Read replies and exhaust relevant pages. Record the actual cutoff; if a read is incomplete, keep the previous successful cutoff for that source.
2. Reconcile open obligations against the expected next outcome, not general activity. Verify the live revision, applicable tests, independent findings and dispositions, conflicts, and approvals. Draft-ready, merge-ready and merged are different states. A child PR merged into a research branch is not a merge to the default branch.
3. Assign one next-action owner. An exact project decision with prerequisites met goes to the owner; a review or implementation follow-up belongs with its assigned agent. Report a blocker through the approved route only if someone can act on it. Do not reopen a resolved decision or dispatch an already-assigned task.
4. Check authoritative state again before using a fallback or recommending a decision. Deduplicate both the source event and the underlying action by task, attempt, revision, stage and action. Record why a duplicate or stale notice was withheld.

## Keep evidence separate

| Evidence | What it establishes |
| --- | --- |
| Sender accepted the message | The sender accepted it, not that it reached the intended destination. |
| Message read back at destination | Visible there, not that a person or agent saw or acted on it. |
| Applicable explicit reply | Acknowledgment, not authorization, execution or independent verification. |
| Execution evidence on exact inputs | A bounded observed result; reported success alone is not independent verification. |
| Exact independent check and final authoritative state | Only the properties and scope checked; close after the separate required gates. |

A matching digest can verify comparison values but not artifact access or semantic correctness. A changed head, attempt, check, approval or scope can invalidate an earlier readiness recommendation. When verifying published content, compare the final content to the approved content where applicable and report any base integration or unverifiable difference.

## Recover without creating a second workflow

If a supported route fails, record the blocked step and its owner. Use at most one already authorized fallback after checking that the action is still needed. Read it back at the intended destination; stop if it cannot be verified. A manual relay is a transport step, not owner approval or proof that the session started.

Scoped reads, destination readback, exact-head reconciliation and manual recovery have been demonstrated in configured cases. Coverage across projects, automatic wake, cross-provider session continuation, unattended artifact transfer and end-to-end timing are conditional or unverified. Do not infer them from a visible post. Report observed opportunities, pending and unknown separately; an empty interval is not full coverage. Distinguish required owner approvals from genuinely avoidable intervention. Do not claim a service level or time saved without evidence.
