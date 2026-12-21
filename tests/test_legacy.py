from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from phiemergence.continuum import Journal
from phiemergence.legacy import Legacy, demo


class LegacyTests(unittest.TestCase):
    def test_experiment_e_replay_and_original_preservation(self):
        result = demo()
        self.assertEqual(result, demo())
        self.assertTrue(result["byte_exact_replay"])
        before = {r["object_id"]: r for r in result["before"]}
        after = {r["object_id"]: r for r in result["after"]}
        self.assertEqual(before["r"]["status"], "recorded")
        self.assertEqual(after["r"]["status"], "superseded")
        self.assertEqual(after["derived"]["status"], "dependency_invalidated")
        self.assertEqual(after["d"]["status"], "recorded")
        self.assertEqual(after["f"]["status"], "recorded")
        self.assertEqual(after["r"]["status_evidence"], after["c"]["digest"])
        self.assertEqual(before["r"]["digest"], after["r"]["digest"])
        self.assertEqual(before["r"]["content"], after["r"]["content"])

    def test_correction_refusal_and_append_rollback(self):
        with TemporaryDirectory() as work, Journal(Path(work)/"db") as j:
            l = Legacy(j)
            q = l.record("q", "question", "Question", lineage="L")
            result = l.record("x", "result", "Possible yes", lineage="L", dependencies=(q["digest"],))
            with self.assertRaisesRegex(ValueError, "CORROBORATING_EVENT_REQUIRED"):
                l.correct("failed", result["digest"], "Abusive assertion",
                          lineage="L", evidence=(q["digest"],))
            self.assertEqual(j.verify()["records"], 2)
            contrary = l.record("f", "dissent", "Controlled repeat says no", lineage="L",
                                dependencies=(result["digest"],))
            l.correct("c", result["digest"], "Unresolved", lineage="L",
                      evidence=(contrary["digest"],))
            for support in (contrary["digest"],):
                with self.assertRaisesRegex(ValueError, "INVALID_OR_STALE"):
                    l.correct("stale", result["digest"], "Old target", lineage="L",
                              evidence=(support,))
            with self.assertRaisesRegex(ValueError, "STALE_RESULT_DEPENDENCY"):
                l.record("stale-derived", "result", "Old dependency", lineage="L",
                         dependencies=(result["digest"],))
            self.assertEqual(j.verify()["records"], 4)

    def test_mixed_lineage_and_invalid_replay_refused(self):
        with TemporaryDirectory() as work, Journal(Path(work)/"db") as j:
            l = Legacy(j)
            a = l.record("a", "question", "First", lineage="one")
            l.record("b", "question", "Second", lineage="two")
            with self.assertRaisesRegex(ValueError, "UNKNOWN_OR_MIXED"):
                l.record("x", "result", "Wrong lineage", lineage="two",
                         dependencies=(a["digest"],))
            self.assertEqual(len(l.timeline(lineage="one")), 1)
            with self.assertRaisesRegex(ValueError, "REPLAY_BOUND"):
                l.timeline(through=3)
            self.assertEqual(l.timeline(through=0), [])
