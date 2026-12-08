#!/usr/bin/env python3
"""Synthetic-only checks for the bounded retained 1SAR input join; no native tools."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

import copy
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from adhoc import onesar_input_qualification_2026_12_08 as qualification  # noqa: E402
import onesar_rerun  # noqa: E402
from t03_reflection_retention import audit_mtz_retention  # noqa: E402
from test_onesar_rerun import _build_synthetic_mtz  # noqa: E402

COLS = [("H", "H", "1"), ("K", "H", "1"), ("L", "H", "1"),
        ("F-obs", "F", "1"), ("SIGF-obs", "Q", "1"), ("R-free-flags", "I", "1")]
EXTRAS = [(f"calculated_{i}", "F", "1") for i in range(10)]
ROWS = [
    (1, 0, 0, 10, 1, 0), (2, 0, 0, 20, 2, 1),
    (3, 0, 0, 0, 1, 0), (4, 0, 0, -2, 1, 0),
    (5, 0, 0, float("nan"), float("nan"), float("nan")),
    (6, 0, 0, 5, 0, 0), (7, 0, 0, 5, -1, 1),
    (8, 0, 0, 5, float("inf"), 0), (9, 0, 0, 5, float("nan"), 1),
    (10, 0, 0, float("inf"), 1, 0),
]


def _sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _encode(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, allow_nan=False).encode("ascii")


def _original(rows=ROWS, *, columns=None) -> bytes:
    return _build_synthetic_mtz([(*row, *range(10)) for row in rows],
                                columns=columns if columns is not None else COLS + EXTRAS)


def _case(original=None, projection=None) -> dict:
    """Own the synthetic historical artifacts; do not use committed scientific bytes."""
    original = _original() if original is None else original
    projection = _build_synthetic_mtz(ROWS) if projection is None else projection
    ledger = onesar_rerun.build_input_hkl_ledger(projection)
    ledger_bytes = _encode(ledger)
    audit = audit_mtz_retention(original, projection,
                                input_labels=qualification.LABELS,
                                output_labels=qualification.LABELS,
                                flag_values={0, 1}, free_value=1)
    original_layout = onesar_rerun._inspect_mtz_layout(original, qualification.LABELS)
    admission = {
        "schema_version": 1,
        "archive": {"archive_id": onesar_rerun.ARCHIVE_ID,
                    "archive_sha256": onesar_rerun.ARCHIVE_SHA256},
        "mtz": {"member": onesar_rerun.MTZ_MEMBER, "sha256": _sha(original),
                "subject_ref": f"mtz:sha256:{_sha(original)}"},
        "projection": {
            "input_sha256": _sha(original), "projected_sha256": _sha(projection),
            "input_ncols": 16, "projected_ncols": 6, "nrows": len(ROWS),
            "projected_columns": ["H", "K", "L", *qualification.LABELS],
            "retained_dataset_ids": ["1"],
            "crystallographic_context": original_layout["context"], "retention_audit": audit,
        },
        "staged_files": {"original_data_mtz_sha256": _sha(original),
                         "projected_observations_mtz_sha256": _sha(projection),
                         "input_hkl_ledger_json_sha256": _sha(ledger_bytes)},
        "input_ledger_counts": ledger["counts"],
        "subject": {"subject_id": "synthetic-fixture-only"},
    }
    blobs = {"original": original, "projection": projection,
             "admission": _encode(admission), "projected_ledger": ledger_bytes}
    return {**blobs, "expected_sha256": {key: _sha(blob) for key, blob in blobs.items()}}


def _replace(case: dict, key: str, blob: bytes) -> dict:
    result = copy.deepcopy(case)
    result[key] = blob
    result["expected_sha256"][key] = _sha(blob)
    return result


def _replace_ledger(case: dict, ledger: dict) -> dict:
    result = _replace(case, "projected_ledger", _encode(ledger))
    admission = json.loads(result["admission"])
    admission["staged_files"]["input_hkl_ledger_json_sha256"] = _sha(result["projected_ledger"])
    return _replace(result, "admission", _encode(admission))


class InputQualificationTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        for hook in (
            "subprocess.run", "subprocess.Popen", "toolchain.run_logged",
            "toolchain.run_to_file", "toolchain.run_capture", "toolchain.run_refmac",
            "refinement_cache.cached_phenix_operation", "onesar_rerun.stage_subject_inputs",
            "onesar_rerun.project_observation_mtz",
        ):
            stack.enter_context(patch(hook, side_effect=AssertionError(f"Forbidden native/write hook: {hook}")))

    def test_complete_positive_and_explicit_eligibility(self):
        case = _case()
        result = qualification.qualify_pair(**case)
        original, projected = result["original_observation"], result["projection_observation"]
        self.assertEqual(original["layout"]["ncols"], 16)
        self.assertEqual(projected["layout"]["ncols"], 6)
        self.assertEqual(original["counts"], {
            "raw_total": 10, "raw_work": 6, "raw_free": 3, "raw_unassigned": 1,
            "eligible_total": 4, "eligible_work": 3, "eligible_free": 1,
            "eligible_zero_f": 1, "eligible_negative_f": 1, "ineligible_total": 6,
            "ineligible_nonfinite_f": 2, "ineligible_nonpositive_or_nonfinite_sigf": 4,
            "ineligible_unassigned_flag": 1,
        })
        # Expected membership is specified independently of the ledger builder.
        for name, hkls in {
            "eligible_work": [[1, 0, 0], [3, 0, 0], [4, 0, 0]],
            "eligible_free": [[2, 0, 0]], "raw_unassigned": [[5, 0, 0]],
            "excluded_nonfinite_f": [[5, 0, 0], [10, 0, 0]],
            "excluded_nonpositive_or_nonfinite_sigf": [[6, 0, 0], [7, 0, 0], [8, 0, 0], [9, 0, 0]],
            "eligible_zero_f": [[3, 0, 0]], "eligible_negative_f": [[4, 0, 0]],
        }.items():
            expected = json.dumps(hkls, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=True, allow_nan=False).encode("ascii")
            self.assertEqual(original["partitions"][name],
                             {"count": len(hkls), "hkl_sha256": _sha(expected)})
        self.assertEqual(original["observed_finite_flag_values"], [0, 1])
        self.assertEqual(original["canonical_raw_map_sha256"], projected["canonical_raw_map_sha256"])
        self.assertEqual(result["historical_projected_ledger"]["mtz_sha256"], _sha(case["projection"]))
        self.assertNotEqual(original["mtz_sha256"], projected["mtz_sha256"])
        self.assertEqual(result, qualification.qualify_pair(**case))

    def test_complete_map_is_separate_from_source_order_and_byte_identity(self):
        case = _case(projection=_build_synthetic_mtz(list(reversed(ROWS))))
        result = qualification.qualify_pair(**case)
        original, projected = result["original_observation"], result["projection_observation"]
        self.assertEqual(original["canonical_raw_map_sha256"], projected["canonical_raw_map_sha256"])
        self.assertEqual(original["partitions"], projected["partitions"])
        self.assertNotEqual(original["source_order_raw_rows_sha256"], projected["source_order_raw_rows_sha256"])

    def test_coherent_foreign_original_and_projection_still_fail_external_pins(self):
        baseline = _case()
        changed_original = bytearray(baseline["original"])
        struct.pack_into("<f", changed_original, 80 + 6 * 4, 99)  # An unselected column.
        cases = {
            "original": _case(original=bytes(changed_original)),
            "projection": _case(projection=_build_synthetic_mtz(list(reversed(ROWS)))),
        }
        for name, case in cases.items():
            with self.subTest(name=name):
                case["expected_sha256"][name] = baseline["expected_sha256"][name]
                with self.assertRaisesRegex(ValueError, f"{name} SHA-256 mismatch"):
                    qualification.qualify_pair(**case)

    def test_every_selected_padding_word_is_compared(self):
        baseline = _case()
        for selected_column in (3, 4, 5):
            with self.subTest(column=selected_column):
                projection = bytearray(baseline["projection"])
                struct.pack_into("<I", projection, 80 + 4 * (4 * 6 + selected_column), 0x7FC00001)
                case = _case(projection=bytes(projection))
                self.assertEqual(json.loads(case["admission"])["projection"]["retention_audit"]["audit_status"],
                                 "preserved")
                with self.assertRaisesRegex(ValueError, "complete raw HKL/word/partition map mismatch"):
                    qualification.qualify_pair(**case)

    def test_invalid_eligible_flags_refuse_before_historical_join(self):
        baseline = _case()
        for value in (0.5, 2, float("nan")):
            with self.subTest(flag=value):
                original = bytearray(baseline["original"])
                struct.pack_into("<f", original, 80 + 5 * 4, value)
                with self.assertRaisesRegex(ValueError, "[Ff]lag"):
                    qualification.qualify_pair(**_replace(baseline, "original", bytes(original)))

    def test_absent_foreign_duplicate_and_ambiguous_input_refuse(self):
        baseline = _case()
        duplicate_rows = list(ROWS)
        duplicate_rows[1] = (1, 0, 0, 20, 2, 1)
        fractional_rows = list(ROWS)
        fractional_rows[1] = (1.5, 0, 0, 20, 2, 1)
        missing_label = COLS + EXTRAS
        missing_label[3] = ("Other-F", "F", "1")
        duplicate_label = COLS + EXTRAS
        duplicate_label[6] = ("F-obs", "F", "1")
        for name, blob in {
            "absent bytes": b"", "foreign bytes": b"not an MTZ",
            "duplicate HKL": _original(duplicate_rows), "fractional HKL": _original(fractional_rows),
            "absent label": _original(columns=missing_label),
            "ambiguous label": _original(columns=duplicate_label),
        }.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                qualification.qualify_pair(**_replace(baseline, "original", blob))

    def test_changed_observation_hkl_or_mask_refuses_with_coherent_metadata(self):
        baseline = _case()
        for column, value in ((0, 99), (3, 99), (5, 1)):
            with self.subTest(column=column):
                projection = bytearray(baseline["projection"])
                struct.pack_into("<f", projection, 80 + column * 4, value)
                case = _case(projection=bytes(projection))
                with self.assertRaisesRegex(ValueError, "eligible observation retention mismatch"):
                    qualification.qualify_pair(**case)

    def test_historical_projected_binding_and_redundant_partition_must_agree(self):
        baseline = _case()
        for change in ("identity", "free value", "eligible partition", "padding word"):
            with self.subTest(change=change):
                ledger = json.loads(baseline["projected_ledger"])
                if change == "identity":
                    ledger["mtz_sha256"] = _sha(baseline["original"])
                elif change == "free value":
                    ledger["free_flag_value"] = 0
                elif change == "eligible partition":
                    ledger["eligible_by_hkl"]["1,0,0"]["partition"] = "free"
                else:
                    ledger["ineligible_rows"][0]["f_obs_word_hex"] = "7fc00001"
                with self.assertRaisesRegex(ValueError, "complete historical projected ledger mismatch"):
                    qualification.qualify_pair(**_replace_ledger(baseline, ledger))

    def test_projected_bytes_cannot_be_relabelled_original(self):
        baseline = _case()
        with self.assertRaisesRegex(ValueError, "distinct byte identities"):
            qualification.qualify_pair(**_replace(baseline, "original", baseline["projection"]))

    def test_contradictory_admission_or_duplicate_json_key_refuses(self):
        baseline = _case()
        admission = json.loads(baseline["admission"])
        admission["projection"]["retention_audit"]["free_value"] = 0
        with self.assertRaisesRegex(ValueError, "historical original-to-projection relationship mismatch"):
            qualification.qualify_pair(**_replace(baseline, "admission", _encode(admission)))
        ambiguous = baseline["admission"].replace(b'"schema_version": 1', b'"schema_version": 1, "schema_version": 1')
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            qualification.qualify_pair(**_replace(baseline, "admission", ambiguous))

    def test_output_creation_is_exclusive_and_preserves_existing_bytes(self):
        scratch = SCRIPTS.parent / ".temp"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="test_onesar_input_qualification_", dir=scratch) as directory:
            output = Path(directory) / "receipt.json"
            receipt = qualification.qualify_pair(**_case())
            qualification.write_receipt(receipt, output)
            before = output.read_bytes()
            self.assertEqual(json.loads(before), receipt)
            with self.assertRaises(FileExistsError):
                qualification.write_receipt({"replacement": True}, output)
            self.assertEqual(output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
