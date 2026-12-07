# Coordination reliability

Status: proposed documentation only. This does not change how any project runs.

Use the existing [bounded collaboration handoff template](https://github.com/joshxinjie/cross-model-review/blob/55de727d20f5f127cb8be0afaaded7e8bb46818a/docs/collaboration/HANDOFF_TEMPLATE.md). Keep authority, ownership, and review independence in that template. For a handoff that needs independent verification, record three additional details in the approved project record:

- **Task and attempt.** Keep the same task ID across retries, assign a fresh attempt ID each time, and record which attempt is current.
- **Evidence and route.** Classify evidence as public, intended-public but not yet published, explicitly approved digest-only, or project-private. Record the specifically allowed recipient and route. If no approved route is accessible, report the blocker; do not send the evidence elsewhere.
- **Completion receipt.** Record the attempt, exact input revision, outcome and limitations, and an approved artifact reference or digest when applicable. The designated independent verifier confirms access and the exact evidence separately. A digest is a comparison value, not proof that the verifier can read the artifact.

## States

`requested → acknowledged → result ready → verified → closed`

An acknowledgment confirms the recipient received the request, not that execution started. Result ready is the executor's claim; verified means the designated verifier checked the required evidence for the current attempt. Close only after verification and any separate approvals. Mark a stalled transition as **blocked** with a reason, one named next-action owner, and the next checkpoint. Keep approval, supersession, and cancellation explicit: cancelled work cannot advance, and an older receipt cannot replace the current one.

A notification is not a launch, a launch is not a continuation of the same session, and neither proves the reviewer can read the evidence. Use the existing authorized session and one manual handoff if continuation is unsupported. An approved route must actually work for the recipient. A private branch is durable repository storage, not an ephemeral transfer; this proposal does not adopt it.

## Synthetic acceptance cases

| Case | Expected result |
| --- | --- |
| Current attempt, readable evidence | Independent verifier matches the attempt, input revision, and expected evidence, then records verified. |
| Executor reports success; evidence unreadable | Record the claim and keep verification blocked with one next-action owner. Never mark verified or closed. |
| Late receipt for a superseded attempt | Keep it for audit; do not advance the current attempt, even if the bytes match. |

If a future pilot is approved, compare false completions, manual owner actions, and repeated status requests separately against the baseline. Distinguish required approvals from avoidable relays. The pilot, automated dispatch, storage changes, and hardware-dependent work are out of scope.
