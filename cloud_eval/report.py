"""Aggregate PR review records using the pinned harness counting rules."""

from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import PurePosixPath
import re

from .decisions import dispositions, read_log
from .git import OID


HARNESS_REVISION = "55de727d20f5f127cb8be0afaaded7e8bb46818a"
PR_FILE = re.compile(r"^\d{4}-\d{2}-\d{2}-pr(\d+)-.+\.json$")
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:+@-]{0,127}")


def iso_day(value):
    day = date.fromisoformat(value)
    if day.isoformat() != value:
        raise ValueError("expected YYYY-MM-DD")
    return day


def classify(envelope):
    """Apply prior_reviews' checks in order. Malformed structures mean unknown."""
    if not isinstance(envelope, dict):
        return "unknown", {}, {}
    meta = envelope.get("meta") or {}
    review = envelope.get("review") or {}
    if not isinstance(meta, dict):
        return "unknown", {}, {}
    if "invalid" in meta:
        return "invalid", meta, {}
    if not review:
        return "without_review", meta, {}
    if not isinstance(review, dict):
        return "unknown", meta, {}
    if review.get("scope", "pr") != "pr":
        return "excluded_scope", meta, {}
    if not isinstance(review.get("findings"), list):
        return "unknown", meta, {}
    return "valid", meta, review


def label(value, pattern=LABEL):
    return value if isinstance(value, str) and pattern.fullmatch(value) else None


def integer(value, minimum=0):
    return value if type(value) is int and value >= minimum else None


def coverage(meta):
    dropped = meta.get("context_dropped")
    dropped = dropped if isinstance(dropped, list) and all(isinstance(item, str) for item in dropped) else None
    partial = meta.get("partial_coverage")
    limit = meta.get("input_limit")
    retry_limit = meta.get("retry_input_limit")
    return {
        "partial_coverage": partial if type(partial) is bool else None,
        "context_items_dropped": len(dropped) if dropped is not None else None,
        "context_items_truncated": sum(item.endswith(" (truncated)") for item in dropped) if dropped is not None else None,
        "input_limit_recorded": isinstance(limit, dict) if "input_limit" not in meta or isinstance(limit, dict) else None,
        "retry_input_limit_recorded": isinstance(retry_limit, str)
        if "retry_input_limit" not in meta or isinstance(retry_limit, str) else None,
    }


def read_review(git, revision, name, pr, head, trusted, branch):
    record = {"archive_file": name, "pr": pr}
    try:
        data = git.blob(revision, f"reviews/{name}")
    except OSError:
        return {**record, "status": "unknown", "gap": "unreadable_blob"}
    try:
        state, meta, review = classify(json.loads(data.decode("utf-8")))
    except (ValueError, RecursionError):
        return {**record, "status": "unknown", "gap": "malformed_json"}
    record["status"] = state
    if state == "unknown":
        return {**record, "gap": "malformed_envelope"}
    if state not in ("valid", "invalid"):
        return record

    attempts = integer(meta.get("attempts"), 1)
    commit = label(meta.get("commit"), OID)
    record.update({
        "attempts": attempts,
        "retries": attempts - 1 if attempts is not None else None,
        "reviewer": label(meta.get("reviewer")),
        "provider": label(meta.get("provider")),
        "model": label(meta.get("model")),
        "harness_revision": label(meta.get("harness"), OID),
        "reviewed_revision": commit,
        "head_relation": ("same_revision" if head == commit else "different_revision") if head and commit else "unknown",
        "input_tokens": integer(meta.get("input_tokens")),
        "output_tokens": integer(meta.get("output_tokens")),
        "coverage": coverage(meta),
    })
    if state == "valid":
        findings = review["findings"]
        record.update({
            "findings": len(findings),
            "decisions": dispositions(name, findings, trusted, branch),
            "verdict": label(review.get("verdict")),
            "verdict_adjusted_from": label(meta.get("verdict_adjusted_from")),
        })
    return record


def archive_entries(names, selected, since, until):
    seen = set()
    for path in names:
        name = PurePosixPath(path).name
        match = PR_FILE.match(name)
        if not match or "-response" in name or name in seen:
            continue
        seen.add(name)
        pr = int(match[1])
        if selected and pr not in selected:
            continue
        if since or until:
            try:
                day = iso_day(name[:10])
            except ValueError:
                yield pr, name, False
                continue
            if (since and day < since) or (until and day > until):
                continue
        yield pr, name, True


