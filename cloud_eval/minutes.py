"""Parse the pinned harness's existing Actions minutes Markdown export."""

from collections import defaultdict
from decimal import Decimal
import hashlib
import re

from .report import iso_day


COUNT = r"(?:0|[1-9][0-9]*)"
MEASURED = rf"{COUNT}\.[0-9]"
DAY = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
HEADER = rf"## Actions use in [A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+, runs created ({DAY}) to ({DAY}|now)"
RUNS = (rf"({COUNT}) runs, ({COUNT}) jobs \(every attempt; ({COUNT}) from re-runs; "
        rf"({COUNT}) failed, cancelled or timed out; ({COUNT}) skipped\)\.")
WORKFLOWS = "| Workflow | Jobs | Measured min | Estimated billed min | Jobs without timestamps |"
JOBS = "| Workflow | Job | Jobs | Measured min | Estimated billed min | Without timestamps |"
NOTES = (
    "- *Measured*: job start to end. *Estimated billed*: each job rounded up to a whole minute, as GitHub "
    "bills hosted runners; not an invoice.",
    "- Jobs without timestamps are counted, not estimated.",
)
INCOMPLETE = (rf"- \*\*Incomplete\*\*: the API listed ({COUNT}) more runs than it returned "
              r"\(filtered lists stop at 1,000\); use a shorter window\.")
OTHER_RUNNERS = "- Not a standard Linux runner (multipliers not applied; check by hand): "
NOT_COVERED = "- Not covered: model provider costs (subscriptions, API credits)."
ACCOUNT = r"- Account `[A-Za-z0-9-]+`"
ALLOWANCE = (rf"{ACCOUNT} \(billing API\): ({COUNT}|None) of ({COUNT}|None) included minutes used this cycle; "
             rf"({COUNT}|None) paid\.")
UNAVAILABLE = rf"{ACCOUNT} allowance: unavailable \(the billing API did not return it\)\."


class Lines:
    def __init__(self, text):
        self.lines = text.split("\n")
        self.pos = 0

    def peek(self):
        return self.lines[self.pos] if self.pos < len(self.lines) else None

    def take(self, pattern):
        line = self.peek()
        match = re.fullmatch(pattern, line) if line is not None else None
        if match is None:
            raise ValueError("unexpected minutes report line")
        self.pos += 1
        return match.groups()

    def expect(self, *lines):
        for line in lines:
            self.take(re.escape(line))


def read_table(lines, names):
    # Workflow/job labels may contain spaces. A literal pipe is ambiguous in this upstream format.
    pattern = r"\| " + r" \| ".join([r"([^|\r\n]+)"] * names + [f"({COUNT})", f"({MEASURED})",
                                                                   f"({COUNT})", f"({COUNT})"]) + r" \|"
    rows = {}
    while (line := lines.peek()) is not None and line.startswith("| "):
        if names == 1 and line.startswith("| **Total** |"):
            break
        row = lines.take(pattern)
        key = row[:names]
        if key in rows or any(not label.strip() for label in key):
            raise ValueError("duplicate or empty minutes table label")
        rows[key] = usage(*row[names:])
    return rows


def usage(jobs, measured, estimated, unknown):
    jobs, estimated, unknown = int(jobs), int(estimated), int(unknown)
    if unknown > jobs:
        raise ValueError("unknown jobs exceed job count")
    return jobs, Decimal(measured), estimated, unknown


def reconcile(parts, total):
    for column in (0, 2, 3):
        if sum(row[column] for row in parts) != total[column]:
            raise ValueError("inconsistent minutes totals")
    # Each displayed value is independently rounded to one decimal.
    difference = abs(sum(row[1] for row in parts) - total[1])
    if difference > Decimal("0.05") * (len(parts) + 1):
        raise ValueError("inconsistent measured duration")


def parse(text):
    lines = Lines(text)
    since, until = lines.take(HEADER)
    first = iso_day(since)
    if until != "now" and iso_day(until) < first:
        raise ValueError("reversed minutes window")
    lines.expect("")
    runs, jobs, rerun, failed, skipped = map(int, lines.take(RUNS))
    lines.expect("", WORKFLOWS, "|---|---|---|---|---|")
    workflows = read_table(lines, 1)
    total = usage(*lines.take(rf"\| \*\*Total\*\* \| ({COUNT}) \| ({MEASURED}) \| ({COUNT}) \| ({COUNT}) \|"))
    lines.expect("", "<details><summary>Per job</summary>", "", JOBS, "|---|---|---|---|---|---|")
    by_workflow = defaultdict(list)
    for (workflow, _), row in read_table(lines, 2).items():
        by_workflow[(workflow,)].append(row)
    if jobs != total[0] or max(rerun, failed, skipped + total[3]) > jobs or set(workflows) != set(by_workflow):
        raise ValueError("inconsistent job counts")
    reconcile(list(workflows.values()), total)
    for workflow, row in workflows.items():
        reconcile(by_workflow[workflow], row)
    lines.expect("", "</details>", "", *NOTES)
    missing = 0
    if (lines.peek() or "").startswith("- **Incomplete**"):
        missing = int(lines.take(INCOMPLETE)[0])
        if not missing:
            raise ValueError("invalid missing run count")
    other_runners = (lines.peek() or "").startswith(OTHER_RUNNERS)
    if other_runners:
        lines.take(re.escape(OTHER_RUNNERS) + r"[^\r\n]+")
    lines.expect(NOT_COVERED)
    allowance = {"status": "not_supplied"}
    if (lines.peek() or "").startswith("- Account "):
        if " (billing API): " in lines.peek():
            values = lines.take(ALLOWANCE)
            allowance = {"status": "reported", **{
                key: None if value == "None" else int(value)
                for key, value in zip(("used_minutes", "included_minutes", "paid_minutes"), values)
            }}
        else:
            lines.take(UNAVAILABLE)
            allowance = {"status": "unavailable"}
    lines.expect("")
    if lines.peek() is not None:
        raise ValueError("trailing minutes report content")
    return {
        "status": "read",
        "window": {"since": since, "until": None if until == "now" else until, "basis": "run_created_date"},
        "runs": runs, "runs_not_read": missing, "jobs": jobs, "rerun_jobs": rerun, "failed_or_cancelled_jobs": failed,
        "skipped_jobs": skipped, "jobs_without_timestamps": total[3],
        "observed_measured_minutes": str(total[1]), "observed_estimated_billed_minutes": total[2],
        "nonstandard_runner_labels_reported": other_runners,
        "estimate_complete_for_job_rounding": not (missing or total[3]),
        "account_allowance": allowance,
    }


def read_export(path):
    if path is None:
        return {"status": "not_supplied"}
    try:
        data = path.read_bytes()
    except OSError:
        return {"status": "unreadable"}
    digest = hashlib.sha256(data).hexdigest()
    try:
        return {**parse(data.decode("utf-8")), "sha256": digest}
    except ValueError:
        return {"status": "malformed", "sha256": digest}


def read_actual(path, minutes, since, until):
    result = {"status": "not_supplied", "billed_minutes": None}
    if path is None:
        return result
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return {**result, "status": "unreadable"}
    return {"status": "operator_supplied", "billed_minutes": minutes, "sha256": digest,
            "window": {"since": since.isoformat(), "until": until.isoformat(), "basis": "billing_record"}}
