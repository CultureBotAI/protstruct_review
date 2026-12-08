#!/usr/bin/env python3
"""Focused provenance, scope, destination, and one-slide export checks.

The full deck is exported once during presentation acceptance, followed by human
inspection. This suite does not repeatedly render the whole deck. Only an absent
optional slides dependency skips the canary; a broken import is a test failure.
"""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "data/coscientists/openscientist/slides_2026-12-08"
SPEC = importlib.util.spec_from_file_location("slides_2026_12_08_builder", PACKAGE / "build_deck.py")
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
SLIDE_IDS = [f"S{index:02d}" for index in range(1, 39)]
FIGURE_SLIDES = {
    "S06": "fig07", "S09": "fig01", "S12": "fig02", "S15": "fig03", "S18": "fig04",
    "S21": "fig05", "S24": "fig06", "S28": "fig08", "S31": "fig09",
}
HAS_SLIDES = all(importlib.util.find_spec(name) is not None for name in ("matplotlib", "PIL"))


class TestCurrentPresentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.deck = builder.load_json((PACKAGE / "deck.json").read_bytes())
        cls.store = builder.EvidenceStore()
        cls.figures = builder.prepare_inputs(cls.deck, cls.store)
        cls.slides = {slide["id"]: slide for slide in cls.deck["slides"]}

    def test_complete_slide_identity_and_figure_sequences(self) -> None:
        self.assertEqual([slide["id"] for slide in self.deck["slides"]], SLIDE_IDS)
        self.assertEqual({slide["id"]: slide["figure_id"] for slide in self.deck["slides"]
                          if slide["kind"] == "figure"}, FIGURE_SLIDES)
        for index, slide in enumerate(self.deck["slides"]):
            if slide["kind"] == "figure":
                self.assertEqual(self.deck["slides"][index - 1]["kind"], "intro")
                self.assertEqual(self.deck["slides"][index + 1]["kind"], "results")
                for key in ("terms", "experiment", "reading"):
                    self.assertTrue(self.deck["slides"][index - 1][key])
        self.assertEqual([slide["id"] for slide in self.deck["slides"] if not slide["sources"]], ["S36"])
        self.assertIn("owner-approved", self.slides["S36"]["notes"])
        self.assertIn("not a claim", self.slides["S36"]["notes"])

    def test_markdown_and_claim_table_cover_the_same_slides(self) -> None:
        for name in ("README.md", "questions.md", "outline.md", "slides.md", "claims.json"):
            self.assertTrue((PACKAGE / name).is_file(), name)
        slides_text = (PACKAGE / "slides.md").read_text(encoding="utf-8")
        outline = (PACKAGE / "outline.md").read_text(encoding="utf-8")
        for sid in SLIDE_IDS:
            self.assertRegex(slides_text, rf"(?m)^### .*\b{sid}\b")
            self.assertIn(sid, outline)
        claims = json.loads((PACKAGE / "claims.json").read_text(encoding="utf-8"))
        self.assertIsInstance(claims, dict)
        self.assertEqual(claims["schema"], "protstruct_presentation_claims_v1")
        self.assertEqual(claims["source_commit"], builder.SOURCE_COMMIT)
        self.assertEqual(claims["historical_figure_scientific_commit"], builder.HISTORICAL_COMMIT)
        self.assertTrue(claims.get("claims"), "Claim-to-source table must be nonempty")
        # The schema is owned by the content package; check concrete slide links
        # without treating a text occurrence elsewhere as a coverage receipt.
        claim_slide_ids = set()
        source_ids = {source["id"] for slide in self.deck["slides"] for source in slide["sources"]}
        for claim in claims["claims"]:
            slide_ids = claim.get("slide_ids", claim.get("slides", []))
            self.assertIsInstance(slide_ids, list)
            self.assertTrue(slide_ids)
            self.assertTrue(set(slide_ids) <= set(SLIDE_IDS))
            self.assertTrue(claim["source_ids"])
            self.assertTrue(set(claim["source_ids"]) <= source_ids)
            self.assertTrue(claim["evidence_locations"])
            claim_slide_ids.update(slide_ids)
        self.assertEqual(claim_slide_ids, set(SLIDE_IDS) - {"S36"})
        claims_by_id = {claim["id"]: claim for claim in claims["claims"]}
        start = self.figures["fig08"]["summary"]["methods"]
        values = claims_by_id["C12"]["values"]
        for claim_key, summary_key in (
            ("prepared_atoms", "prepared_atom_records"), ("prepared_hydrogen_keys", "prepared_hydrogen_keys"),
            ("selected_source", "selected_source_keys"), ("selected_target", "selected_target_keys"),
            ("generated_target_nodes", "generated_target_nodes"), ("denominator_count", "denominator"),
            ("clash_pair_count", "serious_label_pairs"),
        ):
            self.assertEqual(values[claim_key], [start[method][summary_key] for method in ("standalone", "phenix")])
        for index, method in enumerate(("standalone", "phenix")):
            self.assertAlmostEqual(values["display_clashscore"][index], start[method]["clashscore_per_1000"], places=6)
        for row in self.figures["fig09"]["summary"]["rows"]:
            census = claims_by_id["C14"]["values"][f"per_attempt_{row['format']}"]
            self.assertEqual([census[key] for key in ("heavy", "H", "D")],
                             [row[key] for key in ("heavy", "H", "D")])

    def test_historical_figures_keep_their_scientific_identity(self) -> None:
        for fid in builder.FIGURE_IDS[:7]:
            spec = self.figures[fid]
            expected_mode = "historical_layout_derivative" if fid == "fig01" else "historical_png_copy"
            self.assertEqual(spec["mode"], expected_mode)
            self.assertEqual(spec["scientific_source_commit"], builder.HISTORICAL_COMMIT)
            raw = self.store.read(spec["input_path"], spec["input_commit"])
            self.assertEqual(builder.sha256(raw), spec["historical"]["sha256"])
            self.assertEqual(builder.png_dimensions(raw), [3328, 1360])
            for source in spec["historical"]["sources"]:
                self.assertEqual(self.store.pins[(source["path"], source["revision"])]["sha256"], source["sha256"])

    def test_start_values_keep_population_and_denominator_context(self) -> None:
        summary = self.figures["fig08"]["summary"]
        self.assertEqual(summary["subject"], "archived_1sar_START")
        self.assertEqual(summary["n_models"], 1)
        for method, selected, pairs in (("standalone", 2882, 93), ("phenix", 2884, 94)):
            row = summary["methods"][method]
            self.assertEqual(row["prepared_atom_records"], 2884)
            self.assertEqual(row["prepared_hydrogen_keys"], 1386)
            self.assertEqual(row["selected_source_keys"], selected)
            self.assertEqual(row["selected_target_keys"], selected)
            self.assertEqual(row["generated_target_nodes"], 0)
            self.assertEqual(row["denominator"], 2884)
            self.assertEqual(row["serious_label_pairs"], pairs)
            self.assertAlmostEqual(row["clashscore_per_1000"], pairs * 1000 / 2884)
        self.assertIn("occupancy unfiltered", summary["methods"]["standalone"]["denominator_semantics"])
        self.assertIn("native count-selected", summary["methods"]["phenix"]["denominator_semantics"])
        self.assertFalse(summary["comparison"]["hydrogen_coordinates_equal"])
        self.assertFalse(summary["comparison"]["scientific_comparison_admitted"])
        self.assertFalse(summary["comparison"]["causal_decomposition_established"])
        message = self.slides["S28"]["message"]
        for value in ("2,882", "2,884", "93", "94"):
            self.assertIn(value, message)

    def test_hydrogen_disclosure_keeps_written_outputs_and_producers_separate(self) -> None:
        summary = self.figures["fig09"]["summary"]
        self.assertEqual(summary["subject"], "1SAR R4")
        self.assertEqual(summary["n_attempts"], 2)
        self.assertEqual(len({row["producer"] for row in summary["rows"]}), 2)
        for row in summary["rows"]:
            self.assertEqual(row["heavy"], 1641)
            self.assertEqual(row["D"], 0)
            self.assertEqual(row["H"], 0 if row["format"] == "pdb" else 1394)
            self.assertEqual(row["total"], 1641 if row["format"] == "pdb" else 3035)
        self.assertFalse(summary["internal_active_scatterer_population_proven"])
        self.assertFalse(summary["scientific_admission"])

    def test_wrong_subject_and_scientific_promotion_refuse(self) -> None:
        with self.assertRaisesRegex(builder.DeckError, "wrong subject"):
            builder.start_summary({}, {}, {"subject": "archived_1sar_R4"})
        manifest = self.store.json(f"{builder.START_PACKAGE}/manifest.json")
        comparison = self.store.json(f"{builder.START_PACKAGE}/comparison.json")
        for key in ("scientific_comparison_admitted", "causal_decomposition_established"):
            changed = dict(comparison, **{key: True})
            with self.assertRaisesRegex(builder.DeckError, "promoted"):
                builder.start_summary({"standalone": {}, "phenix": {}}, changed, manifest)
        changed = copy.deepcopy(manifest)
        changed["scientific_holds"]["development_frozen"] = True
        with self.assertRaisesRegex(builder.DeckError, "scientific hold"):
            builder.start_summary({"standalone": {}, "phenix": {}}, comparison, changed)
        evidence = self.store.json(builder.H_SOURCE)
        evidence["attempts"][0]["subject_id"] = "START"
        with self.assertRaisesRegex(builder.DeckError, "wrong subject"):
            builder.hydrogen_summary(evidence)
        evidence = self.store.json(builder.H_SOURCE)
        evidence["internal_active_scatterer_population_proven"] = True
        with self.assertRaisesRegex(builder.DeckError, "internal-scatterer census"):
            builder.hydrogen_summary(evidence)

    def test_figure_subject_and_source_contradictions_refuse(self) -> None:
        changed = copy.deepcopy(self.deck)
        changed["slides"][27]["subtitle_technical"] = "1NAR START population measurements"
        with self.assertRaisesRegex(builder.DeckError, "relabelled 1NAR"):
            builder.validate_figure_bindings(changed, self.figures)
        changed = copy.deepcopy(self.deck)
        changed["slides"][27]["sources"] = copy.deepcopy(self.slides["S31"]["sources"])
        with self.assertRaisesRegex(builder.DeckError, "figure/source binding mismatch"):
            builder.validate_figure_bindings(changed, self.figures)
        changed = copy.deepcopy(self.deck)
        changed["slides"][8]["sources"] = [source for source in changed["slides"][8]["sources"]
                                             if source["id"] != "F01BUILD"]
        with self.assertRaisesRegex(builder.DeckError, "derivative/source binding mismatch"):
            builder.validate_figure_bindings(changed, self.figures)

    def test_current_limits_are_visible_and_not_only_in_notes(self) -> None:
        def visible(sid: str) -> str:
            slide = self.slides[sid]
            return " ".join([slide["title_general"], slide["subtitle_technical"], slide["message"],
                             slide["caption"], *slide["bullets"]])

        self.assertIn("independent_oracle=false", visible("S29"))
        self.assertIn("unadmitted", visible("S32"))
        self.assertIn("unproven", visible("S32"))
        self.assertIn("R7: log claims without retained coordinates", visible("S33"))
        self.assertIn("synthetic", visible("S34").lower())
        self.assertIn("remain absent", visible("S34"))
        self.assertIn("2VXN", visible("S15"))
        self.assertIn("three panels", visible("S06"))
        self.assertIn("2026-12-08 label-layout derivative", visible("S09"))
        self.assertIn("1NAR", (PACKAGE / "questions.md").read_text(encoding="utf-8"))

    def test_duplicate_unknown_or_missing_slide_and_figure_identity_refuse(self) -> None:
        for mutation, expected in (
            (lambda d: d["slides"][1].update(id="S01"), "Duplicate slide"),
            (lambda d: d["slides"][5].update(figure_id="fig99"), "unknown figure"),
            (lambda d: d["slides"][5].update(figure_id="fig01"), "each figure"),
            (lambda d: d["slides"][0].update(notes="x" * 1501), "notes exceed"),
            (lambda d: d.update(source_commit="a" * 40), "evidence commit"),
        ):
            with self.subTest(expected=expected):
                changed = copy.deepcopy(self.deck)
                mutation(changed)
                with self.assertRaisesRegex(builder.DeckError, expected):
                    builder.validate_deck(changed)

    def test_paths_and_source_pins_fail_closed(self) -> None:
        for path in ("/outside/file", "../file", "data/../file", "data//file", ".git/config", "data\\file"):
            with self.subTest(path=path), self.assertRaises(builder.DeckError):
                builder.repository_path(path, must_exist=False)
        with self.assertRaisesRegex(builder.DeckError, "Missing source"):
            builder.repository_path(f"{builder.PACKAGE}/definitely_missing_source.json")
        with self.assertRaisesRegex(builder.DeckError, "hash mismatch"):
            self.store.read(builder.H_SOURCE, builder.SOURCE_COMMIT, "0" * 64)
        with self.assertRaisesRegex(builder.DeckError, "Duplicate JSON"):
            builder.load_json(b'{"subject":"START","subject":"R4"}')

    def test_output_refuses_historical_existing_and_symlink_destinations(self) -> None:
        with self.assertRaisesRegex(builder.DeckError, "new dated package"):
            builder.output_path(f"{builder.OLD_PACKAGE}/new-export")
        with self.assertRaisesRegex(builder.DeckError, "new directory"):
            builder.output_path(builder.PACKAGE + "/deck.json")
        temp_root = ROOT / ".temp"
        temp_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="slides-path-check-", dir=temp_root) as temporary:
            parent = Path(temporary)
            existing = parent / "existing"
            existing.mkdir()
            with self.assertRaisesRegex(builder.DeckError, "new directory"):
                builder.output_path(existing.relative_to(ROOT).as_posix())
            link = parent / "alias"
            link.symlink_to(PACKAGE, target_is_directory=True)
            with self.assertRaisesRegex(builder.DeckError, "Symlink"):
                builder.output_path((link / "new-export").relative_to(ROOT).as_posix())

    def test_comparison_separates_inputs_pixels_and_platform(self) -> None:
        first = {"inputs": {"source": "abc"}, "slide_ids": ["S01"], "runtime": {"platform": "A"},
                 "slides": [{"dimensions_px": [3328, 1872], "pixel_sha256": "a", "layout_bounds": []}]}
        self.assertTrue(builder.compare_manifests(first, copy.deepcopy(first))["passed"])
        second = copy.deepcopy(first)
        second["slides"][0]["pixel_sha256"] = "b"
        self.assertFalse(builder.compare_manifests(first, second)["passed"])
        second["runtime"]["platform"] = "B"
        comparison = builder.compare_manifests(first, second)
        self.assertTrue(comparison["passed"])
        self.assertFalse(comparison["same_pixels"])
        second["inputs"]["source"] = "different"
        self.assertFalse(builder.compare_manifests(first, second)["passed"])

    @unittest.skipUnless(HAS_SLIDES, "Optional render canary requires the locked slides extra")
    def test_cohort_derivative_keeps_science_and_separates_stratum_labels(self) -> None:
        temp_root = ROOT / ".temp"
        temp_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="slides-cohort-", dir=temp_root) as temporary:
            destination = (Path(temporary) / "export").relative_to(ROOT).as_posix()
            manifest = builder.export_deck(self.deck, self.store, self.figures, destination, "S09")
            out = ROOT / destination
            self.assertEqual(manifest["slide_ids"], ["S09"])
            figures = json.loads((out / "figures_manifest.json").read_text(encoding="utf-8"))
            figure, = figures["figures"]
            self.assertEqual(figure["mode"], "historical_layout_derivative")
            self.assertEqual(figure["file"], "figures/fig01_cohort_resolution_labels_2026-12-08.png")
            self.assertEqual(figure["derivative"]["date"], "2026-12-08")
            self.assertEqual(figure["derivative"]["base_builder"],
                             self.store.pin(builder.COHORT_BUILDER, builder.SOURCE_COMMIT))
            self.assertEqual(figure["scientific_source_commit"], builder.HISTORICAL_COMMIT)
            self.assertEqual(figure["historical"], self.figures["fig01"]["historical"])
            self.assertTrue(figure["scientific_record_matches_historical"])
            self.assertEqual(figure["dimensions_px"], [3328, 1360])
            self.assertNotEqual(figure["sha256"], figure["historical"]["sha256"])
            self.assertEqual(builder.sha256((out / figure["file"]).read_bytes()), figure["sha256"])
            layout = figure["derivative_label_layout"]
            self.assertEqual(layout["labels"], ["All\n(n=22)", "≤0.90 Å\n(n=15)",
                                              "0.90–1.00\n(n=7)", "stratum\nT\n(n=20)",
                                              "stratum\nF\n(n=2)"])
            boxes = layout["bounds_logical_px_bottom_left_origin"]
            self.assertEqual(len(boxes), 5)
            gaps = [right[0] - (left[0] + left[2]) for left, right in zip(boxes, boxes[1:])]
            self.assertGreaterEqual(min(gaps), 12)
            self.assertAlmostEqual(min(gaps), layout["minimum_horizontal_gap_logical_px"])
            notes = (out / "notes.md").read_text(encoding="utf-8")
            self.assertIn("F01BUILD", notes)
            self.assertIn(builder.HISTORICAL_COMMIT, notes)
            self.assertIn("own output digest", notes)

    @unittest.skipUnless(HAS_SLIDES, "Optional render canary requires the locked slides extra")
    def test_one_slide_canary_has_substantive_pdf_png_notes_and_measured_bounds(self) -> None:
        from PIL import Image, ImageChops

        temp_root = ROOT / ".temp"
        temp_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="slides-canary-", dir=temp_root) as temporary:
            destination = (Path(temporary) / "export").relative_to(ROOT).as_posix()
            manifest = builder.export_deck(self.deck, self.store, self.figures, destination, "S28")
            out = ROOT / destination
            self.assertEqual(manifest["slide_ids"], ["S28"])
            self.assertEqual(manifest["deck_slide_ids"], SLIDE_IDS)
            self.assertEqual(manifest["slide_count"], 1)
            self.assertEqual(manifest["deck_slide_count"], 38)
            self.assertEqual(manifest["slides"][0]["number"], 28)
            self.assertEqual(manifest["slides"][0]["dimensions_px"], [3328, 1872])
            self.assertTrue(manifest["human_visual_review_required"])
            self.assertFalse(manifest["human_visual_review_recorded"])
            png_path = out / manifest["slides"][0]["file"]
            with Image.open(png_path) as image:
                background = Image.new("RGB", image.size, builder.BG)
                diff = ImageChops.difference(image.convert("RGB"), background)
                bbox = diff.getbbox()
                self.assertIsNotNone(bbox)
                self.assertGreater(bbox[2] - bbox[0], 2000)
                self.assertGreater(bbox[3] - bbox[1], 1000)
            pdf = (out / "presentation.pdf").read_bytes()
            self.assertTrue(pdf.startswith(b"%PDF-"))
            self.assertGreater(len(pdf), 20000)
            self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", pdf)), 1)
            notes = (out / "notes.md").read_text(encoding="utf-8")
            self.assertIn("POPRAW", notes)
            self.assertIn(builder.SOURCE_COMMIT, notes)
            self.assertIn("occupancy-unfiltered", notes)
            bounds = manifest["slides"][0]["layout_bounds"]
            self.assertTrue(any(row["kind"] == "image" for row in bounds))
            self.assertTrue(all(len(row["actual_bounds_logical_px"]) == 4 for row in bounds))
            for row in bounds:
                if row["kind"] == "text":
                    self.assertGreaterEqual(row["font_pt"] * 100 / 72, 24)
            image_bounds = next(row["actual_bounds_logical_px"] for row in bounds if row["kind"] == "image")
            self.assertAlmostEqual(image_bounds[2], 1664, places=2)
            self.assertAlmostEqual(image_bounds[3], 680, places=2)
            figures = json.loads((out / "figures_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual([row["id"] for row in figures["figures"]], ["fig08"])
            self.assertEqual(figures["figures"][0]["dimensions_px"], [3328, 1360])


if __name__ == "__main__":
    unittest.main(verbosity=2)
