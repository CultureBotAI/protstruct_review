"""Check the six added retrospective cases, endpoint identities and source pins (2026-12-14)."""

import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adhoc import ten_case_evidence_2026_12_14 as evidence


ROOT = Path(__file__).resolve().parents[1]
FINAL = "data/agents/round5/5KXV/final.pdb"


class TestTenCaseEvidence(unittest.TestCase):
    def test_six_selected_cases_preserve_counts_and_signed_scores(self):
        # Start and endpoint are separate comparisons to the deposited model.
        # Tuple fields: d_min, start RMSD/count, endpoint RMSD/count, then
        # PHENIX, Gemmi and REFMAC endpoint-minus-deposit R-free fractions.
        expected = {
            "5KXV": (0.98, 0.2720, 162, 0.0079, 162, -0.0064, -0.0071, -0.0045),
            "3ZOJ": (0.88, 0.2229, 119, 0.0107, 119, +0.0090, +0.0051, +0.0047),
            "5XS6": (0.87, 0.2267, 423, 0.0094, 423, -0.0153, -0.0130, -0.0068),
            "6F1O": (0.96, 0.2677, 78, 0.0109, 78, -0.0069, -0.0057, +0.0005),
            "6ZWY": (1.00, 0.2064, 149, 0.0366, 149, -0.0217, -0.0206, -0.0059),
            "7OYN": (0.98, 0.2241, 198, 0.0276, 198, -0.0118, -0.0150, -0.0073),
        }
        for pdb_id, measurements in expected.items():
            with self.subTest(pdb_id=pdb_id):
                result = evidence.load_case(ROOT, pdb_id)
                scores = result["score_deltas"]
                self.assertEqual(
                    (result["d_min"], result["start_rmsd"], result["n_start"], result["end_rmsd"],
                     result["n_end"], scores["PHENIX"], scores["Gemmi"], scores["REFMAC"]),
                    measurements,
                )
                model = result["sources"][-1]
                self.assertEqual(model["path"], f"data/agents/round5/{pdb_id}/final.pdb")
                self.assertEqual(model["sha256"], hashlib.sha256((ROOT / model["path"]).read_bytes()).hexdigest())

    def test_pilot_endpoints_and_resolvable_sources(self):
        result = evidence.load_case(ROOT, "5kxv")
        self.assertEqual(result["pdb_id"], "5KXV")
        self.assertEqual(result["d_min"], 0.98)
        self.assertEqual((result["start_rmsd"], result["n_start"]), (0.272, 162))
        self.assertEqual((result["end_rmsd"], result["n_end"]), (0.0079, 162))
        self.assertEqual(result["score_deltas"], {"PHENIX": -0.0064, "Gemmi": -0.0071, "REFMAC": -0.0045})
        self.assertEqual(result["final_sha256"], "d8938c1bf628f2b009d9907cf41c8591a31b74a74359326d8c4816335e25d732")
        self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))
        start, end, model = result["sources"]
        self.assertEqual([start["path"], end["path"], model["path"]], [evidence.ROUND4, evidence.ROUND5, FINAL])
        for source in result["sources"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(source["sha256"], hashlib.sha256(raw).hexdigest())
        for source, key, state in [(start, "perturbed", "perturbed"), (end, "recovered", "agent")]:
            _, rows, index = source["locator"].split("/")
            record = json.loads((ROOT / source["path"]).read_bytes())[rows][int(index)]
            self.assertEqual((record["pdb_id"], record[key]["state"]), ("5KXV", state))

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for path in (evidence.ROUND4, evidence.ROUND5, FINAL):
            target = self.root / path
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / path, target)

    def test_rejects_modified_archive_or_substituted_final(self):
        for path in (evidence.ROUND4, evidence.ROUND5, FINAL):
            with self.subTest(path=path):
                target = self.root / path
                original = target.read_bytes()
                target.write_bytes(original + b"\n")
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    evidence.load_case(self.root, "5KXV")
                target.write_bytes(original)

    def test_only_explicit_two_path_records_have_an_unavailable_score(self):
        # A test-local archive with the same pilot row exercises the null branch.
        target = self.root / evidence.ROUND5
        record = json.loads(target.read_bytes())
        agent = next(row for row in record["rows"] if row["pdb_id"] == "5KXV" and row["subject"] == "agent")
        final = agent["recovered"]
        final["numbers"]["d_refmac"] = None
        for two_path in (True, False):
            final["two_path_only"] = two_path
            raw = json.dumps(record).encode()
            target.write_bytes(raw)
            with patch.dict(evidence.ARCHIVE_SHA256, {evidence.ROUND5: hashlib.sha256(raw).hexdigest()}):
                if two_path:
                    scores = evidence.load_case(self.root, "5KXV")["score_deltas"]
                    self.assertEqual(scores, {"PHENIX": -0.0064, "Gemmi": -0.0071, "REFMAC": None})
                else:
                    with self.assertRaisesRegex(ValueError, "REFMAC availability"):
                        evidence.load_case(self.root, "5KXV")

    def test_endpoint_requires_a_positive_count_for_the_requested_role(self):
        endpoint = {"state": "perturbed", "status": "judged", "n_unmasked_pairs": 0,
                    "numbers": {"shift_unmasked": 0.272}}
        row = {"pdb_id": "5KXV", "perturbed": endpoint}
        with self.assertRaisesRegex(ValueError, "pair count"):
            evidence._endpoint(row, "perturbed", "perturbed")
        endpoint["n_unmasked_pairs"] = 162
        with self.assertRaisesRegex(ValueError, "judged agent endpoint"):
            evidence._endpoint(row, "perturbed", "agent")


if __name__ == "__main__":
    unittest.main()
