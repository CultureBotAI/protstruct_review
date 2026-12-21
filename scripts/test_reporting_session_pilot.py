"""Offline reporting pilot checks. Neither PHENIX nor a provider is loaded."""

import json
import unittest
from pathlib import Path

from adhoc.phenix_session_probe_2026_12_20 import digest, facts, stable

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = json.loads((ROOT / "ref/research/data/reporting_trial_2026-12-20.json").read_bytes())
CAPTURE = ROOT / "data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/descriptor.json"
FAILED = ROOT / "data/examples/retained_job_2026-12-08/owned-failed/descriptor.json"


class TestReportingSession(unittest.TestCase):
    def test_walkthrough(self):
        self.assertEqual(RECEIPT["mode"], "automated_walkthrough")
        self.assertEqual(RECEIPT["wheel_sha256"], "fbb7a7656c62d784492f82adf0f9de7c6612eb3f309253190829be69afe5fc80")
        pairs = RECEIPT["pairs"]
        a, b = (dict(pairs[k]) for k in ("reader-A", "given-A"))
        self.assertNotEqual(a.pop("manifest_sha256"), b.pop("manifest_sha256"))
        self.assertEqual(a, b)
        self.assertEqual([a[k] for k in ("heavy", "ca", "added", "removed")], [1597, 192, 23, 3])
        self.assertEqual(a["ca_fitted_A"], 0.0529)
        for key in ["pair-report", "given-B"]:
            self.assertEqual(pairs[key]["status"], "refused")
            self.assertNotIn("ca", pairs[key])
            self.assertIn("uppercase element", pairs[key]["reason"])

    def test_session_records_bind_distinct_jobs(self):
        for name, desc in [("retained", CAPTURE), ("failure", FAILED)]:
            payload = RECEIPT["sessions"][name]["reloaded_history"]
            request = json.loads(desc.read_bytes())
            self.assertEqual(payload["descriptor_sha256"], digest(desc))
            self.assertEqual(payload["job_ref"], request["job_ref"])
            self.assertEqual(payload["verdict"], "informational")
            self.assertEqual(payload["pair_manifest_sha256"],
                             (request["pair_manifest"] or {}).get("sha256"))
            self.assertEqual(payload["coverage"]["pair_unavailable_reason"],
                             request["pair_unavailable_reason"])

    def test_only_timestamp_changes_ignored(self):
        base = {"generated_at": "a", "pair_assessment": {"generated_at": "a", "count": 2}}
        other = {"generated_at": "b", "pair_assessment": {"generated_at": "b", "count": 2}}
        self.assertEqual(stable(base), stable(other))
        other["pair_assessment"]["count"] = 3
        self.assertNotEqual(stable(base), stable(other))

    def test_failed_capture_cannot_supply_a_pair_or_change_identity(self):
        payload = RECEIPT["sessions"]["failure"]["reloaded_history"]
        report = dict(payload, job={"job_ref": payload["job_ref"], "state": "failed"},
                      pair_assessment=None, assessment_verdict_status="informational",
                      pass_criterion_bindings=[], generated_at="now")
        self.assertIsNone(facts(report, FAILED)["pair_manifest_sha256"])
        for update in (dict(pair_assessment={}), dict(import_id="other"),
                       dict(pass_criterion_bindings=["invented"]), dict(job={"job_ref": "other"})):
            with self.assertRaises(ValueError):
                facts({**report, **update}, FAILED)


if __name__ == "__main__":
    unittest.main()
