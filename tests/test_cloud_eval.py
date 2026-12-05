"""Synthetic offline regression tests, including local Git archive history."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from cloud_eval.git import LocalGit
from cloud_eval.minutes import parse
from cloud_eval.report import HARNESS_REVISION, aggregate


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
ARCHIVE = "refs/remotes/origin/reviewer/archive"
MAIN = "refs/remotes/origin/main"
DECISIONS = "reviews/decisions.md"
HEADER = (
    "# Synthetic decisions\n\n| ID | Date | Review file | Finding | Reviewer | Severity | Decision | Reason | Fixed in |\n"
    "|---|---|---|---|---|---|---|---|---|\n"
)
FIRST = "2030-01-01-pr21-reviewer.json"
REPEAT = "2030-01-01-pr21-reviewer-2.json"
BROKEN = "2030-01-02-pr22-broken.json"


def envelope(commit, **meta):
    return {"meta": {"commit": commit, "harness": HARNESS_REVISION, "attempts": 1,
                     "model": "synthetic-model", "input_tokens": 100, "output_tokens": 20, **meta},
            "review": {"verdict": "approve_with_nits", "findings": [{"id": "F1"}, {"id": "F2"}]}}


def row(name, finding, decision, reason="Synthetic reason"):
    return (f"| PR21-{finding} | 2030-01-01 | [`{name}`](reviews/{name}) | {finding}: Synthetic | reviewer | minor "
            f"| {decision} | {reason} | — |\n")


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "project"
        self.repo.mkdir()
        self.env = {
            **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_DATE": "2030-01-01T12:00:00Z", "GIT_COMMITTER_DATE": "2030-01-01T12:00:00Z",
        }
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Synthetic Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("remote", "add", "origin", "test-transport://synthetic")
        self.main_log = (HEADER + row(FIRST, "F1", "accept") + row(FIRST, "F1", "accept")
                         + row(FIRST, "F2", "reject") + row(FIRST, "F2", "modify"))
        self.write(DECISIONS, self.main_log)
        self.main = self.commit()
        self.git("update-ref", MAIN, self.main)
        self.git("switch", "-qc", "proposed")
        self.write(DECISIONS, self.main_log + row(FIRST, "F1", "defer") + row(REPEAT, "F1", "accept"))
        self.proposed = self.commit()
        self.git("switch", "--orphan", "archive")
        self.write(f"reviews/{FIRST}", envelope(self.main, attempts=2, partial_coverage=True,
                                               input_limit={"omitted": ["synthetic-path"]},
                                               context_dropped=["one (input limit)", "two (truncated)"]))
        self.commit()
        self.write(f"reviews/{REPEAT}", envelope(self.main, context_dropped=[]))
        self.write(f"reviews/nested/{FIRST}", "{not JSON")
        self.write("reviews/2030-01-01-pr21-reviewer-response.json", "{not JSON")
        self.write("reviews/2030-01-01-project-reviewer.json", "{not JSON")
        self.write("reviews/2030-01-01-pr21-scope.json", {"review": {"scope": "project"}})
        self.write("reviews/2030-01-01-pr21-empty.json", {"review": None})
        self.write("reviews/2030-01-01-pr21-invalid.json", {"meta": {"attempts": 2, "invalid": []}, "review": 5})
        self.write(f"reviews/{BROKEN}", "{not JSON")
        self.write("reviews/2030-01-02-pr23-nonobject.json", "null")
        self.write("reviews/2030-01-02-pr24-bad-findings.json", {"review": {"findings": {}}})
        self.write("reviews/2030-01-02-pr25-bad-meta.json", {"meta": ["bad"], "review": {"findings": []}})
        self.write("reviews/2030-01-02-pr26-unreadable.json", envelope(self.main))
        self.write("reviews/2030-01-02-pr27-legacy.json", {"review": {"findings": [None, {"id": "F3"}, {"id": "F3"}]}})
        self.write("reviews/2030-01-02-pr28-found.json", envelope(self.main))
        self.commit()
        self.git("rm", "-q", "reviews/2030-01-02-pr26-unreadable.json")
        self.archive = self.commit()
        self.git("update-ref", ARCHIVE, self.archive)
        self.git("switch", "-q", "main")
        self.write(DECISIONS, "Uncommitted changes are ignored.\n")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], env=self.env,
                              check=True, capture_output=True, text=True).stdout.strip()

    def write(self, path, value):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def commit(self):
        self.git("add", "-A")
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "Synthetic fixture")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args, repo=None):
        return subprocess.run([sys.executable, str(ROOT / "cloud-eval.py"), "--repo", str(repo or self.repo), *args],
                              env=self.env, check=True, capture_output=True, text=True)

    def report(self, *args):
        return json.loads(self.cli(*args).stdout)

    def test_counts_repeat_and_exclusions(self):
        report = self.report("--pr", "21", "--pr", "210")
        summary = report["summary"]
        self.assertEqual(summary["rounds_by_pr"], {"21": 2, "210": 0})
        self.assertEqual(summary["valid_reviews"], 2)
        self.assertEqual(summary["invalid_executions"], 1)
        self.assertEqual(summary["without_review"], 1)
        self.assertEqual(summary["excluded_scope"], 1)
        self.assertEqual(summary["findings"], 4)
        self.assertEqual(summary["retries"], {"total": 2, "observed": 2, "missing_records": 0})
        self.assertEqual(summary["input_tokens"], {"total": None, "observed": 200, "missing_records": 1})
        self.assertEqual(summary["observed_coverage"]["context_items_truncated"], 1)
        self.assertEqual(summary["observed_coverage"]["partial_coverage_flagged"], 1)
        self.assertEqual(summary["observed_coverage"]["input_limit_recorded"], 1)

    def test_unknowns_stay_local_to_relevant_prs(self):
        report = self.report()
        summary = report["summary"]
        self.assertEqual(summary["rounds_by_pr"],
                         {"21": 2, "22": None, "23": None, "24": None, "25": None, "26": None, "27": 1, "28": 1})
        self.assertIsNone(summary["valid_reviews"])
        self.assertEqual(summary["unknown_records"], 5)
        gaps = {record["pr"]: record["gap"] for record in report["records"] if record["status"] == "unknown"}
        self.assertEqual(gaps, {22: "malformed_json", 23: "malformed_envelope", 24: "malformed_envelope",
                                25: "malformed_envelope", 26: "unreadable_blob"})

    def test_confirmed_provisional_and_conflicting_rows(self):
        report = self.report("--pr", "21", "--branch-log", "21=proposed", "--head", "21=proposed")
        records = {record["archive_file"]: record for record in report["records"]}
        self.assertEqual(records[FIRST]["decisions"],
                         {"confirmed": {"accept": 1, "ambiguous": 1},
                          "provisional": {"defer": 1, "no_branch_only_row": 1}})
        self.assertEqual(records[REPEAT]["decisions"],
                         {"confirmed": {"unanswered": 2}, "provisional": {"accept": 1, "no_branch_only_row": 1}})
        self.assertEqual(records[FIRST]["head_relation"], "different_revision")
        self.assertEqual(records[FIRST]["reviewed_revision"], self.main)
        self.assertEqual(report["sources"]["branch_decision_logs"]["21"]["revision"], self.proposed)
        self.assertEqual(report["sources"]["trusted_decision_log"]["sha256"],
                         hashlib.sha256(self.main_log.encode()).hexdigest())

    def test_scope_and_missing_optional_fields(self):
        report = self.report("--pr", "27", "--trusted-ref", "does-not-exist")
        legacy, = report["records"]
        self.assertEqual(legacy["status"], "valid")
        self.assertEqual(legacy["findings"], 3)
        self.assertEqual(legacy["decisions"], {"confirmed": {"unknown": 3}, "provisional": {"unknown": 3}})
        self.assertIsNone(legacy["coverage"]["partial_coverage"])
        self.assertIsNone(report["summary"]["retries"]["total"])
        self.assertEqual(report["sources"]["trusted_decision_log"]["status"], "unreadable")

    def test_duplicate_finding_ids_are_unmapped_even_with_trusted_log(self):
        legacy, = self.report("--pr", "27")["records"]
        self.assertEqual(legacy["decisions"]["confirmed"], {"unknown": 3})

    def test_malformed_log_does_not_look_unanswered(self):
        self.write(DECISIONS, HEADER + f"| invalid | missing | {FIRST} | F1 |\n")
        self.commit()
        report = self.report("--pr", "21", "--trusted-ref", "HEAD", "--branch-log", "21=proposed")
        self.assertEqual(report["sources"]["trusted_decision_log"]["status"], "malformed")
        self.assertEqual(report["summary"]["observed_decisions"],
                         {"confirmed": {"unknown": 4}, "provisional": {"unknown": 4}})

    def test_date_window_excludes_unrelated_bad_records(self):
        report = self.report("--since", "2030-01-01", "--until", "2030-01-01")
        self.assertEqual(report["summary"]["valid_reviews"], 2)
        self.assertEqual(report["summary"]["rounds_by_pr"], {"21": 2})
        self.assertEqual(report["window"]["since"], "2030-01-01")
        self.assertEqual(report["sources"]["archive"]["revision"], self.archive)

    def test_absence_differs_from_unreadable_archive(self):
        self.git("update-ref", "-d", ARCHIVE)
        absent = self.report("--pr", "21")
        self.assertEqual(absent["sources"]["archive"]["status"], "absent")
        self.assertEqual(absent["summary"]["rounds_by_pr"], {"21": 0})
        self.assertIsNone(absent["summary"]["valid_reviews"])
        self.write(".git/refs/remotes/origin/reviewer/archive", "f" * 40 + "\n")
        broken = self.report("--pr", "21")
        self.assertEqual(broken["sources"]["archive"]["status"], "unreadable")
        self.assertEqual(broken["summary"]["rounds_by_pr"], {"21": None})

    def test_shallow_history_is_unknown(self):
        (self.repo / ".git" / "shallow").write_text(self.archive + "\n", encoding="ascii")
        report = self.report("--pr", "21")
        self.assertEqual(report["sources"]["archive"], {"revision": self.archive, "status": "unreadable"})
        self.assertEqual(report["summary"]["rounds_by_pr"], {"21": None})

    def test_stdout_is_deterministic_and_repo_is_unchanged(self):
        def snapshot():
            return {str(path.relative_to(self.repo)): path.read_bytes()
                    for path in self.repo.rglob("*") if path.is_file()}
        before = snapshot()
        for output_format in ("json", "markdown"):
            args = ("--format", output_format, "--pr", "21", "--branch-log", "21=proposed")
            first = self.cli(*args)
            self.assertEqual(first.stdout, self.cli(*args).stdout)
            self.assertEqual(first.stderr, "")
            self.assertNotIn("Synthetic reason", first.stdout)
            self.assertNotIn("synthetic-path", first.stdout)
        self.assertIn("## Actual billed minutes", first.stdout)
        self.assertEqual(before, snapshot())

    def test_actions_and_actual_are_independent(self):
        args = ("--minutes-report", str(FIXTURES / "actions-minutes.md"))
        report = self.report(*args)
        self.assertEqual(report["actions_minutes"]["observed_estimated_billed_minutes"], 5)
        self.assertIsNone(report["actual_billing"]["billed_minutes"])
        self.assertEqual(report["actions_minutes"]["account_allowance"]["paid_minutes"], 2)
        actual = self.report(*args, "--actual-billing-record", str(FIXTURES / "billing-record.txt"),
                             "--actual-billed-minutes", "7", "--actual-since", "2030-01-01",
                             "--actual-until", "2030-01-31")
        self.assertEqual(actual["actual_billing"]["billed_minutes"], 7)
        self.assertEqual(actual["actual_billing"]["status"], "operator_supplied")
        self.assertNotIn("example/synthetic", json.dumps(actual))

    def test_missing_minutes_export_is_unknown(self):
        report = self.report("--minutes-report", str(FIXTURES / "absent.md"))
        self.assertEqual(report["actions_minutes"], {"status": "unreadable"})

    @unittest.skipUnless(os.environ.get("CROSS_MODEL_REVIEW_CHECKOUT"), "optional pinned upstream parity check")
    def test_direct_parity_with_pinned_upstream(self):
        checkout = Path(os.environ["CROSS_MODEL_REVIEW_CHECKOUT"])
        revision = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
        self.assertEqual(revision, HARNESS_REVISION)
        spec = importlib.util.spec_from_file_location("upstream_rounds", checkout / "review_harness" / "rounds.py")
        upstream = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(upstream)
        git = LocalGit(self.repo)
        result = aggregate(git, ARCHIVE, MAIN, {}, {}, DECISIONS, {21, 22, 23, 24, 26, 27, 28, 99}, None, None)
        history = upstream.archive_history(self.repo)
        for pr, counted in result["summary"]["rounds_by_pr"].items():
            prior = upstream.prior_reviews(history, pr, lambda name: upstream.read_record(self.repo, name))
            self.assertEqual(counted, len(prior) if prior is not None else None, f"PR {pr}")


class MinutesTest(unittest.TestCase):
    def setUp(self):
        self.export = (FIXTURES / "actions-minutes.md").read_text(encoding="utf-8")

    def test_pinned_format_and_completeness(self):
        report = parse(self.export)
        self.assertEqual(report["observed_measured_minutes"], "2.6")
        self.assertEqual(report["jobs_without_timestamps"], 1)
        self.assertEqual(report["runs_not_read"], 3)
        self.assertTrue(report["nonstandard_runner_labels_reported"])
        self.assertFalse(report["estimate_complete_for_job_rounding"])

    def test_strict_malformed_variants(self):
        for text in (
            self.export + "trailing\n",
            self.export.replace("| **Total** | 6 | 2.6 | 5 | 1 |", "| **Total** | 6 | 2.6 | 05 | 1 |"),
            self.export.replace("| **Total** | 6 | 2.6 | 5 | 1 |", "| **Total** | 6 | 2.6 | 6 | 1 |"),
            self.export.replace("| **Total** | 6 | 2.6 | 5 | 1 |", "| **Total** | 6 | 2.9 | 5 | 1 |"),
            self.export.replace("| **Total**", "| **Wrong**"),
            self.export.replace("2030-01-31", "2030-02-30"),
            self.export.replace("6 jobs", "5 jobs"),
            self.export.replace("Example checks | Check", "Unknown workflow | Check"),
            self.export.replace(" 2 paid.", " 2.1 paid."),
            "totals only\n",
        ):
            with self.subTest(text=text[:100]), self.assertRaises(ValueError):
                parse(text)

    @unittest.skipUnless(os.environ.get("CROSS_MODEL_REVIEW_CHECKOUT"), "optional pinned upstream parity check")
    def test_direct_parity_with_pinned_minutes_renderer(self):
        checkout = Path(os.environ["CROSS_MODEL_REVIEW_CHECKOUT"])
        revision = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
        self.assertEqual(revision, HARNESS_REVISION)
        spec = importlib.util.spec_from_file_location("upstream_minutes", checkout / "review_harness" / "minutes.py")
        upstream = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(upstream)
        job = {"workflow": "synthetic workflow", "name": "synthetic job", "status": "completed",
               "started_at": "2030-01-01T00:00:00Z", "completed_at": "2030-01-01T00:01:01Z",
               "labels": ["windows-latest"], "run_attempt": 2}
        exported = upstream.render("example/synthetic", "2030-01-01", None, 1, upstream.summarise([job]),
                                   None, "synthetic", runs_not_read=2)
        report = parse(exported)
        self.assertEqual(report["observed_estimated_billed_minutes"], 2)
        self.assertEqual(report["observed_measured_minutes"], "1.0")
        self.assertEqual(report["account_allowance"], {"status": "unavailable"})
        self.assertEqual(report["rerun_jobs"], 1)
        self.assertTrue(report["nonstandard_runner_labels_reported"])

    def test_empty_complete_export(self):
        export = ("## Actions use in example/synthetic, runs created 2030-01-01 to now\n\n"
                  "0 runs, 0 jobs (every attempt; 0 from re-runs; 0 failed, cancelled or timed out; 0 skipped).\n\n"
                  + self.export.split("\n\n")[2].split("| Example review", 1)[0]
                  + "| **Total** | 0 | 0.0 | 0 | 0 |\n\n"
                  + self.export[self.export.index("<details>"):self.export.index("| Example review | Review")]
                  + "\n" + self.export[self.export.index("</details>"):self.export.index("- **Incomplete**")]
                  + "- Not covered: model provider costs (subscriptions, API credits).\n")
        report = parse(export)
        self.assertTrue(report["estimate_complete_for_job_rounding"])
        self.assertEqual(report["observed_estimated_billed_minutes"], 0)
        self.assertIsNone(report["window"]["until"])
