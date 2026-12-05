"""Finding dispositions from the existing harness Markdown decision table."""

from collections import Counter, defaultdict
import re


HEADER = ["ID", "Date", "Review file", "Finding", "Reviewer", "Severity", "Decision", "Reason", "Fixed in"]
OUTCOMES = ("accept", "modify", "reject", "defer")
FINDING_ID = re.compile(r"F\d{1,2}")
REVIEW_NAME = re.compile(r"(?<![\w.-])(\d{4}-\d{2}-\d{2}-(?:pr\d+|project)-[^\s`\[\]()/|]+\.json)(?![\w.-])")


def parse_log(text):
    """Index canonical rows by archive filename and finding ID."""
    rows = defaultdict(set)
    in_table = False
    found_table = False
    needs_separator = False
    for line in text.splitlines():
        if needs_separator:
            cells = line.strip().strip("|").split("|")
            if len(cells) != len(HEADER) or not all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells):
                raise ValueError("invalid decision table separator")
            needs_separator = False
            continue
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells == HEADER:
            if found_table:
                raise ValueError("duplicate decision table")
            found_table = in_table = needs_separator = True
            continue
        if not in_table:
            if len(cells) >= 3 and REVIEW_NAME.search(cells[2]):
                raise ValueError("decision row outside the decision table")
            continue
        names = set(REVIEW_NAME.findall(cells[2])) if len(cells) >= 3 else set()
        finding = cells[3].split(":", 1)[0].strip() if len(cells) >= 4 else ""
        if len(cells) not in (7, 8, 9) or len(names) != 1 or not FINDING_ID.fullmatch(finding):
            raise ValueError("malformed decision row")
        outcome = cells[6]
        reason = " ".join(cells[7].split()) if len(cells) > 7 else ""
        fixed = cells[8] if len(cells) > 8 and cells[8] not in ("—", "-") else ""
        rows[(names.pop(), finding)].add((outcome, reason, fixed))
    if not found_table or needs_separator:
        raise ValueError("missing decision table")
    return rows


def read_log(git, ref, path):
    source, text = git.log(ref, path)
    if text is None:
        return source, None
    try:
        return source, parse_log(text)
    except ValueError:
        return {**source, "status": "malformed"}, None


def outcome(rows):
    decisions = {row[0] for row in rows}
    if not decisions:
        return "unanswered"
    if len(decisions) == 1 and next(iter(decisions)) in OUTCOMES:
        return next(iter(decisions))
    return "ambiguous"


def dispositions(name, findings, trusted, branch):
    ids = [finding.get("id") if isinstance(finding, dict) else None for finding in findings]
    ids = [fid if isinstance(fid, str) and FINDING_ID.fullmatch(fid) else None for fid in ids]
    frequencies = Counter(ids)
    confirmed, provisional = Counter(), Counter()
    for fid in ids:
        if fid is None or frequencies[fid] != 1 or trusted is None:
            confirmed["unknown"] += 1
            provisional["unknown"] += 1
            continue
        main_rows = trusted.get((name, fid), set())
        confirmed[outcome(main_rows)] += 1
        if branch is None:
            provisional["unknown"] += 1
        else:
            branch_only = branch.get((name, fid), set()) - main_rows
            provisional[outcome(branch_only)] += 1
    return {
        "confirmed": dict(confirmed),
        "provisional": {("no_branch_only_row" if key == "unanswered" else key): count
                        for key, count in provisional.items()},
    }
