#!/usr/bin/env python3
"""Offline rehearsal provenance checks; no rendering or scientific execution."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "rehearsal_deck", ROOT / "scripts/adhoc/build_rehearsal_deck_2026_12_12.py")
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class TestRehearsalEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.deck, cls.claims, cls.figures, cls.sources, cls.store = builder.prepare()
        cls.slides = {row["id"]: row for row in cls.deck["slides"]}

    def test_generated_sources_and_case_first_sequence(self) -> None:
        builder.generated_sources(builder.products(self.deck, self.claims, self.figures, self.sources), write=False)
        self.assertEqual(len(self.slides), 38)
        self.assertEqual(self.deck["date"], "2026-12-12")
        self.assertEqual(self.slides["S03"]["figure_id"], "fig07")
        self.assertEqual(self.slides["S06"]["figure_id"], "fig06")
        self.assertEqual(self.slides["S15"]["figure_id"], "fig03")
        self.assertEqual(self.slides["S18"]["figure_id"], "fig10")
        self.assertEqual(self.slides["S38"]["title_general"], "Contributions.")
        for index, slide in enumerate(self.deck["slides"]):
            if slide["kind"] == "figure":
                self.assertEqual(self.deck["slides"][index - 1]["kind"], "intro")
                self.assertEqual(self.deck["slides"][index + 1]["kind"], "results")

    def test_released_panels_keep_exact_bytes_and_original_scientific_context(self) -> None:
        for fid in (f"fig{i:02d}" for i in range(1, 10)):
            figure = self.figures[fid]
            pin = figure["released_panel"]
            self.assertEqual(pin["path"], f"{builder.RELEASED}/rendered/figures/{fid}.png")
            self.assertEqual(builder.base.sha256(self.store.read(pin["path"], pin["commit"])), pin["sha256"])
            self.assertEqual(figure["mode"], "released_panel_exact_copy")
            self.assertFalse(figure["new_execution"])
        for fid in ("fig01", "fig02", "fig03"):
            self.assertEqual(self.figures[fid]["scientific_source_commit"], builder.base.HISTORICAL_COMMIT)
        sar = self.figures["fig07"]["summary"]
        self.assertEqual(sar["ca"]["matched_atom_count"], 192)
        self.assertEqual(sar["ca"]["kabsch_superposed_rmsd_angstrom"], 0.4191)
        self.assertEqual(sar["ca"]["raw_rmsd_angstrom"], 0.4229)
        self.assertFalse(sar["independently_remeasured_rfree_trajectory"])
        self.assertIsNone(sar["r7"]["plotted_rfree"])
        controls = self.figures["fig06"]["summary"]["cases"]
        for subject, rmsd, subset, success, verdict in (
            ("7R2H", 0.0156, 114, True, "not-degraded"),
            ("6Q01", 0.0462, 98, False, "FIT-DEGRADED"),
        ):
            case = controls[subject]
            recovered = case["states"]["recovered"]
            self.assertEqual(recovered["raw_all_shared_ca_rmsd_angstrom"], rmsd)
            self.assertIsNone(recovered["all_shared_ca_count"])
            self.assertEqual(recovered["unmasked_subset_count"], subset)
            self.assertIs(case["historical_recovery_success"], success)
            self.assertEqual(recovered["historical_verdict"], verdict)
            self.assertTrue(recovered["flags"]["F-data"])

    def test_baseline_identity_does_not_promote_later_mtz_or_scientific_admission(self) -> None:
        summary = self.figures["fig10"]["summary"]
        self.assertEqual([(row["case_id"], row["matched"]) for row in summary["rows"]],
                         [("2VXN", 4), ("7R2H", 3), ("6Q01", 3)])
        original = self.store.json(builder.BASELINE, builder.SOURCE_COMMIT)
        for change in ("match", "bridge", "admission", "prestrip"):
            record = copy.deepcopy(original)
            mtz = next(row for row in record["entries"] if row["case_id"] == "7R2H" and row["role"] == "mtz")
            if change == "match":
                mtz["historical_identity_match"] = True
            elif change == "bridge":
                mtz["later_chain"]["bridge_to_round4"] = True
            elif change == "admission":
                record["limits"]["scientific_admission"] = True
            else:
                mtz["later_chain"]["round6_pre_strip_sha256"] = "0" * 64
            with self.assertRaises(builder.DeckError, msg=change):
                builder.baseline_summary(record)

    def test_pilot_domain_failure_and_selected_triplet_remain_explicit(self) -> None:
        pilot = self.claims["pilot"]
        audit = pilot["audit"]
        self.assertEqual(audit["audit_status"], "not_preserved")
        self.assertEqual([audit[k]["eligible_rows"] for k in ("input", "output")], [7228, 7217])
        self.assertEqual([audit[k]["free_rows"] for k in ("input", "output")], [723, 723])
        self.assertEqual(audit["added_all_nan_rows"], 14)
        self.assertEqual(len(audit["invalidated_input_hkls"]), 11)
        record = self.store.json(builder.PILOT, builder.SOURCE_COMMIT)
        for key, value in (("audit_status", "preserved"), ("input_labels", ["all columns"])):
            changed = copy.deepcopy(record)
            changed["capture_report"]["reflection_retention"]["audit"][key] = value
            with self.assertRaises(builder.DeckError):
                builder.pilot_summary(changed)
        visible = " ".join(self.slides["S33"]["bullets"])
        self.assertIn("Eligible input: 7,228. Eligible output: 7,217.", visible)
        self.assertIn("selected F / SIGF / flag triplet", visible)
        outcome = " ".join(self.slides["S34"]["bullets"])
        self.assertIn("original outer collector: return 2", outcome)
        self.assertIn("Corrected offline replay: return 0", outcome)

    def test_every_authored_slide_is_bound_to_sources_and_exact_text(self) -> None:
        citations = {row["id"] for row in self.sources["citations"]}
        text_claims = [row for row in self.claims["claims"] if row["id"].startswith("TEXT_")]
        opening_sources = {row["id"] for row in self.slides["S01"]["sources"]}
        self.assertTrue({"CASE_NUM", "CASE_FIX", "ROUND4", "R4_READOUT", "R9", "BASEID"}
                        <= opening_sources)
        opening_claim = next(row for row in text_claims if row["id"] == "TEXT_S01")
        self.assertEqual(set(opening_claim["source_ids"]), opening_sources)
        self.assertEqual({row["slide_ids"][0] for row in text_claims}, set(self.slides))
        for claim in text_claims:
            self.assertTrue(claim["source_ids"])
            self.assertTrue(set(claim["source_ids"]) <= citations)
            self.assertTrue(claim["evidence_locations"])
            slide = self.slides[claim["slide_ids"][0]]
            raw = builder.json.dumps(slide, sort_keys=True, ensure_ascii=False).encode()
            self.assertEqual(claim["authored_slide_sha256"], builder.base.sha256(raw))
        for row in self.sources["citations"]:
            self.assertEqual(builder.base.sha256(self.store.read(row["path"], row["commit"])), row["sha256"])
        archive_pins = [pin for pin in self.store.all_pins() if pin.get("source_mode")]
        self.assertEqual(len(archive_pins), 3)
        for pin in archive_pins:
            self.assertTrue(pin["path"].startswith(builder.PACKAGE + "/sources/"))
            self.assertTrue(pin["origin_path"].startswith("ref/research/"))
            self.assertIn("pending", pin["review_status_at_authoring"])

    def test_same_case_refmac_endpoints_and_case_identity_limits_are_visible(self) -> None:
        endpoints = " ".join(self.slides["S16"]["bullets"])
        for text in ("ISOT: 0.1712 → 0.1590", "ANIS: 0.1371 → 0.1501", "−0.0122", "+0.0130"):
            self.assertIn(text, endpoints)
        self.assertIn("isotropic atomic displacement parameters", endpoints)
        self.assertIn("preserves deposited anisotropy", endpoints)
        self.assertNotIn("released deck", endpoints)
        self.assertIn("1NAR", " ".join(self.slides["S36"]["bullets"]))
        self.assertIn("unresolved", " ".join(self.slides["S36"]["bullets"]))

    def test_control_status_fields_stay_in_notes_with_plain_language_takeaways(self) -> None:
        for sid in ("S10", "S13"):
            visible = " ".join(self.slides[sid]["bullets"])
            for field in ("recovery_success=", "fit_degraded=", "F-data="):
                self.assertNotIn(field, visible)
                self.assertIn(field, self.slides[sid]["notes"])
        self.assertIn("passes the historical combined rule", self.slides["S10"]["title_general"])
        self.assertIn("exceeds all three historical fit limits", self.slides["S13"]["title_general"])


if __name__ == "__main__":
    unittest.main()