def summarize(records, prs, source_status):
    states = Counter(record["status"] for record in records)
    corpus_known = source_status == "read" and not states["unknown"]
    by_pr = defaultdict(Counter)
    executions = []
    decisions = {"confirmed": Counter(), "provisional": Counter()}
    for record in records:
        state = record["status"]
        by_pr[record["pr"]][state] += 1
        if state in ("valid", "invalid"):
            executions.append(record)
        if state == "valid":
            for source, counts in record["decisions"].items():
                decisions[source].update(counts)

    def total(field):
        samples = [record[field] for record in executions]
        missing = sum(value is None for value in samples)
        observed = sum(value for value in samples if value is not None)
        return {"total": observed if corpus_known and not missing else None,
                "observed": observed if source_status == "read" else None,
                "missing_records": missing if source_status == "read" else None}

    def observed_coverage():
        counts = Counter()
        for record in executions:
            evidence = record["coverage"]
            counts["partial_coverage_flagged"] += evidence["partial_coverage"] is True
            counts["partial_coverage_flag_unknown"] += evidence["partial_coverage"] is None
            counts["context_drop_list_unknown"] += evidence["context_items_dropped"] is None
            counts["context_items_dropped"] += evidence["context_items_dropped"] or 0
            counts["context_items_truncated"] += evidence["context_items_truncated"] or 0
            counts["input_limit_recorded"] += evidence["input_limit_recorded"] is True
            counts["retry_input_limit_recorded"] += evidence["retry_input_limit_recorded"] is True
        return {"execution_records": len(executions), **counts}

    return {
        "rounds_by_pr": {pr: (None if source_status == "unreadable" or by_pr[pr]["unknown"] else by_pr[pr]["valid"])
                         for pr in sorted(set(prs) | by_pr.keys())},
        "valid_reviews": states["valid"] if corpus_known else None,
        "invalid_executions": states["invalid"] if corpus_known else None,
        "without_review": states["without_review"] if corpus_known else None,
        "excluded_scope": states["excluded_scope"] if corpus_known else None,
        "unknown_records": states["unknown"] if source_status == "read" else None,
        "findings": sum(record.get("findings", 0) for record in records) if corpus_known else None,
        "observed_findings": sum(record.get("findings", 0) for record in records)
        if source_status == "read" else None,
        "observed_coverage": observed_coverage() if source_status == "read" else None,
        "observed_decisions": {source: dict(counts) for source, counts in decisions.items()}
        if source_status == "read" else None,
        "retries": total("retries"),
        "input_tokens": total("input_tokens"),
        "output_tokens": total("output_tokens"),
    }


def aggregate(git, archive_ref, trusted_ref, branch_refs, heads, decision_log, prs, since, until):
    archive, names = git.archive(archive_ref)
    trusted_source, trusted = read_log(git, trusted_ref, decision_log)
    branch_sources, branch_logs = {}, {}
    for pr, ref in sorted(branch_refs.items()):
        branch_sources[pr], branch_logs[pr] = read_log(git, ref, decision_log)
    head_revisions = {pr: git.revision(ref) for pr, ref in sorted(heads.items())}
    records = []
    for pr, name, in_window in archive_entries(names or [], prs, since, until):
        if in_window:
            record = read_review(git, archive["revision"], name, pr, head_revisions.get(pr),
                                 trusted, branch_logs.get(pr))
        else:
            record = {"archive_file": name, "pr": pr, "status": "unknown", "gap": "unparseable_filename_date"}
        records.append(record)
    records.sort(key=lambda record: (record["pr"], record["archive_file"]))
    return {
        "format_version": 1,
        "rules": {"upstream": "joshxinjie/cross-model-review", "revision": HARNESS_REVISION,
                  "rounds": "review_harness/rounds.py::prior_reviews",
                  "minutes": "review_harness/minutes.py::render"},
        "window": {"since": since.isoformat() if since else None, "until": until.isoformat() if until else None,
                   "basis": "archive_filename_date", "selected_prs": sorted(prs)},
        "sources": {"archive": archive, "trusted_decision_log": trusted_source,
                    "branch_decision_logs": branch_sources, "comparison_heads": head_revisions},
        "summary": summarize(records, prs, archive["status"]),
        "records": records,
    }
