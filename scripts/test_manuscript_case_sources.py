#!/usr/bin/env python3
"""Check the manuscript's panel and cited-source associations without rendering."""

from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts/adhoc/check_manuscript_case_sources_2026_12_11.py"
SPEC = importlib.util.spec_from_file_location("manuscript_case_source_check", HELPER)
assert SPEC is not None and SPEC.loader is not None
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
ROUND4 = ROOT / "ref/research/data/negative_control_round4_recover.json"
ROUND3 = ROOT / "ref/research/data/negative_control_round3_bench.json"
EXPECTED_CLAIMS = {
    "CASE_1SAR", "C04", "C05", "C06", "CASE_7R2H", "CASE_6Q01",
    "CASE_RULE_CONTEXT", "C12", "C13", "C14",
}


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


class ManuscriptCaseSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.original_bytes = checker.DOCUMENT.read_bytes()
        cls.document = cls.original_bytes.decode("utf-8")

    def run_checker(self, document: str, substitutions=None) -> dict:
        output = io.StringIO()
        replacements = dict(substitutions or {})
        replacements[checker.DOCUMENT] = document.encode("utf-8")
        read_bytes = Path.read_bytes

        def substituted_read(path: Path) -> bytes:
            return replacements[path] if path in replacements else read_bytes(path)

        with mock.patch.object(Path, "read_bytes", substituted_read), redirect_stdout(output):
            checker.main()
        return json.loads(output.getvalue())

    def assert_refused(self, document: str, error: str, substitutions=None) -> None:
        output = io.StringIO()
        replacements = dict(substitutions or {})
        replacements[checker.DOCUMENT] = document.encode("utf-8")
        read_bytes = Path.read_bytes

        def substituted_read(path: Path) -> bytes:
            return replacements[path] if path in replacements else read_bytes(path)

        with mock.patch.object(Path, "read_bytes", substituted_read), redirect_stdout(output):
            with self.assertRaisesRegex(ValueError, error):
                checker.main()
        self.assertEqual(output.getvalue(), "", "A refusal must not emit an accepted receipt")
        self.assertEqual(checker.DOCUMENT.read_bytes(), self.original_bytes)

    def swap_once(self, first: str, second: str) -> str:
        self.assertEqual(self.document.count(first), 1)
        self.assertEqual(self.document.count(second), 1)
        marker = "OWNED_MANUSCRIPT_SWAP_MARKER"
        self.assertNotIn(marker, self.document)
        return self.document.replace(first, marker).replace(second, first).replace(marker, second)

    def test_actual_complete_manuscript_passes_without_changing_sources(self) -> None:
        paths = (checker.DOCUMENT, HELPER, ROUND4, ROUND3,
                 checker.DECK / "claims.json", checker.DECK / "sources.json",
                 checker.DECK / "rendered/figures_manifest.json")
        before = {path: digest(path.read_bytes()) for path in paths}
        result = self.run_checker(self.document)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["document_sha256"], digest(self.original_bytes))
        self.assertEqual(set(result["claim_ids"]), EXPECTED_CLAIMS)
        self.assertEqual(len(result["local_links"]), 23)
        self.assertEqual(len(result["source_checks"]), 31)
        self.assertEqual({row["id"] for row in result["rendered_image_checks"]},
                         {f"fig{number:02d}" for number in range(1, 10)})
        self.assertFalse(result["native_execution"])
        self.assertFalse(result["rendering"])
        self.assertEqual({path: digest(path.read_bytes()) for path in paths}, before)

    def test_swapped_existing_panel_images_refuse_their_association(self) -> None:
        document = self.swap_once("rendered/figures/fig04.png", "rendered/figures/fig05.png")
        image_pattern = r"rendered/figures/fig\d{2}\.png"
        self.assertEqual(set(re.findall(image_pattern, document)),
                         set(re.findall(image_pattern, self.document)))
        self.assert_refused(document, r"^Panel image association mismatch: fig04$")

    def test_swapped_known_case_claims_refuse_their_association(self) -> None:
        document = self.swap_once("`CASE_7R2H`", "`CASE_6Q01`")
        claim_pattern = r"\b(?:CASE_[A-Z0-9_]+|C[0-9]{2})\b"
        self.assertEqual(set(re.findall(claim_pattern, document)),
                         set(re.findall(claim_pattern, self.document)))
        self.assert_refused(document, r"^Panel claim association mismatch: fig04$")

    def test_missing_second_contact_claim_refuses_incomplete_panel(self) -> None:
        self.assertEqual(self.document.count("`C12`, `C13`"), 1)
        document = self.document.replace("`C12`, `C13`", "`C12`")
        self.assert_refused(document, r"^Panel claim association mismatch: fig08$")

    def test_existing_wrong_experiment_refuses_source_link_association(self) -> None:
        target = "data/negative_control_round4_recover.json"
        replacement = "data/negative_control_round3_bench.json"
        self.assertEqual(self.document.count(target), 2)
        self.assertTrue(ROUND3.is_file())
        self.assertNotEqual(digest(ROUND3.read_bytes()), digest(ROUND4.read_bytes()))
        document = self.document.replace(target, replacement)
        self.assert_refused(document, r"^Source link association mismatch: ROUND4$")

    def test_correct_source_path_with_substituted_bytes_refuses(self) -> None:
        original = ROUND4.read_bytes()
        replacement = ROUND3.read_bytes()
        self.assertNotEqual(digest(original), digest(replacement))
        self.assert_refused(self.document, r"^Source link digest mismatch: ROUND4$",
                            substitutions={ROUND4: replacement})
        self.assertEqual(ROUND4.read_bytes(), original)

    def test_hidden_contact_claim_does_not_supply_visible_panel_evidence(self) -> None:
        visible = "`C12`, `C13`"
        self.assertEqual(self.document.count(visible), 1)
        document = self.document.replace(visible, "`C12`, <!-- `C13` -->")
        self.assertIn("`C13`", document)
        self.assert_refused(document, r"^Panel claim association mismatch: fig08$")

    def test_hidden_source_link_does_not_supply_visible_evidence(self) -> None:
        visible = "[Round-4 rows](data/negative_control_round4_recover.json)"
        self.assertEqual(self.document.count(visible), 1)
        document = self.document.replace(visible, f"<!-- {visible} -->")
        self.assertIn(visible, document)
        self.assert_refused(document, r"^Source link association mismatch: ROUND4$")

    def test_swapped_adjacent_controls_ids_refuse_the_declared_association(self) -> None:
        document = self.swap_once("(`COHORT`)", "(`R9`)")
        self.assertEqual(checker.LINKS.findall(document), checker.LINKS.findall(self.document))
        self.assert_refused(document, r"^Source citation ID mismatch: COHORT$")

    def test_bold_measurement_label_is_not_a_panel_declaration(self) -> None:
        label = "| 7R2H / perturbed |"
        self.assertEqual(self.document.count(label), 1)
        document = self.document.replace(label, "| **7R2H / perturbed** |")
        try:
            result = self.run_checker(document)
        except ValueError as error:
            self.assertEqual(str(error), "Unexpected manuscript panel declaration")
            self.fail("Bold measurement label was misclassified as a panel declaration")
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["document_sha256"], digest(document.encode("utf-8")))
        self.assertEqual(len(result["panel_association_checks"]), 9)
        self.assertEqual(len(result["source_link_checks"]), 10)
        self.assertEqual(set(result["claim_ids"]), EXPECTED_CLAIMS)
        self.assertEqual(checker.DOCUMENT.read_bytes(), self.original_bytes)

    def test_comment_cannot_join_a_source_label_to_its_destination(self) -> None:
        link = "[Round-4 rows](data/negative_control_round4_recover.json)"
        self.assertEqual(self.document.count(link), 1)
        interrupted = "[Round-4 rows]<!-- note -->(data/negative_control_round4_recover.json)"
        document = self.document.replace(link, interrupted)
        self.assertNotIn(("Round-4 rows", "data/negative_control_round4_recover.json"),
                         checker.LINKS.findall(document))
        self.assert_refused(document, r"^Source link association mismatch: ROUND4$")

    def test_image_destination_cannot_supply_the_missing_visible_claim(self) -> None:
        self.assertEqual(self.document.count("`C12`, `C13`"), 1)
        self.assertEqual(self.document.count("rendered/figures/fig08.png)"), 1)
        document = self.document.replace("`C12`, `C13`", "`C12`").replace(
            "rendered/figures/fig08.png)", "rendered/figures/fig08.png#C13)")
        self.assertNotIn("`C13`", document)
        self.assertIn("fig08.png#C13", document)
        self.assert_refused(document, r"^Panel claim association mismatch: fig08$")

    def test_main_panel_table_requires_its_delimiter_row(self) -> None:
        header = (
            "| Existing panel / claim | Baseline, endpoint and retained measurement | "
            "Supported manuscript statement | Principal limitation |"
        )
        prefix = header + "\n|---|---|---|---|\n"
        self.assertEqual(self.document.count(prefix), 1)
        document = self.document.replace(prefix, header + "\n")
        self.assert_refused(document, r"^Missing or invalid manuscript panel-table delimiter$")

    def test_fig06_table_row_cannot_replace_its_separate_paragraph(self) -> None:
        image = ("../../data/coscientists/openscientist/slides_2026-12-08_case_series/"
                 "rendered/figures/fig06.png")
        paragraph = (f"[Fig06]({image})\n"
                     "(S23–S25, `CASE_RULE_CONTEXT`) compares the recovered cases.\n")
        self.assertEqual(self.document.count(paragraph), 1)
        first_row = "| **1SAR: fig07**"
        self.assertEqual(self.document.count(first_row), 1)
        table_row = (
            f"| **Recovered cases: fig06**. [Image]({image}). `CASE_RULE_CONTEXT`. "
            "| Retained recovery comparison. | Existing comparison. | Existing limits. |\n"
        )
        document = self.document.replace(paragraph, "").replace(first_row, table_row + first_row)
        self.assertEqual({target for _, target in checker.LINKS.findall(document)},
                         {target for _, target in checker.LINKS.findall(self.document)})
        self.assertEqual(set(checker.CLAIM_TOKENS.findall(document)),
                         set(checker.CLAIM_TOKENS.findall(self.document)))
        self.assertIn("[Round-4 rows](data/negative_control_round4_recover.json)", document)
        self.assert_refused(document, r"^Unexpected table panel declaration: fig06$")

    def test_comment_inside_source_label_cannot_supply_the_named_link(self) -> None:
        link = "[Round-4 rows](data/negative_control_round4_recover.json)"
        self.assertEqual(self.document.count(link), 1)
        commented = "[Round-4<!-- note -->rows](data/negative_control_round4_recover.json)"
        document = self.document.replace(link, commented)
        self.assertNotIn(("Round-4 rows", "data/negative_control_round4_recover.json"),
                         checker.LINKS.findall(document))
        self.assert_refused(document, r"^Source link association mismatch: ROUND4$")

    def test_raw_panel_delimiter_cannot_contain_comment_markup(self) -> None:
        header = (
            "| Existing panel / claim | Baseline, endpoint and retained measurement | "
            "Supported manuscript statement | Principal limitation |"
        )
        prefix = header + "\n|---|---|---|---|\n"
        self.assertEqual(self.document.count(prefix), 1)
        document = self.document.replace(prefix, header + "\n|---<!-- note -->|---|---|---|\n")
        self.assert_refused(document, r"^Missing or invalid manuscript panel-table delimiter$")

    def test_comment_only_separator_preserves_the_fig06_paragraph(self) -> None:
        prefix = "## Exact recovery measurements\n\n[Fig06]("
        self.assertEqual(self.document.count(prefix), 1)
        document = self.document.replace(
            prefix, "## Exact recovery measurements\n<!-- note -->\n[Fig06](")
        baseline = self.run_checker(self.document)
        try:
            result = self.run_checker(document)
        except ValueError as error:
            self.assertEqual(str(error),
                             "Expected one manuscript declaration for each of nine released panels")
            self.fail("A comment-only separator hid the valid separate Fig06 paragraph")
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["document_sha256"], digest(document.encode("utf-8")))
        self.assertNotEqual(result["document_sha256"], baseline["document_sha256"])
        for key in ("claim_ids", "local_links", "external_links_not_fetched", "source_checks",
                    "panel_association_checks", "source_link_checks", "rendered_image_checks"):
            self.assertEqual(result[key], baseline[key], key)
        self.assertFalse(result["native_execution"])
        self.assertFalse(result["rendering"])
        self.assertEqual(checker.DOCUMENT.read_bytes(), self.original_bytes)

    def assert_accepted_comment_edit(self, document: str, old_error: str) -> None:
        baseline = self.run_checker(self.document)
        try:
            result = self.run_checker(document)
        except ValueError as error:
            self.assertEqual(str(error), old_error)
            self.fail("An intact visible source association was refused")
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["document_sha256"], digest(document.encode("utf-8")))
        self.assertNotEqual(result["document_sha256"], baseline["document_sha256"])
        for key in ("claim_ids", "local_links", "external_links_not_fetched", "source_checks",
                    "panel_association_checks", "source_link_checks", "rendered_image_checks"):
            self.assertEqual(result[key], baseline[key], key)
        self.assertFalse(result["native_execution"])
        self.assertFalse(result["rendering"])
        self.assertEqual(checker.DOCUMENT.read_bytes(), self.original_bytes)

    def test_hidden_bracket_before_intact_source_link_preserves_the_join(self) -> None:
        link = "[Round-4 rows](data/negative_control_round4_recover.json)"
        self.assertEqual(self.document.count(link), 1)
        document = self.document.replace(link, "<!-- [ -->" + link)
        self.assertEqual(document.count(link), 1)
        self.assert_accepted_comment_edit(document, "Source link association mismatch: ROUND4")

    def test_hidden_bracket_cannot_suppress_a_conflicting_visible_source_link(self) -> None:
        correct = "[Round-4 rows](data/negative_control_round4_recover.json)"
        conflicting = "[Round-4 rows](data/negative_control_round2_enrolled.json)"
        self.assertEqual(self.document.count(correct), 1)
        self.assertNotIn(conflicting, self.document)
        original = "The source is " + correct + ","
        self.assertEqual(self.document.count(original), 1)
        inline = original + " and another visible citation is <!-- [ -->" + conflicting + ","
        document = self.document.replace(original, inline)
        self.assertEqual(document.count("[Round-4 rows]("), 2)
        self.assertIn(inline + "\nselected by", document)
        self.assert_refused(document, r"^Source link association mismatch: ROUND4$")

    def test_controls_comment_only_separator_breaks_adjacent_citation(self) -> None:
        wrapped = "[enrollment](data/negative_control_round2_enrolled.json)\n  (`COHORT`)"
        self.assertEqual(self.document.count(wrapped), 1)
        baseline = self.run_checker(self.document)
        self.assertEqual([row["adjacent_source_id"] for row in baseline["source_link_checks"]
                          if "adjacent_source_id" in row], ["COHORT", "R9", "ROUND4"])
        interrupted = wrapped.replace("\n", "\n<!-- note -->\n", 1)
        document = self.document.replace(wrapped, interrupted)
        self.assert_refused(document, r"^Source citation ID mismatch: COHORT$")

    def test_hidden_unicode_line_separator_preserves_raw_table_alignment(self) -> None:
        line = "supplies each source ID's path, commit, hash and selector.\n"
        self.assertEqual(self.document.count(line), 1)
        document = self.document.replace(line, line[:-1] + "<!-- note \u2028 note -->\n")
        self.assertIn("\u2028", document)
        self.assert_accepted_comment_edit(document, "Expected the two manuscript panel tables")

    def test_controls_lone_carriage_return_preserves_the_citation_wrap(self) -> None:
        wrapped = "[enrollment](data/negative_control_round2_enrolled.json)\n  (`COHORT`)"
        self.assertEqual(self.document.count(wrapped), 1)
        document = self.document.replace(wrapped, wrapped.replace("\n", "\r", 1))
        self.assert_accepted_comment_edit(document, "Source citation ID mismatch: COHORT")

    def test_controls_nonbreaking_space_preserves_the_indented_citation_wrap(self) -> None:
        wrapped = "[enrollment](data/negative_control_round2_enrolled.json)\n  (`COHORT`)"
        self.assertEqual(self.document.count(wrapped), 1)
        document = self.document.replace(wrapped, wrapped.replace("\n  ", "\n  \u00a0", 1))
        self.assert_accepted_comment_edit(document, "Source citation ID mismatch: COHORT")


if __name__ == "__main__":
    unittest.main()
