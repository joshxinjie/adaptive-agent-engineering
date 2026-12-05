#!/usr/bin/env python3
"""Summarize existing review archives, decision logs and Actions minutes offline."""

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys

# Running this script must not create Python caches in the tool checkout.
sys.dont_write_bytecode = True

from cloud_eval.git import LocalGit
from cloud_eval.minutes import read_actual, read_export
from cloud_eval.report import aggregate, iso_day


def day(value):
    try:
        return iso_day(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected YYYY-MM-DD") from exc


def nonnegative(value):
    if not re.fullmatch(r"[0-9]{1,15}", value):
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return int(value)


def pr_number(value):
    number = nonnegative(value)
    if not number:
        raise argparse.ArgumentTypeError("expected a positive PR number")
    return number


def pr_refs(parser, values):
    refs = {}
    for value in values:
        number, separator, ref = value.partition("=")
        try:
            pr = pr_number(number)
        except argparse.ArgumentTypeError:
            parser.error("expected PR=REF with a positive PR number")
        if not separator or not ref or pr in refs:
            parser.error("expected one PR=REF per PR for each ref option")
        refs[pr] = ref
    return refs


def markdown(report):
    """Render all report fields, without treating record content as Markdown."""
    def display(value):
        if value is None:
            return "unknown"
        if isinstance(value, list):
            return ", ".join(display(item) for item in value) or "(none)"
        if isinstance(value, bool):
            return "yes" if value else "no"
        if isinstance(value, str):
            # JSON quoting also keeps control characters out of the rendered document.
            escaped = json.dumps(value, ensure_ascii=True).replace("|", "\\u007c").replace("`", "\\u0060")
            return f"`{escaped}`"
        return str(value)

    def bullets(mapping, indent=0):
        for key, value in mapping.items():
            prefix = "  " * indent + f"- **{str(key).replace('_', ' ')}**"
            if isinstance(value, dict) and value:
                yield prefix
                yield from bullets(value, indent + 1)
            else:
                yield f"{prefix} · {display(value) if value != {} else '(none)'}"

    lines = ["# Cloud evaluation", "", f"Report format {report['format_version']}"]
    sections = (("Summary", "summary"), ("Observation window", "window"), ("Sources", "sources"),
                ("Counting rules", "rules"), ("Actions minutes export", "actions_minutes"),
                ("Actual billed minutes", "actual_billing"))
    for title, key in sections:
        lines.extend(["", f"## {title}", "", *bullets(report[key])])
    lines.extend(["", "## Archive records"])
    for record in report["records"]:
        lines.extend(["", f"### PR {record['pr']} · {display(record['archive_file'])}", "",
                      *bullets({key: value for key, value in record.items() if key not in ("pr", "archive_file")})])
    if not report["records"]:
        lines.extend(["", "(none observed)"])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path, help="local project Git repository")
    parser.add_argument("--archive-ref", default="refs/remotes/origin/reviewer/archive", help="full local archive ref")
    parser.add_argument("--trusted-ref", default="refs/remotes/origin/main", help="trusted local decision-log revision")
    parser.add_argument("--decision-log", default="reviews/decisions.md", help="repo-relative decision-log path")
    parser.add_argument("--branch-log", action="append", default=[], metavar="PR=REF",
                        help="local revision with provisional decisions for this PR")
    parser.add_argument("--head", action="append", default=[], metavar="PR=REF",
                        help="local comparison head for this PR")
    parser.add_argument("--pr", action="append", default=[], type=pr_number, help="restrict to this PR (repeatable)")
    parser.add_argument("--since", type=day, help="inclusive first archive filename date")
    parser.add_argument("--until", type=day, help="inclusive last archive filename date")
    parser.add_argument("--minutes-report", type=Path, help="local Markdown export from upstream Actions minutes")
    parser.add_argument("--actual-billing-record", type=Path, help="local evidence for an operator-supplied total")
    parser.add_argument("--actual-billed-minutes", type=nonnegative, help="billed minutes transcribed from that record")
    parser.add_argument("--actual-since", type=day, help="first day covered by the billing record")
    parser.add_argument("--actual-until", type=day, help="last day covered by the billing record")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    if args.since and args.until and args.since > args.until:
        parser.error("archive window is reversed")
    billing = (args.actual_billing_record, args.actual_billed_minutes, args.actual_since, args.actual_until)
    if any(value is not None for value in billing):
        if any(value is None for value in billing):
            parser.error("supply all four actual billing options together")
        if args.actual_since > args.actual_until:
            parser.error("actual billing window is reversed")

    path = PurePosixPath(args.decision_log)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in args.decision_log:
        parser.error("expected a repo-relative decision-log path")
    branches = pr_refs(parser, args.branch_log)
    heads = pr_refs(parser, args.head)
    try:
        git = LocalGit(args.repo)
        if git.run("rev-parse", "--git-dir").returncode:
            parser.error("project Git repository is unavailable")
        if git.run("check-ref-format", args.archive_ref).returncode or not args.archive_ref.startswith("refs/"):
            parser.error("expected a full local archive ref")
        report = aggregate(git, args.archive_ref, args.trusted_ref, branches, heads,
                           str(path), set(args.pr), args.since, args.until)
    except OSError:
        parser.error("unable to run Git")

    report["actions_minutes"] = read_export(args.minutes_report)
    report["actual_billing"] = read_actual(*billing)
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    sys.stdout.write(markdown(report) if args.format == "markdown" else rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
