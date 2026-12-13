#!/usr/bin/env python3
"""Source-join and interpretation regressions; no native execution or new scores."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest import mock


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

    def test_generated_pilot_metadata_cannot_mutate_verifier_expectations(self):
        cases = (
            ("comparison", "fixed_domain_paired_fit_supported", True,
             "comparison boundary"),
            ("independent_evidence", "status", "independently_verified",
             "independent-evidence limit"),
            ("method", "input_domain", "positive amplitudes only",
             "method and population definition"),
        )
        originals = {name: copy.deepcopy(getattr(CHECKER, name)) for name in
                     ("COMPARISON", "INDEPENDENT_EVIDENCE", "METHOD")}
        for field, key, value, refusal in cases:
            with self.subTest(field=field), mock.patch.multiple(
                CHECKER, **copy.deepcopy(originals)
            ):
                generated = CHECKER.build_matrix(ROOT)
                self.assertEqual(CHECKER.check_matrix(ROOT, generated)["status"], "verified")
                generated["rows"][0][field][key] = value
                with self.assertRaisesRegex(ValueError, refusal):
                    CHECKER.check_matrix(ROOT, generated)
                # This runs inside the patched module context: an original record
                # must still verify after a caller changes returned builder data.
                self.assertEqual(CHECKER.check_matrix(ROOT, self.document)["status"], "verified")
        self.assertEqual({name: getattr(CHECKER, name) for name in originals}, originals)

    def test_generated_source_pin_cannot_mutate_verifier_expectations(self):
        original_sources = copy.deepcopy(CHECKER.SOURCES)
        with mock.patch.object(CHECKER, "SOURCES", copy.deepcopy(original_sources)):
            generated = CHECKER.build_matrix(ROOT)
            self.assertEqual(CHECKER.check_matrix(ROOT, generated)["status"], "verified")
            generated["rows"][0]["sources"]["capture_manifest"]["sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "source identities"):
                CHECKER.check_matrix(ROOT, generated)
            self.assertEqual(CHECKER.check_matrix(ROOT, self.document)["status"], "verified")
        self.assertEqual(CHECKER.SOURCES, original_sources)

    def test_reordering_success_receipt_cannot_mutate_expected_row_order(self):
        original_ids = list(CHECKER.ROW_IDS)
        with mock.patch.object(CHECKER, "ROW_IDS", list(original_ids)):
            receipt = CHECKER.check_matrix(ROOT, self.document)
            self.assertEqual(receipt["status"], "verified")
            receipt["verified_row_ids"].sort()
            self.assertNotEqual(receipt["verified_row_ids"], original_ids)
            try:
                repeated = CHECKER.check_matrix(ROOT, self.document)
            except ValueError as error:
                self.fail(f"Reordering a success receipt changed verifier expectations: {error}")
            self.assertEqual(repeated["status"], "verified")
            self.assertEqual(repeated["verified_row_ids"], original_ids)
        self.assertEqual(CHECKER.ROW_IDS, original_ids)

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

    def test_refmac_convention_binds_actual_function_and_round9_caller(self):
        row = self._expanded_row("2VXN-Round9-conventions")
        self.assertEqual(CHECKER.check_matrix(ROOT, self.document)["status"], "verified")
        for name, path, function in (
            ("refmac_method", "scripts/bench_round8.py", "refmac_conv"),
            ("refmac_caller", "scripts/bench_round9.py", "regen_null"),
        ):
            with self.subTest(source=name):
                reference = row["sources"].get(name, {})
                self.assertEqual(reference.get("path"), path)
                self.assertEqual(reference.get("function"), function)
                self.assertEqual(reference.get("sha256"),
                                 hashlib.sha256((ROOT / path).read_bytes()).hexdigest())

    def test_old_negative_control_function_cannot_replace_round9_refmac_method(self):
        row = self._expanded_row("2VXN-Round9-conventions")
        row["sources"]["refmac_method"] = copy.deepcopy(CHECKER.CONTROL_METHOD)
        self._reject_expanded_row(row)

    def test_historical_fit_preserves_known_evaluator_and_documented_r4_data(self):
        row = self._expanded_row("1SAR-historical-fit-trajectory")
        self.assertEqual(CHECKER.check_matrix(ROOT, self.document)["status"], "verified")
        for stage in ("START", "R4", "R5", "R6"):
            with self.subTest(stage=stage):
                item = row["stages"][stage]
                for metric in ("r_work", "r_free"):
                    self.assertIn("phenix.model_vs_data", item["readouts"][metric]["estimator"])
                    self.assertIsNone(item["readouts"][metric]["denominator"]["count"])
                evidence = item.get("evaluator_evidence")
                self.assertIsInstance(evidence, dict)
                self.assertEqual(evidence["tool_ref"], "phenix.model_vs_data")
                source = evidence["source"]
                self.assertEqual(source["sha256"],
                                 hashlib.sha256((ROOT / source["path"]).read_bytes()).hexdigest())
                self.assertEqual(set(evidence["measurement_ids"]), {"r_work", "r_free"})
        r4 = row["stages"]["R4"]
        data = r4.get("documented_data_artifact")
        self.assertIsInstance(data, dict)
        self.assertEqual(data["member"], "data/1sar.mtz")
        self.assertEqual(data["sha256"],
                         "f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2")
        self.assertEqual(data["bytes"], 469312)
        self.assertEqual(r4.get("recorded_command"),
                         ["phenix.model_vs_data", "data/1sar_final.pdb", "data/1sar.mtz"])
        self.assertIn("not an effective runtime", r4.get("command_evidence_status", ""))
        for stage in ("START", "R5", "R6"):
            self.assertIsNone(row["stages"][stage].get("documented_data_artifact"))

    def test_omitted_documented_r4_data_is_refused(self):
        row = self._expanded_row("1SAR-historical-fit-trajectory")
        row["stages"]["R4"].pop("documented_data_artifact", None)
        self._reject_expanded_row(row)

    def test_wrong_documented_r4_data_identity_is_refused(self):
        row = self._expanded_row("1SAR-historical-fit-trajectory")
        row["stages"]["R4"].setdefault("documented_data_artifact", {})["sha256"] = "0" * 64
        self._reject_expanded_row(row)

    def test_unrelated_registry_change_does_not_redefine_historical_criterion(self):
        registry = ROOT / "ref/thresholds_and_standards.md"
        original = registry.read_bytes()
        changed = original + b"\n<!-- owned unrelated registry-comment change -->\n"
        read = CHECKER._regular_bytes

        def unrelated_change(path):
            return changed if path == registry else read(path)

        with mock.patch.object(CHECKER, "_regular_bytes", side_effect=unrelated_change):
            try:
                result = CHECKER.check_matrix(ROOT, self.document)
            except ValueError as error:
                self.fail(f"Unrelated registry text invalidated the historical criterion: {error}")
        self.assertEqual(result["status"], "verified")
        self.assertEqual(registry.read_bytes(), original)

    def _changed_applicable_criterion_fixture(self, original):
        old = "Require **|ΔR_work| ≤ 0.02**".encode("utf-8")
        new = "Require **|ΔR_work| ≤ 0.20**".encode("utf-8")
        lines = original.splitlines(keepends=True)
        indices = []
        for index, line in enumerate(lines):
            cells = line.split(b"|", 2)
            if (len(cells) == 3 and not cells[0].strip()
                    and cells[1].strip() == b"Independent-code-path R-work offset"):
                indices.append(index)
        self.assertEqual(len(indices), 1)
        index = indices[0]
        self.assertEqual(lines[index].count(old), 1)
        lines[index] = lines[index].replace(old, new, 1)
        return b"".join(lines)

    def test_changed_applicable_registry_criterion_is_still_refused(self):
        registry = ROOT / "ref/thresholds_and_standards.md"
        original = registry.read_bytes()
        changed = self._changed_applicable_criterion_fixture(original)
        read = CHECKER._regular_bytes

        def applicable_change(path):
            return changed if path == registry else read(path)

        with mock.patch.object(CHECKER, "_regular_bytes", side_effect=applicable_change):
            with self.assertRaisesRegex(
                ValueError, r"source digest mismatch: ref/thresholds_and_standards\.md|applicable R-work criterion"
            ):
                CHECKER.check_matrix(ROOT, self.document)
        self.assertEqual(registry.read_bytes(), original)

    def test_padded_duplicate_applicable_criterion_is_refused(self):
        registry = ROOT / "ref/thresholds_and_standards.md"
        original = registry.read_bytes()
        prefix = b"| Independent-code-path R-work offset |"
        rows = [line for line in original.splitlines(keepends=True) if line.startswith(prefix)]
        self.assertEqual(len(rows), 1)
        duplicate = rows[0].replace(prefix, b"|  Independent-code-path R-work offset |", 1)
        duplicate = duplicate.replace("Require **|ΔR_work| ≤ 0.02**".encode("utf-8"),
                                      "Require **|ΔR_work| ≤ 0.20**".encode("utf-8"), 1)
        self.assertNotEqual(duplicate, rows[0])
        changed = original + b"\n" + duplicate
        read = CHECKER._regular_bytes

        def duplicate_criterion(path):
            return changed if path == registry else read(path)

        with mock.patch.object(CHECKER, "_regular_bytes", side_effect=duplicate_criterion):
            with self.assertRaisesRegex(ValueError, "applicable R-work criterion"):
                CHECKER.check_matrix(ROOT, self.document)
        self.assertEqual(registry.read_bytes(), original)

    def test_applicable_change_fixture_preserves_unrelated_quoted_phrase(self):
        registry = ROOT / "ref/thresholds_and_standards.md"
        original = registry.read_bytes()
        quote = "\n<!-- unrelated historical quote: Require **|ΔR_work| ≤ 0.02** -->\n".encode("utf-8")
        quoted = original + quote
        changed = self._changed_applicable_criterion_fixture(quoted)
        self.assertTrue(changed.endswith(quote), "The unrelated quotation must remain unchanged")
        expected_row = b"| Independent-code-path R-work offset |"
        before_lines = quoted.splitlines(keepends=True)
        after_lines = changed.splitlines(keepends=True)
        self.assertEqual(len(before_lines), len(after_lines))
        changed_lines = [(before, after) for before, after in zip(before_lines, after_lines, strict=True)
                         if before != after]
        self.assertEqual(len(changed_lines), 1)
        self.assertTrue(changed_lines[0][0].startswith(expected_row))
        self.assertIn("Require **|ΔR_work| ≤ 0.20**".encode("utf-8"), changed_lines[0][1])
        read = CHECKER._regular_bytes

        def changed_row_with_unrelated_quote(path):
            return changed if path == registry else read(path)

        with mock.patch.object(CHECKER, "_regular_bytes", side_effect=changed_row_with_unrelated_quote):
            with self.assertRaisesRegex(ValueError, "applicable R-work criterion"):
                CHECKER.check_matrix(ROOT, self.document)
        self.assertEqual(registry.read_bytes(), original)

    def test_cohort_metadata_covers_all_retained_distribution_statistics(self):
        row = self._expanded_row("Round9-structure-aggregate")
        self.assertEqual(CHECKER.check_matrix(ROOT, self.document)["status"], "verified")
        self.assertIn("distribution summaries", row["estimator"])
        self.assertNotIn("median", row["units"])
        self.assertIn("delta-R-free fraction", row["units"])
        self.assertIn("n counts structures", row["units"])
        expected = {"min", "q25", "median", "q75", "max", "mean", "n"}
        for summary in row["retained_summaries"].values():
            self.assertEqual(set(summary), expected)

    def test_median_only_metadata_cannot_describe_full_distribution(self):
        row = self._expanded_row("Round9-structure-aggregate")
        row["estimator"] = "retained medians; no new statistic calculated by this verifier"
        row["units"] = "median delta-R-free fraction; n counts structures"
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
