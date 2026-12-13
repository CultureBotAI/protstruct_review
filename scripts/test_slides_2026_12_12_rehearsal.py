#!/usr/bin/env python3
"""Offline rehearsal provenance checks; no rendering or scientific execution."""

from __future__ import annotations

import copy
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
from pathlib import Path
import unittest
from unittest import mock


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

    def test_current_qualification_keeps_landed_and_historical_sources_distinct(self) -> None:
        landed = "519a6a9f09e307dcf54433aee240a18efa7e51fb"
        expected = {
            "QUAL_CURRENT": (
                "ref/research/retained_case_evaluator_qualification_2026-12-12.md",
                "7fac50567883c2b581d7e3987cfdbf7996a4b6221bbab296285bc856dd7551de"),
            "QUALDATA_CURRENT": (
                "ref/research/data/retained_case_evaluator_qualification_2026-12-12.json",
                "4490ef88afcf08d37e60c51f02a78e27f00586be85059f166f02f7f9e50393dd"),
        }
        citations = {row["id"]: row for row in self.sources["citations"]}
        for source_id, (path, digest) in expected.items():
            current = citations[source_id]
            self.assertEqual((current["commit"], current["path"], current["sha256"]),
                             (landed, path, digest))
        for source_id, digest in (
            ("QUAL", "254c480ec72bc7fc979e5bc87520498385e9ec891f6ea6da6dfbd81f210b1a72"),
            ("QUALDATA", "1e8bb44f3e6315abbc8a5667cfb3771018c43ddd72f4270e9b615a91da8f64f6"),
        ):
            archived = citations[source_id]
            self.assertEqual(archived["commit"], "70b30e21f7904510ea9e3721671ce0ad69bc8a3f")
            self.assertEqual(archived["source_mode"], "archived_exact_source_bytes")
            self.assertEqual(archived["sha256"], digest)
            self.assertTrue(archived["path"].startswith(builder.PACKAGE + "/sources/"))
        for slide_id, source_ids in {
            "S19": {"BASEID", "BASEGAP", "QUAL", "QUALDATA", "QUAL_CURRENT"},
            "S36": {"QUAL_CURRENT", "QUALDATA_CURRENT", "BASEID", "BASEGAP"},
            "S37": {"MANUSCRIPT", "QUAL_CURRENT", "PILOTRUN"},
        }.items():
            self.assertEqual({row["id"] for row in self.slides[slide_id]["sources"]}, source_ids)
        self.assertIn("pending-review state at authoring", self.slides["S19"]["notes"])
        for source_id, (path, _) in expected.items():
            with self.subTest(changed_expected_hash=source_id):
                with mock.patch.dict(builder.QUAL_CURRENT_SHA256, {source_id: "0" * 64}):
                    with self.assertRaises(builder.DeckError) as refusal:
                        builder.prepare()
                self.assertEqual(str(refusal.exception), f"Source hash mismatch: {landed}:{path}")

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

    def test_1sar_caption_names_selected_retained_stages(self) -> None:
        claim = next(row for row in self.claims["claims"] if row["id"] == "C11")
        self.assertEqual([row["stage"] for row in self.figures["fig07"]["summary"]["stages"]],
                         ["START", "R4", "R5", "R6"])
        source = next(row for row in self.sources["citations"] if row["id"] == "CASE_NUM")
        retained = self.store.json(source["path"], source["commit"])
        trajectory = retained["case_study_1sar"]["change_relative_to_input"][
            "model_composition_and_experimental_fit_trajectory"][
            "r_factor_trajectory_across_retained_eval_and_logs"]
        self.assertEqual(trajectory["round2_intermediate_phenix"]["archive_member"],
                         "data/1sar_round2.pdb")
        self.assertEqual(trajectory["round3_intermediate_phenix"]["archive_member"],
                         "data/1sar_round3.pdb")
        self.assertIn("selected retained stages", claim["claim"].lower())
        self.assertIn("selected retained stages", self.slides["S03"]["caption"].lower())
        for stage in ("R2", "R3"):
            self.assertIn(stage, self.slides["S03"]["notes"])
        self.assertIn("not shown", self.slides["S03"]["notes"])

    def test_inherited_claims_map_to_current_supporting_slides(self) -> None:
        expected = {
            "C01": ["S01", "S38"],
            "C04": ["S20", "S21", "S22"],
            "C05": ["S23", "S24", "S25"],
            "C06": ["S14", "S15", "S16"],
            "C07": ["S16"],
            "C11": ["S02", "S03"],
            "C12": ["S27", "S28", "S29"],
            "C13": ["S28", "S29"],
            "C14": ["S30", "S31", "S32"],
            "C15": ["S30", "S32"],
            "C16": ["S29"],
            "CASE_1SAR": ["S02", "S03", "S04"],
            "CASE_7R2H": ["S05", "S06", "S07", "S08", "S09", "S10"],
            "CASE_6Q01": ["S05", "S06", "S07", "S11", "S12", "S13"],
            "CASE_RULE_CONTEXT": ["S05", "S06", "S07", "S08", "S10", "S11", "S13"],
            "NULL_NOT_RECOVERY": ["S16"],
        }
        actual = {row["id"]: row["slide_ids"] for row in self.claims["claims"]
                  if "origin_claim_id" in row}
        self.assertEqual(actual, expected)
        self.assertIn("2,882", self.slides["S28"]["notes"])
        self.assertIn("1,394", self.slides["S31"]["notes"])

    def test_inherited_claims_preserve_original_slide_ids(self) -> None:
        released = builder.json.loads((ROOT / builder.RELEASED / "claims.json").read_bytes())
        originals = {row["id"]: row for row in released["claims"]}
        for claim in self.claims["claims"]:
            if "origin_claim_id" in claim:
                self.assertEqual(claim.get("origin_slide_ids"),
                                 originals[claim["origin_claim_id"]]["slide_ids"], claim["id"])

    def test_current_claim_mapping_refuses_rewritten_closing_slide(self) -> None:
        for claim_id in ("C12", "C14"):
            with self.subTest(claim_id=claim_id):
                claims = copy.deepcopy(self.claims)
                claim = next(row for row in claims["claims"] if row["id"] == claim_id)
                claim["slide_ids"] = ["S38"]
                with self.assertRaisesRegex(builder.DeckError,
                                            f"Claim slide mapping changed: {claim_id}"):
                    builder.products(self.deck, claims, self.figures, self.sources)

    def test_rehearsal_copies_match_pinned_released_panels(self) -> None:
        for fid in (f"fig{i:02d}" for i in range(1, 10)):
            with self.subTest(figure_id=fid):
                pin = self.figures[fid]["released_panel"]
                copy_bytes = (builder.HERE / "rendered/figures" / f"{fid}.png").read_bytes()
                self.assertEqual(builder.base.sha256(copy_bytes), pin["sha256"])
                self.assertEqual(copy_bytes, self.store.read(pin["path"], pin["commit"]))

    def test_check_only_refuses_substituted_rehearsal_panel(self) -> None:
        original_read_bytes = Path.read_bytes
        copied_panel = builder.HERE / "rendered/figures/fig01.png"
        substitute = (builder.HERE / "rendered/figures/fig02.png").read_bytes()
        before = copied_panel.read_bytes()
        self.assertNotEqual(before, substitute)
        substituted_reads = []

        def substituted_read_bytes(path: Path) -> bytes:
            if path == copied_panel:
                substituted_reads.append(path)
                return substitute
            return original_read_bytes(path)

        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(Path, "read_bytes", substituted_read_bytes):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                status = builder.main(["--check-only"])
        self.assertEqual(status, 1, "A substituted rehearsal panel must be refused")
        self.assertIn("Rehearsal panel changed: fig01", stderr.getvalue())
        self.assertEqual(substituted_reads, [copied_panel])
        self.assertNotIn("Verified 38 slides", stdout.getvalue())
        self.assertEqual(copied_panel.read_bytes(), before)

    def test_documented_full_export_uses_fresh_temp_destination(self) -> None:
        readme = (builder.HERE / "README.md").read_text(encoding="utf-8")
        commands = [line for line in readme.splitlines()
                    if "build_rehearsal_deck_2026_12_12.py --output " in line]
        self.assertEqual(len(commands), 1)
        output = commands[0].split("--output ", 1)[1].split()[0]
        self.assertTrue(output.startswith(".temp/"),
                        "Full export must use a fresh .temp/ path, not committed rendered/")
        self.assertNotIn("..", Path(output).parts)
        self.assertIn("fresh", readme.lower())

    def test_existing_export_is_refused_before_rendering(self) -> None:
        with mock.patch.object(builder.base, "render_dependencies") as render:
            with self.assertRaisesRegex(builder.DeckError, "Output must be a fresh directory"):
                builder.export(self.deck, self.figures, self.store,
                               f"{builder.PACKAGE}/rendered", None)
        render.assert_not_called()


if __name__ == "__main__":
    unittest.main()
