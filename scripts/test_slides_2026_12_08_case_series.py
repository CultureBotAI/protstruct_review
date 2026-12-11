#!/usr/bin/env python3
"""Offline named-case provenance regressions; no rendering or scientific tools."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "data/coscientists/openscientist/slides_2026-12-08_case_series"
SPEC = importlib.util.spec_from_file_location("case_series_builder", PACKAGE / "build_deck.py")
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class TestNamedCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.deck, cls.claims, cls.figures, cls.sources, cls.store = builder.prepare()
        cls.slides = {row["id"]: row for row in cls.deck["slides"]}
        cls.recovery = cls.figures["fig04"]["summary"]

    def test_generated_source_replay_and_triplets(self) -> None:
        builder.generated_sources(builder.products(self.deck, self.claims, self.figures, self.sources), write=False)
        self.assertEqual([s["id"] for s in self.deck["slides"]], [f"S{i:02d}" for i in range(1, 39)])
        self.assertEqual(len([s for s in self.deck["slides"] if s["kind"] == "figure"]), 9)
        for index, slide in enumerate(self.deck["slides"]):
            if slide["kind"] == "figure":
                self.assertEqual(self.deck["slides"][index - 1]["kind"], "intro")
                self.assertEqual(self.deck["slides"][index + 1]["kind"], "results")
                for key in ("terms", "experiment", "reading"):
                    self.assertTrue(self.deck["slides"][index - 1][key])
        self.assertEqual(self.deck["slides"][-1]["title_general"], "Contributions.")

    def test_source_pins_claim_coverage_and_historical_identity(self) -> None:
        ids = {row["id"] for row in self.sources["citations"]}
        coverage = set()
        for row in self.claims["claims"]:
            self.assertTrue(set(row["source_ids"]) <= ids)
            self.assertTrue(row["evidence_locations"])
            coverage.update(row["slide_ids"])
        self.assertEqual(coverage, set(self.slides) - {"S36"})
        for source in self.sources["citations"]:
            raw = self.store.read(source["path"], source["commit"])
            self.assertEqual(builder.base.sha256(raw), source["sha256"])
        for fid in ("fig01", "fig02", "fig03"):
            self.assertEqual(self.figures[fid]["scientific_source_commit"], builder.base.HISTORICAL_COMMIT)
            historical = self.figures[fid]["historical"]
            self.assertTrue(historical["sources"])
            self.assertTrue(all(s["revision"] == builder.base.HISTORICAL_COMMIT for s in historical["sources"]))
        original = self.store.json(f"{builder.BASE_PACKAGE}/deck.json", builder.SOURCE_COMMIT)
        original_by_id = {s["id"]: s for s in original["slides"]}
        for sid in ("S27", "S28", "S29", "S30", "S31", "S32"):
            before, after = copy.deepcopy(original_by_id[sid]), copy.deepcopy(self.slides[sid])
            before.pop("section")
            after.pop("section")
            self.assertEqual(before, after, sid)

    def test_seven_r_two_h_retains_marginal_registered_success(self) -> None:
        case = self.recovery["cases"]["7R2H"]
        self.assertTrue(case["historical_recovery_success"])
        self.assertEqual(case["status"], "completed")
        p, r = case["states"]["perturbed"], case["states"]["recovered"]
        self.assertEqual(p["delta_rfree"], {"PHENIX": 0.2872, "Gemmi": 0.2863, "REFMAC": 0.2766})
        self.assertEqual(r["delta_rfree"], {"PHENIX": 0.0110, "Gemmi": 0.0110, "REFMAC": 0.0119})
        self.assertEqual(r["historical_verdict"], "not-degraded")
        self.assertTrue(r["flags"]["F-data"])
        self.assertFalse(r["fit_degraded"])
        self.assertEqual(p["conflicts"], [])
        self.assertEqual(r["conflicts"], [])
        self.assertEqual([p["raw_all_shared_ca_rmsd_angstrom"], r["raw_all_shared_ca_rmsd_angstrom"]], [0.2769, 0.0156])
        limits = self.recovery["historical_fit_thresholds"]
        self.assertLess(r["delta_rfree"]["PHENIX"], limits["d_phenix"])
        self.assertGreater(r["delta_rfree"]["Gemmi"], limits["d_gemmi"])
        self.assertGreater(r["delta_rfree"]["REFMAC"], limits["d_refmac"])

    def test_six_q_zero_one_is_partial_recovery_and_denominators_are_scoped(self) -> None:
        case = self.recovery["cases"]["6Q01"]
        self.assertFalse(case["historical_recovery_success"])
        p, r = case["states"]["perturbed"], case["states"]["recovered"]
        self.assertEqual(p["delta_rfree"], {"PHENIX": 0.2762, "Gemmi": 0.2761, "REFMAC": 0.2341})
        self.assertEqual(r["delta_rfree"], {"PHENIX": 0.0341, "Gemmi": 0.0351, "REFMAC": 0.0239})
        self.assertEqual(r["historical_verdict"], "FIT-DEGRADED")
        self.assertTrue(r["fit_degraded"])
        self.assertEqual([p["raw_all_shared_ca_rmsd_angstrom"], r["raw_all_shared_ca_rmsd_angstrom"]], [0.2417, 0.0462])
        for subject, subset_n in (("7R2H", 114), ("6Q01", 98)):
            for row in self.recovery["cases"][subject]["states"].values():
                self.assertIsNone(row["all_shared_ca_count"])
                self.assertEqual(row["unmasked_subset_count"], subset_n)
        self.assertEqual(self.recovery["delta_rfree_unit"], "fraction")
        self.assertIn("state minus deposited", self.recovery["delta_rfree_definition"])
        self.assertIn("no superposition", self.recovery["coordinate_selection"])
        self.assertIn("ISOT", self.recovery["refmac_convention"])
        self.assertIsNone(self.recovery["current_criterion_binding"])
        self.assertFalse(self.recovery["new_quality_grade"])

    def test_success_promotion_missing_channel_and_regraded_thresholds_refuse(self) -> None:
        original = self.store.json(builder.ROUND4, builder.SOURCE_COMMIT)
        mutations = (
            ("6Q01", lambda r: r.update(recovery_success=True)),
            ("7R2H", lambda r: r["recovered"]["numbers"].update(d_refmac=None)),
            ("7R2H", lambda r: r["recovered"]["flags"].update({"F-data": False})),
            ("7R2H", lambda r: r["recovered"].update(fit_degraded=True)),
        )
        for subject, mutate in mutations:
            changed = copy.deepcopy(original)
            mutate(builder.one(changed["rows"], "pdb_id", subject))
            with self.assertRaises(builder.DeckError):
                builder.round4_summary(changed)
        changed = copy.deepcopy(original)
        changed["run"]["fit_thresholds"]["d_phenix"] = 0.01200
        with self.assertRaisesRegex(builder.DeckError, "Historical Round-4"):
            builder.round4_summary(changed)

    def test_one_sar_distinguishes_inventory_displacement_and_historical_fit(self) -> None:
        summary = self.figures["fig07"]["summary"]
        self.assertEqual([s["stage"] for s in summary["stages"]], ["START", "R4", "R5", "R6"])
        self.assertEqual([s["historical_phenix_rfree"] for s in summary["stages"]], [0.3956, 0.2116, 0.2104, 0.2068])
        self.assertEqual(summary["packaged_final_stage"], "R4")
        self.assertFalse(summary["r7"]["coordinates_retained_in_archive"])
        self.assertIsNone(summary["r7"]["plotted_rfree"])
        self.assertEqual(summary["ca"]["matched_atom_count"], 192)
        self.assertEqual(summary["ca"]["kabsch_superposed_rmsd_angstrom"], 0.4191)
        self.assertEqual(summary["ca"]["raw_rmsd_angstrom"], 0.4229)
        self.assertEqual([summary["water_inventory"][k] for k in ("start", "r4")], [0, 146])
        self.assertFalse(summary["independently_remeasured_rfree_trajectory"])
        self.assertIn("historical PHENIX", summary["rfree_evidence_kind"])
        frozen = self.store.json(builder.ASSESSMENT, builder.SOURCE_COMMIT)
        frozen["case_study_1sar"]["missing_conflicting_and_inapplicable_evidence"] = [
            {"description": "Deliberately bogus frozen narrative; do not read."}]
        self.assertEqual(builder.one_sar_summary(frozen), summary)

    def test_visible_limits_and_original_source_files_stay_separate(self) -> None:
        def visible(sid: str) -> str:
            row = self.slides[sid]
            return " ".join([row[k] for k in ("title_general", "subtitle_technical", "message", "caption")] + row["bullets"])
        self.assertIn("residual", visible("S19"))
        self.assertIn("F-data=true", visible("S19"))
        self.assertIn("FIT-DEGRADED", visible("S22"))
        self.assertIn("not retained", visible("S18"))
        self.assertIn("not retained", visible("S21"))
        self.assertIn("Kabsch", visible("S07"))
        self.assertIn("historical PHENIX", visible("S06"))
        self.assertIn("independent_oracle=false", visible("S29"))
        self.assertIn("unproven", visible("S32"))
        self.assertIn("synthetic", visible("S34").lower())
        self.assertNotEqual(PACKAGE, ROOT / builder.BASE_PACKAGE)
        for name in ("deck.json", "claims.json", "build_deck.py"):
            self.assertEqual((ROOT / builder.BASE_PACKAGE / name).read_bytes(),
                             self.store.read(f"{builder.BASE_PACKAGE}/{name}", builder.SOURCE_COMMIT))


if __name__ == "__main__":
    unittest.main()
