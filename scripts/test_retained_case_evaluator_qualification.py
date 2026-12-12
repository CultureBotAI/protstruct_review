#!/usr/bin/env python3
"""Source-join and interpretation regressions; no native execution or new scores."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts/adhoc/check_retained_case_evaluators_2026_12_12.py"
SPEC = importlib.util.spec_from_file_location("case_evaluator_qualification", HELPER)
assert SPEC is not None and SPEC.loader is not None
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class RetainedCaseEvaluatorQualificationTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((ROOT / CHECKER.MATRIX).read_bytes())
        self.row = next(row for row in self.document["rows"]
                        if row["row_id"] == "1SAR-pilot-T03-retention")

    def test_actual_retained_row_verifies_without_promoting_retention(self):
        before = copy.deepcopy(self.document)
        result = CHECKER.check_matrix(ROOT, self.document)
        self.assertEqual(result["status"], "verified")
        self.assertIn("1SAR-pilot-T03-retention", result["verified_row_ids"])
        self.assertEqual(result["retention_status"], "not_preserved")
        self.assertIs(result["scientific_admission"], False)
        self.assertIs(result["native_execution_performed"], False)
        self.assertIs(result["mtz_audit_reexecuted"], False)
        self.assertIs(result["independent_oracle_established"], False)
        self.assertIs(self.row["comparison"]["fixed_domain_paired_fit_supported"], False)
        self.assertIs(result["all_case_artifacts_available"], False)
        self.assertIs(result["prospective_qualification_complete"], False)
        self.assertEqual(result["row_count"], 8)
        self.assertEqual(self.document, before)

    def test_wrong_subject_or_same_subject_wrong_stage_is_refused(self):
        for field, value in (("case_id", "2VXN"), ("endpoint", "historical packaged R4")):
            with self.subTest(field=field):
                document = copy.deepcopy(self.document)
                document["rows"][0][field] = value
                with self.assertRaisesRegex(ValueError, "case identity"):
                    CHECKER.check_matrix(ROOT, document)

    def test_coherent_mtz_role_swap_is_refused(self):
        artifacts = self.row["artifacts"]
        artifacts["baseline_data"], artifacts["endpoint_data"] = (
            artifacts["endpoint_data"], artifacts["baseline_data"])
        with self.assertRaisesRegex(ValueError, "artifact role"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_same_count_changed_hkl_membership_is_refused(self):
        hkls = self.row["readout"]["audit"]["invalidated_input_hkls"]
        self.assertEqual(len(hkls), 11)
        hkls[0] = [0, 20, 11]
        self.assertEqual(len(hkls), 11)
        with self.assertRaisesRegex(ValueError, "retained audit projection"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_changed_eligible_population_is_refused(self):
        self.row["readout"]["audit"]["output"]["eligible_rows"] = 7228
        with self.assertRaisesRegex(ValueError, "retained audit projection"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_numeric_boolean_substitution_is_refused(self):
        self.row["readout"]["audit"]["free_value"] = True
        with self.assertRaisesRegex(ValueError, "retained audit projection"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_changed_selected_column_order_is_refused(self):
        self.row["readout"]["audit"]["input_labels"][:2] = ["SIGF-obs", "F-obs"]
        with self.assertRaisesRegex(ValueError, "retained audit projection"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_retention_status_promotion_is_refused(self):
        self.row["readout"]["audit"]["audit_status"] = "preserved"
        with self.assertRaisesRegex(ValueError, "retained audit projection"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_paired_fit_or_benefit_promotion_is_refused(self):
        for field in ("fixed_domain_paired_fit_supported", "refinement_benefit_supported"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.document)
                document["rows"][0]["comparison"][field] = True
                with self.assertRaisesRegex(ValueError, "comparison boundary"):
                    CHECKER.check_matrix(ROOT, document)

    def test_independent_oracle_promotion_is_refused(self):
        self.row["independent_evidence"]["status"] = "independently_verified"
        with self.assertRaisesRegex(ValueError, "independent-evidence limit"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_false_source_receipt_is_refused(self):
        self.row["sources"]["capture_manifest"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source identities"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_readiness_promotion_is_refused(self):
        self.row["holds"]["development_frozen"] = True
        with self.assertRaisesRegex(ValueError, "capture holds"):
            CHECKER.check_matrix(ROOT, self.document)

    def _expanded_row(self, row_id):
        return next(row for row in self.document["rows"] if row["row_id"] == row_id)

    def _reject_expanded_row(self, row):
        with self.assertRaisesRegex(ValueError, row["row_id"] + " readout/method/population/comparison"):
            CHECKER.check_matrix(ROOT, self.document)

    def test_actual_expanded_populations_and_contexts_remain_distinct(self):
        CHECKER.check_matrix(ROOT, self.document)
        coordinates = self._expanded_row("1SAR-START-R4-coordinates-inventory")["readouts"]
        self.assertEqual(coordinates["raw_ca_rmsd"]["value"], 0.4229)
        self.assertEqual(coordinates["aligned_ca_rmsd"]["value"], 0.4191)
        self.assertEqual(coordinates["raw_ca_rmsd"]["denominator"]["atom_count"], 192)
        for case, count, success in (("7R2H", 114, True), ("6Q01", 98, False)):
            row = self._expanded_row(case + "-Round4-recovery")
            self.assertIs(row["historical_recovery_success"], success)
            for state in row["states"].values():
                self.assertIsNone(state["raw_all_shared_ca_rmsd"]["denominator"]["atom_count"])
                self.assertEqual(state["raw_unmasked_ca_rmsd"]["denominator"]["atom_count"], count)
        native = self._expanded_row("1SAR-START-native-T05")
        self.assertEqual(native["producers"]["standalone"]["collections"]["prepared_source_keys"]["count"], 2882)
        self.assertEqual(native["producers"]["standalone"]["clashscore"]["denominator"]["count"], 2884)
        self.assertIs(native["hydrogen_coordinates_equal"], False)
        self.assertIs(native["causal_decomposition_established"], False)
        convention = self._expanded_row("2VXN-Round9-conventions")["channels"]
        self.assertEqual(convention["refmac_isot"]["delta"]["value"], -0.0122)
        self.assertEqual(convention["refmac_anis"]["delta"]["value"], 0.013)

    def test_historical_endpoint_stage_swap_is_refused(self):
        row = self._expanded_row("1SAR-historical-fit-trajectory")
        row["stages"]["R4"]["artifact"] = copy.deepcopy(row["stages"]["R6"]["artifact"])
        self._reject_expanded_row(row)

    def test_log_only_r7_cannot_become_coordinate_endpoint(self):
        row = self._expanded_row("1SAR-historical-fit-trajectory")
        row["R7"]["coordinate_artifact"] = copy.deepcopy(row["stages"]["R6"]["artifact"])
        self._reject_expanded_row(row)

    def test_raw_and_aligned_ca_estimators_cannot_be_swapped(self):
        row = self._expanded_row("1SAR-START-R4-coordinates-inventory")
        readouts = row["readouts"]
        readouts["raw_ca_rmsd"], readouts["aligned_ca_rmsd"] = (
            readouts["aligned_ca_rmsd"], readouts["raw_ca_rmsd"])
        self._reject_expanded_row(row)

    def test_unmasked_count_cannot_be_borrowed_for_all_shared_atoms(self):
        row = self._expanded_row("7R2H-Round4-recovery")
        state = row["states"]["recovered"]
        state["raw_all_shared_ca_rmsd"]["denominator"]["atom_count"] = (
            state["raw_unmasked_ca_rmsd"]["denominator"]["atom_count"])
        self._reject_expanded_row(row)

    def test_declared_control_input_cannot_claim_observed_raw_bytes(self):
        row = self._expanded_row("6Q01-Round4-recovery")
        row["baseline_artifact"]["evidence_status"] = "actual retained raw input bytes verified"
        self._reject_expanded_row(row)

    def test_later_anis_convention_cannot_replace_historical_isot(self):
        row = self._expanded_row("7R2H-Round4-recovery")
        row["states"]["recovered"]["fit"]["refmac"]["estimator"] = (
            self._expanded_row("2VXN-Round9-conventions")["channels"]["refmac_anis"]["delta"]["estimator"])
        self._reject_expanded_row(row)

    def test_rwork_envelope_cannot_become_rfree_acceptance(self):
        row = self._expanded_row("2VXN-Round9-conventions")
        row["criterion_limit"] = "bin-rescaled R-free values pass the matched-radii R-work envelope of ±0.02"
        self._reject_expanded_row(row)

    def test_t05_selected_source_count_cannot_replace_score_denominator(self):
        row = self._expanded_row("1SAR-START-native-T05")
        standalone = row["producers"]["standalone"]
        standalone["clashscore"]["denominator"]["count"] = (
            standalone["collections"]["prepared_source_keys"]["count"])
        self._reject_expanded_row(row)

    def test_same_count_t05_membership_substitution_is_refused(self):
        row = self._expanded_row("1SAR-START-native-T05")
        collection = row["producers"]["standalone"]["collections"]["prepared_source_keys"]
        self.assertEqual(collection["count"], 2882)
        collection["canonical_json_sha256"] = "0" * 64
        self._reject_expanded_row(row)

    def test_equal_hydrogen_keys_cannot_promote_coordinate_equality(self):
        row = self._expanded_row("1SAR-START-native-T05")
        row["hydrogen_coordinates_equal"] = True
        self._reject_expanded_row(row)

    def test_cohort_membership_cannot_change_with_counts_unchanged(self):
        row = self._expanded_row("Round9-structure-aggregate")
        ids = row["population"]["phenix_and_gemmi_pdb_ids"]
        self.assertEqual(len(ids), 22)
        ids[0] = "1SAR"
        self.assertEqual(len(ids), 22)
        self._reject_expanded_row(row)

    def test_cohort_structure_counts_cannot_be_claimed_as_reflections(self):
        row = self._expanded_row("Round9-structure-aggregate")
        row["population"]["count_unit"] = "reflections"
        self._reject_expanded_row(row)


if __name__ == "__main__":
    unittest.main()
