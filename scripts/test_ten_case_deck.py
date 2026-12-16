"""Verify the source and delivered artifacts of the December 14, 2026 ten-case deck.

Runs against the committed export with the Python standard library; no rendering
or scientific program is required. Mutation checks operate only on test copies.
"""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent / "adhoc"))
import build_ten_case_deck_2026_12_14 as builder  # noqa: E402
import render_ten_case_deck_2026_12_14 as renderer  # noqa: E402


CASES = {"1SAR", "7R2H", "6Q01", "2VXN", "5KXV", "3ZOJ", "5XS6", "6F1O", "6ZWY", "7OYN"}


class TestTenCaseDeck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.slides = builder.build_slides()
        cls.output = builder.EDITION / "rendered"

    def export_copy(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return shutil.copytree(self.output, Path(temporary.name) / "rendered")

    def test_ten_distinct_examples_have_case_pages_and_one_comparison_row_each(self):
        ids = [page["id"] for page in self.slides]
        self.assertEqual(ids[0], "opening")
        self.assertEqual(ids[-1], "comparison")
        self.assertEqual(len(ids), len({identity.casefold() for identity in ids}))
        self.assertEqual({identity.split("-")[0] for identity in ids[1:-1]}, CASES)
        self.assertCountEqual([row["label"] for row in self.slides[-1]["rows"]], CASES)

    def test_committed_export_binds_ordered_inputs_and_cited_originals_without_rendering(self):
        with patch.object(renderer.base, "render_dependencies", side_effect=AssertionError("unexpected render")):
            manifest = renderer.verify_export(self.slides, self.output)
        self.assertEqual(manifest["slide_ids"], [page["id"] for page in self.slides])
        self.assertEqual(manifest["slide_count"], len(self.slides))
        digests = {}
        for page, receipt in zip(self.slides, manifest["slides"], strict=True):
            encoded = json.dumps(page, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            self.assertEqual(receipt["input_sha256"], hashlib.sha256(encoded).hexdigest(), page["id"])
            for source in page["sources"]:
                path = source["path"]
                if path not in digests:
                    digests[path] = hashlib.sha256((builder.ROOT / path).read_bytes()).hexdigest()
                self.assertEqual(source["sha256"], digests[path], path)

    def test_enrollment_and_refinement_resolutions_are_distinct(self):
        enrollment = builder.ROOT / "ref/research/data/negative_control_round2_enrolled.json"
        limits = {row["pdb_id"]: row["d_min"] for row in json.loads(enrollment.read_bytes())["entries"]}
        pages = {slide["id"]: slide for slide in self.slides}
        for case in ("5KXV", "3ZOJ", "5XS6", "6F1O", "6ZWY", "7OYN"):
            self.assertIn(f"Enrollment resolution {limits[case]:.2f} Å", pages[case]["subtitle"])
        self.assertIn("0.902 Å", pages["5XS6"]["notes"])
        self.assertIn("0.90 Å for refinement", pages["5XS6"]["notes"])

    def test_round_seven_credits_both_historical_sources(self):
        page = next(slide for slide in self.slides if slide["id"] == "1SAR-historical-fit")
        self.assertIn("log and final report", page["takeaway"])
        self.assertIn("lacks its coordinates", page["takeaway"])
        archive = next(source for source in page["sources"] if source["path"].endswith(".zip"))
        self.assertIn("claude_iterations.log", archive["locator"])
        self.assertIn("final_report.md", archive["locator"])

    def test_runtime_receipt_is_required_and_portable(self):
        output = self.export_copy()
        path = output / "render_manifest.json"
        manifest = json.loads(path.read_bytes())
        runtime = manifest.pop("runtime")
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "runtime"):
            renderer.verify_export(self.slides, output)

        variants = [
            None, [], {key: value for key, value in runtime.items() if key != "python"},
            {**runtime, "platform": " "}, {**runtime, "matplotlib": 3.11},
            {**runtime, "font_sha256": "invalid"}, {**runtime, "pdf_fonttype": 42.0},
            {**runtime, "backend": "unexpected"},
        ]
        for invalid in variants:
            with self.subTest(runtime=invalid):
                path.write_text(json.dumps({**manifest, "runtime": invalid}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "runtime"):
                    renderer.verify_export(self.slides, output)

        other_host = {**runtime, "platform": "Linux-x86_64", "python": "3.12.9"}
        path.write_text(json.dumps({**manifest, "runtime": other_host}), encoding="utf-8")
        renderer.verify_export(self.slides, output)

    def test_substituted_authored_value_and_note_with_same_page_ids_are_rejected(self):
        for field in ("value", "notes"):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.slides)
                page = next(slide for slide in changed if slide["id"] == "5KXV")
                if field == "value":
                    page["rows"][0]["value"] = page["rows"][1]["value"]
                else:
                    page["notes"] += " Changed."
                with self.assertRaisesRegex(ValueError, "slide inputs or page order"):
                    renderer.verify_export(changed, self.output)

    def test_duplicate_and_reordered_authored_pages_are_rejected(self):
        duplicate = copy.deepcopy(self.slides)
        duplicate[1]["id"] = duplicate[0]["id"].upper()
        with self.assertRaisesRegex(ValueError, "Duplicate slide ID"):
            renderer.verify_export(duplicate, self.output)
        reordered = [self.slides[1], self.slides[0], *self.slides[2:]]
        with self.assertRaisesRegex(ValueError, "slide inputs or page order"):
            renderer.verify_export(reordered, self.output)

    def test_same_length_change_to_delivered_pilot_image_is_rejected(self):
        output = self.export_copy()
        path = output / "slides" / "5KXV.png"
        raw = path.read_bytes()
        path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaisesRegex(ValueError, "Delivered files differ"):
            renderer.verify_export(self.slides, output)

    def test_manifest_cannot_duplicate_a_page_reorder_receipts_or_change_page_count(self):
        output = self.export_copy()
        path = output / "render_manifest.json"
        receipt = json.loads(path.read_bytes())
        ids, pages = receipt["slide_ids"], receipt["slides"]
        variants = (
            ("slide_ids", [ids[0], ids[0], *ids[2:]], "page order"),
            ("slide_count", len(ids) + 1, "page order"),
            ("slides", [pages[1], pages[0], *pages[2:]], "Slide receipt differs"),
            ("slides", pages[:-1], "slide count differs"),
        )
        for field, value, error in variants:
            with self.subTest(field=field, error=error):
                path.write_text(json.dumps({**receipt, field: value}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, error):
                    renderer.verify_export(self.slides, output)

    def test_raster_receipt_requires_exact_dimensions_and_verified_fields(self):
        output = self.export_copy()
        path = output / "render_manifest.json"
        manifest = json.loads(path.read_bytes())
        first = manifest["slides"][0]
        without_dimensions = {k: v for k, v in first.items() if k != "dimensions_px"}
        variants = {
            "changed dimensions": {**first, "dimensions_px": [1, 1]},
            "missing dimensions": without_dimensions,
            "unverified pixel hash": {**first, "pixel_sha256": "0" * 64},
            "unverified layout": {**first, "layout_bounds": []},
        }
        for label, changed in variants.items():
            with self.subTest(label=label):
                rows = [changed, *manifest["slides"][1:]]
                path.write_text(json.dumps({**manifest, "slides": rows}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Slide receipt differs"):
                    renderer.verify_export(self.slides, output)

    def test_png_with_matching_rehashed_receipts_must_have_the_nominal_page_size(self):
        output = self.export_copy()
        path = output / "render_manifest.json"
        manifest = json.loads(path.read_bytes())
        first = manifest["slides"][0]
        # The real contact sheet is a valid PNG but has the wrong dimensions
        # for a slide. Even a consistent replacement in both receipts fails.
        raw = (output / "contact_sheet.png").read_bytes()
        (output / first["file"]).write_bytes(raw)
        replacement = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        first.update(replacement, dimensions_px=renderer.base.png_dimensions(raw))
        next(item for item in manifest["files"] if item["file"] == first["file"]).update(replacement)
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unexpected slide PNG dimensions"):
            renderer.verify_export(self.slides, output)

    def test_export_inventory_refuses_missing_and_extra_files(self):
        output = self.export_copy()
        extra_file = output / "extra-notes.md"
        extra_file.write_text("Old notes", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "path inventory"):
            renderer.verify_export(self.slides, output)
        extra_file.unlink()
        (output / "notes.md").unlink()
        with self.assertRaisesRegex(ValueError, "path inventory"):
            renderer.verify_export(self.slides, output)


if __name__ == "__main__":
    unittest.main()
