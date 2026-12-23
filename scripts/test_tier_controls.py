"""Development-only tier controls and exclusion regression tests, #1047 and #1048."""

from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

import gemmi

from adhoc import tier_controls_2026_12_23 as prep
from phenix_stage3_dedup import bind_dedup_inventory
from phenix_stage3_intake import SUPPLEMENTAL_DEVELOPMENT_INPUTS, audit_candidate, load_development_exclusions
from test_phenix_stage3_dedup import _build_valid_inventory_fixture

REPORTS = prep.ROOT / "ref/research/data/tier_controls_2026-12-23"
RECEIPTS = {
    "3G7M": "8c1721ddce2a4e517faf48aa2917af3d4d744689ee3c230ad44e2c93006d5bb8",
    "6LE5": "1a986cbedc5518f3c49158675bec4b442a8fa57ab00658bdc618f2c64f349c17",
    "6QX0": "a3ee0e3209b472e2b3c71006daef5b80afac498c33ca1687a815e0106c26477d",
    "6TPW": "5d1def102995b9ca1e1b7b4fa9d24f53dc321d3f5c40a6991cd7cde3dc41fb8e"
}


class TestTierControls(unittest.TestCase):
    def test_source_and_derived_identities(self):
        prior = load_development_exclusions()["excluded_accessions"]
        self.assertEqual(len(prior), 23)
        self.assertEqual(len(set(prior).union(prep.CONTROLS)), 27)
        self.assertEqual(set(prep.CONTROLS), set(SUPPLEMENTAL_DEVELOPMENT_INPUTS))
        self.assertEqual(set(RECEIPTS), set(prep.CONTROLS))
        for name, tier in prep.CONTROLS.items():
            data = (REPORTS / (name + ".json")).read_bytes()
            self.assertEqual(sha256(data).hexdigest(), RECEIPTS[name])
            record = json.loads(data)
            self.assertEqual((record["pdb_id"], record["tier"]), (name, tier))
            self.assertEqual(prep.resolution_tier(record["declared_resolution_angstrom"]), tier)
            for key in ("held_out_allowed", "execution_ready", "historical_free_membership_verified"):
                self.assertIs(record[key], False)
            self.assertEqual(record["pins"], {k: prep.PINS[k] for k in (name + ".cif", name + "-sf.cif")})
            pins = list(record["pins"].values())
            projection = record["projection"]
            raw = record["source"]["raw_status"]
            self.assertEqual(record["role"] == "development_only", name in {"6QX0", "6LE5"})
            self.assertEqual(record["declared_free"] == raw["f"], name in {"6QX0", "6LE5"})
            if projection:
                self.assertEqual(projection["counts"]["free_rows"], raw["f"])
                self.assertEqual(projection["counts"]["pre_withholding_work_rows"], raw["o"])
                self.assertEqual(prep.resolution_tier(projection["minimum_spacing_angstrom"]), tier)
                self.assertEqual(record["source"]["deposited_codes"]["f"], [0])
                pins.append(projection["sha256"])
            else:
                self.assertEqual(name, "3G7M")
            self.assertEqual(tuple(pins), SUPPLEMENTAL_DEVELOPMENT_INPUTS[name])

    def test_intake_refuses_ids_and_hashes_before_reading_candidate(self):
        base = dict(target_id="T042", accession="1ABC", model_bytes=b"coordinates", mtz_bytes=b"data",
                    metadata_bytes=b"{}", ligand_cifs=(), mtz_selectors={})
        for accession, pins in SUPPLEMENTAL_DEVELOPMENT_INPUTS.items():
            for change in ({"accession": accession.lower()}, {"target_id": "case-" + accession.lower()}):
                with self.assertRaisesRegex(ValueError, "Reserved development accession"):
                    audit_candidate(**(base | change))
            for digest in pins:
                with self.assertRaisesRegex(ValueError, "Reserved development artifact"):
                    audit_candidate(**base, expected_model_sha256=digest)
                with self.assertRaisesRegex(ValueError, "Reserved development artifact"):
                    audit_candidate(**base, expected_mtz_sha256=digest)

    def test_dedup_rejects_development_controls_independently(self):
        for accession, pins in SUPPLEMENTAL_DEVELOPMENT_INPUTS.items():
            for changes in ({"accession": accession}, {"target_id": "T-" + accession},
                            {"parent_model_sha256": pins[0]}):
                candidate = _build_valid_inventory_fixture()
                candidate["candidate_targets"][0].update(changes)
                with self.assertRaisesRegex(ValueError, "Reserved development"):
                    bind_dedup_inventory(candidate)

    def test_source_role_conflict_and_forged_file(self):
        template = """data_input
loop_
_refln.index_h
_refln.index_k
_refln.index_l
_refln.F_meas_au
_refln.F_meas_sigma_au
_refln.status
_refln.crystal_id
_refln.wavelength_id
_refln.scale_group_code
_refln.pdbx_r_free_flag
1 0 0 0 1 f 1 1 1 0
0 1 0 9 1 o 1 1 1 1
0 0 1 5 1 x 1 1 1 1
"""
        rows, counts = prep.observations(gemmi.cif.read_string(template).sole_block())
        self.assertEqual(rows, [(1, 0, 0, 0, 1, 1), (0, 1, 0, 9, 1, 0)])
        self.assertEqual(counts["omitted"], {"x": 1})
        for bad in ("1 0 0 9 1 o 1 1 1 1", "0 1 0 9 1 o 1 1 1 0", "0 1 0 9 1 o 2 1 1 1"):
            with self.assertRaises(ValueError):
                prep.observations(gemmi.cif.read_string(template.replace("0 1 0 9 1 o 1 1 1 1", bad)).sole_block())
        # #2106: a consistent set of unidentified rows is still unidentified.
        for null in ("?", "."):
            for position in (0, 1, 2, None):
                ids = " ".join(null if position in (i, None) else "1" for i in range(3))
                data = template.replace(" 1 1 1 ", f" {ids} ")
                with self.subTest(null=null, position=position):
                    with self.assertRaisesRegex(ValueError, "one identified reflection dataset"):
                        prep.observations(gemmi.cif.read_string(data).sole_block())
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "6QX0.cif"
            path.write_text(template)
            with self.assertRaisesRegex(ValueError, "digest"):
                prep.checked(path.parent, path.name)


if __name__ == "__main__":
    unittest.main()
