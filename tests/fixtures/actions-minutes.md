## Actions use in example/synthetic, runs created 2030-01-01 to 2030-01-31

12 runs, 6 jobs (every attempt; 2 from re-runs; 1 failed, cancelled or timed out; 1 skipped).

| Workflow | Jobs | Measured min | Estimated billed min | Jobs without timestamps |
|---|---|---|---|---|
| Example review | 4 | 2.1 | 4 | 1 |
| Example checks | 2 | 0.5 | 1 | 0 |
| **Total** | 6 | 2.6 | 5 | 1 |

<details><summary>Per job</summary>

| Workflow | Job | Jobs | Measured min | Estimated billed min | Without timestamps |
|---|---|---|---|---|---|
| Example review | Review | 3 | 2.1 | 4 | 1 |
| Example checks | Check | 2 | 0.5 | 1 | 0 |
| Example review | Publish | 1 | 0.0 | 0 | 0 |

</details>

- *Measured*: job start to end. *Estimated billed*: each job rounded up to a whole minute, as GitHub bills hosted runners; not an invoice.
- Jobs without timestamps are counted, not estimated.
- **Incomplete**: the API listed 3 more runs than it returned (filtered lists stop at 1,000); use a shorter window.
- Not a standard Linux runner (multipliers not applied; check by hand): windows-latest
- Not covered: model provider costs (subscriptions, API credits).
- Account `synthetic` (billing API): 25 of 100 included minutes used this cycle; 2 paid.
