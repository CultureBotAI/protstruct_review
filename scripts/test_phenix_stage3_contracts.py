#!/usr/bin/env python3
"""Focused unit tests for phenix_stage3_contracts helpers (#1416, #1421)."""

from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from phenix_stage3_contracts import (  # noqa: E402
    REGISTRATION_STATUS,
    RESULT_FREE_RECEIPT_FIELDS,
    assert_no_forged_status_claims,
    stamp_result_free_receipt,
    validate_pdb_accession,
)


class TestValidatePdbAccession(unittest.TestCase):
    """Focused tests for validate_pdb_accession (#1416)."""

    def test_valid_ascii_accessions_normalized_to_uppercase(self) -> None:
        cases = [
            ("1SAR", "1SAR"),
            ("1sar", "1SAR"),
            ("4m7g", "4M7G"),
            ("9txE", "9TXE"),
            ("2vxn", "2VXN"),
            ("7R2H", "7R2H"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(validate_pdb_accession(raw), expected)

    def test_rejects_unicode_casefold_and_non_ascii_variants(self) -> None:
        unicode_cases = [
            "1ßA",  # German Eszett (uppercases to '1SSA')
            "1ſA1",  # Latin small letter long s (uppercases to '1SA1')
            "1KA1",  # Kelvin sign U+212A (uppercases to '1KA1')
            "1ÅB2",  # Angstrom sign U+212B
            "１SAR",  # Fullwidth digit one U+FF11
            "1ＳAR",  # Fullwidth Latin capital S U+FF33
            "1SＡR",  # Fullwidth Latin capital A U+FF21
            "1SÄR",  # Non-ASCII Latin umlaut
        ]
        for bad in unicode_cases:
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(
                    ValueError, r"4-character PDB accession"
                ):
                    validate_pdb_accession(bad)

    def test_rejects_malformed_lengths_whitespace_first_char_and_non_strings(
        self,
    ) -> None:
        invalid_cases: list[Any] = [
            "",
            "1SA",
            "1SARX",
            "0SAR",
            "ASAR",
            "_SAR",
            "1SA_",
            "1S-R",
            " 1SAR",
            "1SAR ",
            "1 SA",
            "1SAR\n",
            "1SA\x00",
            None,
            1234,
            True,
            b"1SAR",
            ["1SAR"],
        ]
        for bad in invalid_cases:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_pdb_accession(bad)


class TestRecursiveStatusGuards(unittest.TestCase):
    """Focused tests for recursive reserved-status validation (#1421)."""

    def test_valid_nested_status_values_and_input_immutability(self) -> None:
        valid_payload: dict[str, Any] = {
            "schema": "test_receipt_v1",
            "nested": {
                "development_frozen": False,
                "held_out_enrolled": False,
                "frozen_result_free": False,
                "execution_authorized": False,
                "outcomes_included": False,
                "sequence_fold_dedup_verified": False,
                "registration_status": REGISTRATION_STATUS,
                "selected_identifier": None,
                "selected_provider": None,
                "selected_model": None,
            },
            "items": [
                {
                    "subitems": [
                        {
                            "development_frozen": False,
                            "held_out_enrolled": False,
                            "execution_authorized": False,
                            "outcomes_included": False,
                            "frozen_result_free": False,
                            "sequence_fold_dedup_verified": False,
                            "registration_status": "selected_decisions_recorded",
                            "selected_identifier": None,
                            "selected_provider": None,
                            "selected_model": None,
                        }
                    ]
                }
            ],
        }
        snapshot = copy.deepcopy(valid_payload)
        assert_no_forged_status_claims(valid_payload, context="test_ctx")
        self.assertEqual(valid_payload, snapshot)

        self.assertEqual(
            set(RESULT_FREE_RECEIPT_FIELDS.keys()),
            {
                "registration_status",
                "held_out_enrolled",
                "frozen_result_free",
                "execution_authorized",
                "outcomes_included",
                "selected_identifier",
            },
        )
        self.assertNotIn("development_frozen", RESULT_FREE_RECEIPT_FIELDS)

        stamped = stamp_result_free_receipt(valid_payload)
        self.assertEqual(valid_payload, snapshot)
        self.assertNotIn("development_frozen", stamped)
        self.assertIs(stamped["held_out_enrolled"], False)
        self.assertIs(stamped["nested"]["development_frozen"], False)
        self.assertIs(stamped["nested"]["held_out_enrolled"], False)
        self.assertIs(
            stamped["items"][0]["subitems"][0]["development_frozen"], False
        )
        self.assertIs(
            stamped["items"][0]["subitems"][0]["execution_authorized"], False
        )
        self.assertEqual(
            stamped["items"][0]["subitems"][0]["registration_status"],
            REGISTRATION_STATUS,
        )
        self.assertIsNone(
            stamped["items"][0]["subitems"][0]["selected_identifier"]
        )

        # Optional top-level development_frozen=False is accepted while missing remains valid
        top_level_false = {
            "schema": "test_receipt_v1",
            "development_frozen": False,
        }
        assert_no_forged_status_claims(top_level_false, context="test_ctx")
        stamped_top_false = stamp_result_free_receipt(top_level_false)
        self.assertIs(stamped_top_false["development_frozen"], False)

    def test_rejects_nested_forged_boolean_flags_registration_and_selection_aliases(
        self,
    ) -> None:
        # Exact reproduction cases from #1421 and #1624 plus all reserved keys at multiple depths
        nested_cases: list[tuple[dict[str, Any], str]] = [
            (
                {"development_frozen": True},
                r"receipt_payload cannot assert development_frozen=True",
            ),
            (
                {"nested": {"development_frozen": True}},
                r"receipt_payload\.nested cannot assert development_frozen=True",
            ),
            (
                {"items": [{"development_frozen": True}]},
                r"receipt_payload\.items\[0\] cannot assert development_frozen=True",
            ),
            (
                {"nested": {"held_out_enrolled": True}},
                r"receipt_payload\.nested cannot assert held_out_enrolled=True",
            ),
            (
                {"nested": {"frozen_result_free": True}},
                r"receipt_payload\.nested cannot assert frozen_result_free=True",
            ),
            (
                {"nested": {"execution_authorized": True}},
                r"receipt_payload\.nested cannot assert execution_authorized=True",
            ),
            (
                {"nested": {"outcomes_included": True}},
                r"receipt_payload\.nested cannot assert outcomes_included=True",
            ),
            (
                {"nested": {"sequence_fold_dedup_verified": True}},
                r"receipt_payload\.nested cannot assert sequence_fold_dedup_verified=True",
            ),
            (
                {"items": [{"execution_authorized": True}]},
                r"receipt_payload\.items\[0\] cannot assert execution_authorized=True",
            ),
            (
                {"items": [{"registration_status": "frozen_result_free"}]},
                r"receipt_payload\.items\[0\] cannot set registration_status='frozen_result_free'",
            ),
            (
                {"items": [{"selected_identifier": "openai/gpt-4o"}]},
                r"receipt_payload\.items\[0\] cannot set selected_identifier='openai/gpt-4o'",
            ),
            (
                {
                    "outer": {
                        "matrix": [
                            [
                                {"held_out_enrolled": False},
                                {"selected_provider": "anthropic"},
                            ]
                        ]
                    }
                },
                r"receipt_payload\.outer\.matrix\[0\]\[1\] cannot set selected_provider='anthropic'",
            ),
            (
                {
                    "outer": {
                        "matrix": [
                            (
                                {"selected_model": "claude-3-7-sonnet"},
                            )
                        ]
                    }
                },
                r"receipt_payload\.outer\.matrix\[0\]\[0\] cannot set selected_model='claude-3-7-sonnet'",
            ),
        ]
        for payload, pattern in nested_cases:
            with self.subTest(payload=payload):
                before = copy.deepcopy(payload)
                with self.assertRaisesRegex(ValueError, pattern):
                    assert_no_forged_status_claims(
                        payload, context="receipt_payload"
                    )
                with self.assertRaisesRegex(ValueError, pattern):
                    stamp_result_free_receipt(payload)
                self.assertEqual(payload, before)

    def test_rejects_nested_non_bool_false_aliases_and_invalid_types(self) -> None:
        false_aliases: list[Any] = [0, 1, 0.0, "", "false", "true", None, [], {}]
        for flag_key in (
            "development_frozen",
            "held_out_enrolled",
            "frozen_result_free",
            "execution_authorized",
            "outcomes_included",
            "sequence_fold_dedup_verified",
        ):
            for bad_val in false_aliases:
                payload = {"level1": [{"level2": {flag_key: bad_val}}]}
                with self.subTest(flag_key=flag_key, bad_val=bad_val):
                    with self.assertRaisesRegex(
                        ValueError,
                        rf"ctx\.level1\[0\]\.level2 cannot assert {flag_key}=",
                    ):
                        assert_no_forged_status_claims(payload, context="ctx")

        for bad_reg in (None, False, True, 0, "", "enrolled", ["selected_decisions_recorded"]):
            payload = {"nested": {"registration_status": bad_reg}}
            with self.subTest(registration_status=bad_reg):
                with self.assertRaisesRegex(
                    ValueError,
                    r"ctx\.nested cannot set registration_status=",
                ):
                    assert_no_forged_status_claims(payload, context="ctx")

        for sel_key in ("selected_identifier", "selected_provider", "selected_model"):
            for bad_sel in ("", False, True, 0, [], {}):
                payload = {"nested": [{"inner": {sel_key: bad_sel}}]}
                with self.subTest(sel_key=sel_key, bad_sel=bad_sel):
                    with self.assertRaisesRegex(
                        ValueError,
                        rf"ctx\.nested\[0\]\.inner cannot set {sel_key}=",
                    ):
                        assert_no_forged_status_claims(payload, context="ctx")

    def test_rejects_cyclic_and_excessively_deep_structures_boundedly(self) -> None:
        cyclic_dict: dict[str, Any] = {"a": {}}
        cyclic_dict["a"]["self_ref"] = cyclic_dict
        with self.assertRaisesRegex(
            ValueError, r"ctx\.a\.self_ref contains a cyclic container reference"
        ):
            assert_no_forged_status_claims(cyclic_dict, context="ctx")

        cyclic_list: list[Any] = []
        cyclic_list.append(cyclic_list)
        with self.assertRaisesRegex(
            ValueError, r"ctx\.items\[0\] contains a cyclic container reference"
        ):
            assert_no_forged_status_claims({"items": cyclic_list}, context="ctx")

        deep: dict[str, Any] = {"leaf": "ok"}
        for _ in range(40):
            deep = {"child": deep}
        with self.assertRaisesRegex(
            ValueError, r"exceeds maximum supported nesting depth"
        ):
            assert_no_forged_status_claims(deep, context="ctx")


if __name__ == "__main__":
    unittest.main()
