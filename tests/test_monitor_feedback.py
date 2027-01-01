"""Offline checks for pagination, partial failure, triage, and persistent deduplication."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from monitor_feedback import GitHub, record, requirement_signal, save_snapshot


def response(items, link=""):
    stream = io.StringIO(json.dumps(items))
    stream.headers = {"Link": link}
    return stream


class FeedbackTests(unittest.TestCase):
    def test_pagination_reads_every_page(self):
        gh = GitHub()
        with patch("monitor_feedback.urlopen", side_effect=[
            response([{"id": 1}], '<https://api.github.com/demo?page=2>; rel="next"'),
            response([{"id": 2}]),
        ]) as request:
            self.assertEqual(gh.pages("/demo", "demo"), [{"id": 1}, {"id": 2}])
        self.assertEqual(request.call_count, 2)
        self.assertEqual(gh.coverage[0]["status"], "ok")

    def test_partial_failure_is_not_reported_as_complete(self):
        gh = GitHub()
        failure = HTTPError("https://api.github.com/demo", 403, "Forbidden", {}, None)
        with patch("monitor_feedback.urlopen", side_effect=[
            response([{"id": 1}], '<https://api.github.com/demo?page=2>; rel="next"'),
            failure, failure,
        ]), patch("monitor_feedback.time.sleep"):
            self.assertEqual(gh.pages("/demo", "demo"), [{"id": 1}])
        self.assertEqual(gh.coverage[0]["status"], "error")
        self.assertEqual(gh.coverage[0]["partial_count"], 1)

    def test_pagination_rejects_foreign_host(self):
        gh = GitHub()
        with patch("monitor_feedback.urlopen", return_value=response(
            [], '<https://example.invalid/leak>; rel="next"')) as request:
            gh.pages("/demo", "demo")
        self.assertEqual(request.call_count, 1)
        self.assertEqual(gh.coverage[0]["status"], "error")

    def test_external_feedback_is_retained_and_changes_are_deduplicated(self):
        owner = "author"
        def item(identifier, user, text):
            return record({"id": identifier, "body": text, "user": {"login": user},
                           "updated_at": "2027-01-01T00:00:00Z"}, "issue_comment", "a/b", owner)
        records = [item(1, "AUTHOR", "请增加案例"), item(2, "reader", "已阅读"),
                   item(3, "reader", "希望补充部署案例")]
        def snapshot(coverage):
            return {"checked_at": "2027-01-01T00:00:00Z", "owner": owner,
                    "repositories": ["a/b"], "coverage": coverage, "records": records}
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            first = save_snapshot(snapshot([{"source": "comments", "status": "ok"}]), state)
            second = save_snapshot(snapshot([{"source": "comments", "status": "error"}]), state)
            self.assertEqual(first["external"], 2)
            self.assertEqual(first["candidates"], 1)
            self.assertEqual(first["new_or_updated"], 3)
            self.assertEqual(second["new_or_updated"], 0)
            stored = json.loads((state / "latest.json").read_text(encoding="utf-8"))
            self.assertFalse(stored["complete_for_supported_endpoints"])
            self.assertEqual(len((state / "history.jsonl").read_text(encoding="utf-8").splitlines()), 2)
            records[1] = item(2, "reader", "如何运行实验")
            changed = save_snapshot(snapshot([]), state)
            self.assertEqual(changed["new_or_updated"], 1)
            self.assertEqual(changed["candidates"], 2)

    def test_keyword_classification_is_only_a_hint(self):
        self.assertEqual(requirement_signal("感谢分享"), [])
        self.assertIn("功能或内容建议", requirement_signal("Please add a worked example"))
        self.assertIn("问题或故障", requirement_signal("运行报错"))


if __name__ == "__main__":
    unittest.main()
