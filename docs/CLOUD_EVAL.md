# Offline cloud evaluation

Run the evaluator in the project's authorized cloud environment, with Python 3.10 or later and Git 2.46 or later. It reads Git objects and optional existing exports and writes its report to stdout. It needs no third-party Python dependencies. The project checkout can be bare or have local changes. Its source commits and blobs must already be available locally. Keep reports private, including archive filenames, revisions, PR numbers, model identities, and numerical results.

```sh
python /path/to/adaptive-agent-engineering/cloud-eval.py \
  --repo /path/to/project \
  --format markdown
```

The default format is JSON. Omit date and PR filters to summarize the available archive history. For an inclusive window, supply `--since YYYY-MM-DD`, `--until YYYY-MM-DD`, or both. Use `--pr NUMBER` repeatedly to limit the report and include a round count for PRs with no eligible records. Date filtering uses the archive filename date. Actions and actual billing windows have their own dates and use different reporting bases.

## Git inputs

| Option | Source |
|---|---|
| `--archive-ref` | Full local Git ref, default `refs/remotes/origin/reviewer/archive` |
| `--trusted-ref` | Owner-controlled decision log revision, default `refs/remotes/origin/main` |
| `--decision-log` | Repo-relative log path, default `reviews/decisions.md` |
| `--branch-log PR=REF` | Optional proposed decision log for a single PR, repeatable |
| `--head PR=REF` | Optional comparison revision for a single PR, repeatable |

Select the trusted ref explicitly if the project uses a different trusted branch. The CLI uses the committed Markdown decision table at that revision. It ignores working-tree contents. Use immutable revisions for the logs and comparison heads and retain the archive revision and export digests in private when reproducing results. The archive is listed and read from one resolved commit. A shallow archive history is unknown.

## How to read the report

- **Rounds** are the count of completed PR review records in the selected window. The unfiltered count follows `review_harness/rounds.py::prior_reviews` at the recorded upstream commit. It uses the Git history of additions under `reviews/` and reads each eligible basename once at the archive tip. A unique filename from a force repeat counts even if the reviewed SHA is unchanged. Response filenames, project filenames, envelopes with the `meta.invalid` key, envelopes without a review, and non-PR review scopes are excluded. Missing review scope defaults to PR. Missing or malformed required review data makes the affected round count and corpus totals unknown. An absent archive ref gives an explicitly requested PR zero rounds under the upstream convention, with unknown corpus totals and a visible `absent` source status. This count describes the local snapshot and does not establish freshness.
- **Executions** show archived valid reviews and explicitly invalid envelopes separately. Retries are `attempts - 1` where recorded, across those two groups. Unarchived failures and input-limit refusals before a record was written are outside the observable corpus. A field-level subtotal called `observed` covers available values only. A missing field or an unknown relevant envelope makes the corresponding total unknown. Token totals are counts emitted by the harness.
- **Findings and decisions** count the entries of each valid review's findings list. Unknown or duplicate finding IDs remain unmapped while the round still counts. Decisions are joined on filename and finding ID in the existing harness table. Identical rows do not multiply counts. Trusted rows classify confirmed outcomes. Distinct trusted outcomes or unrecognized outcomes for one finding are ambiguous. Branch-only rows are provisional, including when they disagree with a confirmed decision. Missing or malformed logs yield unknown decisions where the log is needed. A well-formed trusted log with no matching row yields `unanswered`. Decision buckets count observed findings, so inspect `unknown_records` and the source statuses before using them as denominators. Verdicts and dispositions are descriptive.
- **Coverage** includes the partial-coverage flag, the number of dropped or truncated context items, and the presence of input and retry input-limit diagnostics. Missing telemetry is unknown. A coverage flag or marker alone cannot establish how much material the reviewer covered. With `--head`, compare the archived reviewed revision with a supplied revision by exact equality. A different revision can be an earlier or unrelated head. The comparison does not infer ancestry.
- **Provenance** includes resolved Git commits, the content digests of logs and exports, the observation window, and the pinned upstream counting and minutes rules. JSON uses `null` for unknown. Report ordering is deterministic for the same inputs. Missing or malformed sources appear in a successful report so other evidence remains available. Command-line errors return a nonzero exit status.

## Actions minutes and actual billing

Pass a previously exported Markdown report from the pinned upstream `review_harness.minutes` command with `--minutes-report PATH`. The parser requires its complete table structure, date format, reconciled totals and recognized notices. Exports with ambiguous table delimiters or an unfamiliar format are reported as malformed. The evaluator reports the observed measured time, observed rounded estimate, missing timestamps and runs, and whether the export flagged nonstandard runner labels. An upstream `now` end date is recorded as an open endpoint. Estimates do not apply runner billing multipliers. If the export includes account allowance, that is reported at account-cycle scope.

Actual project billing is unknown by default. To report an actual billed-minute figure from an independent record, supply all four options together.

```sh
python /path/to/adaptive-agent-engineering/cloud-eval.py \
  --repo /path/to/project \
  --minutes-report /path/to/existing-actions-export.md \
  --actual-billing-record /path/to/independent-billing-record \
  --actual-billed-minutes 7 --actual-since 2030-01-01 --actual-until 2030-01-31
```

The CLI hashes the billing record and labels the total as operator-supplied. The operator transcribes the minutes and period because official records can have different formats and attribution. The tool cannot verify that transcription or attribute account-wide data to a project.

## Offline tests

```sh
python -B -m unittest discover -s tests -v
```

Tests build synthetic Git repositories and compare hand-counted results. When a local checkout of the pinned upstream commit is already available, set `CROSS_MODEL_REVIEW_CHECKOUT=/path/to/pinned-checkout` to enable direct reference checks. Three real-project comparisons against independent hand counts remain pending individual project opt-in.
