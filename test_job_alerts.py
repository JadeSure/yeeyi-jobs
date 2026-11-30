import io
import json
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import build_map
import yeeyi_jobs as y


class JobAlertsTest(unittest.TestCase):
    def test_new_jobs_are_reported_each_run_and_old_jobs_are_muted(self):
        morning = int(time.mktime((2026, 11, 30, 9, 0, 0, 0, 0, -1)))
        detail = dict(text="", job_type="", salary="", contact="")

        def listing(tid, posted_days_ago):
            return (dict(tid=tid, subject=tid, lastpost=morning,
                         dateline=morning - posted_days_ago * y.DAY), detail)

        new = listing("new", 1)
        already_sent = listing("duplicate", 2)
        unseen_old = listing("old", 8)
        later = listing("later", 0)

        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "state.json"
            legacy = {"reported": {"duplicate": morning - y.DAY}, "sent_at": {}}
            state.write_text(json.dumps(legacy))

            def report(at, listings):
                with patch.object(y, "STATE_FILE", state), redirect_stdout(io.StringIO()) as out:
                    y.report_new(listings, now=at, km_by_tid={"duplicate": 2})
                return out.getvalue()

            self.assertEqual(report(morning, [already_sent, unseen_old]), y.NO_NEW_JOBS + "\n")
            self.assertEqual(json.loads(state.read_text()), legacy)
            alert = report(morning, [new, already_sent, unseen_old])
            self.assertIn("新增职位 1 条", alert)
            self.assertIn("1. new", alert)
            saved = json.loads(state.read_text())
            self.assertEqual(set(saved["reported"]), {"new", "duplicate"})
            self.assertIn("1. later", report(morning + 1800, [new, later]))
            self.assertEqual(report(morning + 3600, [new, later]), y.NO_NEW_JOBS + "\n")

    def test_renewals_and_same_phone_activity(self):
        first = dict(tid="1", posted=10, refreshed=10, contact="0401 234 567")
        second = dict(tid="2", posted=10, refreshed=12, contact="+61 401-234-567")
        masked = dict(tid="3", posted=10, refreshed=12, contact="040*****67")
        history = {}
        build_map.record_renewals([first, second, masked], history)
        build_map.record_renewals([], history)
        newer = {**first, "refreshed": 15}
        build_map.record_renewals([newer], history)
        build_map.record_renewals([newer, first], history)
        self.assertEqual(first["renewals"], 1)
        jobs = [newer, second, masked]
        build_map.add_contact_activity(jobs)
        self.assertEqual(newer["contactActivity"], {"posts": 2, "renewals": 2})
        self.assertEqual(second["contactActivity"], newer["contactActivity"])
        self.assertNotIn("contactActivity", masked)


if __name__ == "__main__":
    unittest.main()
