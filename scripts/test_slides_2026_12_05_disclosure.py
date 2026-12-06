#!/usr/bin/env python3
"""Retained-byte regressions for the dated 1SAR hydrogen disclosure slide.

This permanent test is the recount source: no standalone helper, native tool,
rendering or new scientific observation is needed. Counts concern written atoms,
never internal active structure-factor scatterers.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import unittest

import gemmi


ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "data/coscientists/openscientist/slides_2026-12-05_1sar_hydrogen_disclosure"


class TestHydrogenDisclosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads((PACKAGE / "evidence.json").read_text())
        cls.slides = (PACKAGE / "slides.md").read_text()

    def pinned_bytes(self, source):
        raw = (ROOT / source["path"]).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), source["sha256"])
        return raw

    def test_pdb_and_multiblock_mmcif_written_populations(self):
        for attempt in self.evidence["attempts"]:
            with self.subTest(attempt=attempt["attempt_id"]):
                pdb = attempt["pdb"]
                rows = [
                    line for line in self.pinned_bytes(pdb).decode("ascii").splitlines()
                    if line[:6] in ("ATOM  ", "HETATM")
                ]
                elements = Counter(line[76:78].strip().upper() for line in rows)
                self.assertNotIn("", elements)
                self.assertEqual(elements["H"], pdb["H"])
                self.assertEqual(elements["D"], pdb["D"])
                self.assertEqual(len(rows) - elements["H"] - elements["D"], pdb["heavy"])

                cif = attempt["mmcif"]
                document = gemmi.cif.read_string(self.pinned_bytes(cif).decode("ascii"))
                self.assertEqual(len(document), cif["data_block_count"])
                atom_blocks = [block for block in document if block.find_values("_atom_site.type_symbol")]
                self.assertEqual(len(atom_blocks), 1)
                block = atom_blocks[0]
                self.assertEqual(block.name, cif["atom_site_block_name"])
                atom_rows = list(block.find(["_atom_site.type_symbol", "_atom_site.occupancy"]))
                self.assertEqual(len(atom_rows), cif["atom_site_rows"])
                elements = Counter(row[0].upper() for row in atom_rows)
                hydrogen_occupancies = Counter(row[1] for row in atom_rows if row[0].upper() == "H")
                self.assertEqual(elements["H"], cif["H"])
                self.assertEqual(elements["D"], cif["D"])
                self.assertEqual(len(atom_rows) - elements["H"] - elements["D"], cif["heavy"])
                self.assertEqual(dict(hydrogen_occupancies), cif["H_occupancy_tokens"])

    def test_settled_defaults_and_attempt_specific_identity(self):
        expected = self.evidence["policy"]
        policy = json.loads(self.pinned_bytes(expected))
        self.assertEqual(policy["decision"], expected["decision"])
        defaults = policy["native_hydrogen_premise"]["selected_native_defaults"]
        self.assertEqual(defaults["make_hydr"], expected["make_hydr"])
        self.assertEqual(defaults["make_hout"], expected["make_hout"])
        attempts = self.evidence["attempts"]
        self.assertEqual([item["attempt_id"] for item in attempts], ["attempt03", "attempt04"])
        self.assertNotEqual(attempts[0]["pdb"]["sha256"], attempts[1]["pdb"]["sha256"])
        for attempt in attempts:
            status = json.loads((ROOT / attempt["status_path"]).read_text())
            if attempt["attempt_id"] == "attempt03":
                self.assertEqual(status["source_native_head"], attempt["native_execution_commit"])
                self.assertEqual(status["subject"], attempt["subject_id"])
                self.assertIs(status["boundary"]["scientific_acceptance"], False)
                self.assertIs(status["boundary"]["internal_active_scattering_population_proven"], False)
            else:
                index = json.loads((ROOT / "data/coscientists/openscientist/retained_1sar_pr1007_R4_rfactors_attempt04_execution/index.json").read_text())
                self.assertEqual(index["execution_code_commit"], attempt["native_execution_commit"])
                self.assertIs(status["scientific_admission"], False)
                self.assertIs(status["batch_eligible"], False)
            self.assertIs(attempt["scientific_admission"], False)

    def test_slide_states_the_format_specific_limit_and_destination(self):
        for phrase in (
            "### Slide S20h", "**title_general**:", "**subtitle_technical**:",
            "MAKE HYDR All / HOUT No", "riding H contribute to structure factors",
            "output PDB", "companion mmCIF", "1,641 heavy atoms and 0 H / 0 D",
            "1,641 heavy atoms, 1,394 H and 0 D", "internal active scatterers",
            "diagnostic and scientifically unadmitted", "**Figure**: `None`",
        ):
            self.assertIn(phrase, self.slides)
        notes = self.slides.split("- **Speaker notes**:\n", 1)[1].strip()
        self.assertLessEqual(len(notes), 1500)
        self.assertIn("rendered or hosted destination remains unverified", notes)
        for field in (
            "internal_active_scatterer_population_proven",
            "native_execution_performed_for_amendment",
            "external_rendered_destination_verified",
        ):
            self.assertIs(self.evidence[field], False)


if __name__ == "__main__":
    unittest.main()
