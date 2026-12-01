#!/usr/bin/env python3
"""Pure Stage 4 joins and refusal guards over retained owned synthetic records.

This process deliberately does not import the bundle builder: its cold-import
provenance boundary belongs to the separate integration-test process.
"""
from __future__ import annotations

import copy
import hashlib
import unittest
from pathlib import Path
from typing import Any

from phenix_stage3_contracts import canonical_json_bytes, canonical_json_sha256, parse_strict_json_bytes
from phenix_stage4_manifest import (
    FREEZE_BLOCKERS,
    RESULT_FREE_FIELDS,
    STAGE4_MANIFEST_SCHEMA,
    _build_join_receipt,
    _guard_result_free,
    _validate_manifest_shape,
    freeze_request_evidence,
)

ROOT = Path(__file__).resolve().parents[1]
STAGE3 = "ref/research/data/phenix_stage3_2026-11-17/"
SOURCES = {
    "cohort": "private/intake/cohort_quota_receipt.json",
    "pool": "private/source_pool/source_pool_summary.json",
    "schedules": "private/human/comparative_schedules_by_target.json",
    "humans": "private/human/private_human_allocation_and_schedule_contract.json",
    "u11": "private/active_site/u11_materialized_contracts_by_target.json",
    "reciprocal": "private/evaluators/reciprocal_evaluator_contracts_by_target.json",
    "plans": "private/rsleep/rsleep_partition_plans_by_target.json",
    "transforms": "private/rsleep/rsleep_transformation_manifests_by_target.json",
}


def _fixture() -> tuple[dict[str, Any], dict[str, Any]]:
    records, descriptors = {}, {}
    for key, relative in SOURCES.items():
        path = STAGE3 + relative
        raw = (ROOT / path).read_bytes()
        record = parse_strict_json_bytes(raw, field_name=path)
        records[key] = record
        descriptors[key] = {
            "relpath": path, "sha256": hashlib.sha256(raw).hexdigest(),
            "size_bytes": len(raw), "canonical_json_sha256": canonical_json_sha256(record),
        }
    return records, descriptors


def _reseal_owned_source(records: dict[str, Any], descriptors: dict[str, Any], key: str) -> None:
    """Make a coherent private test view; this is not public upstream admission."""
    raw = canonical_json_bytes(records[key]) + b"\n"
    descriptors[key].update({
        "sha256": hashlib.sha256(raw).hexdigest(), "size_bytes": len(raw),
        "canonical_json_sha256": canonical_json_sha256(records[key]),
    })


def _owned_manifest() -> dict[str, Any]:
    families = ["D5b-1", "D5b-2", "D5b-3", "D5b-4", "P6-1", "P6-2", "P6-3"]
    record = {
        **copy.deepcopy(RESULT_FREE_FIELDS),
        "schema": STAGE4_MANIFEST_SCHEMA, "synthetic": True,
        "artifacts": [
            {"relative_path": "figures/" + family.lower() + ".svg",
             "sha256": "a" * 64, "size_bytes": 1, "artifact_kind": "owned_synthetic_svg"}
            for family in families
        ],
        "artifact_count": 7, "svg_family_ids": families,
        "freeze_blocker_ids": list(FREEZE_BLOCKERS),
        "trajectory_packet_replay": {"issue": 1478, "resolved": False},
    }
    record["manifest_sha256"] = canonical_json_sha256(record)
    return record


def _reseal_manifest(record: dict[str, Any]) -> None:
    record["manifest_sha256"] = canonical_json_sha256({
        key: value for key, value in record.items() if key != "manifest_sha256"
    })


class Stage4ManifestTests(unittest.TestCase):
    def test_retained_join_counts_and_full_identities(self):
        records, descriptors = _fixture()
        receipt = _build_join_receipt(records, descriptors)
        counts = receipt["counts"]
        self.assertEqual(counts["targets"], 48)
        self.assertEqual(counts["tier_counts"], {tier: 12 for tier in ("T1", "T2", "T3", "T4")})
        self.assertEqual(
            tuple(counts[key] for key in ("comparative_entries", "computational_entries",
                                         "pending_human_sessions")), (324, 240, 84),
        )
        self.assertEqual(
            tuple(counts[key] for key in (
                "holo_or_metal_targets", "materialized_holo_or_metal_targets",
                "unmaterialized_holo_or_metal_targets", "materialized_apo_targets",
                "unmaterialized_apo_targets", "reciprocal_targets",
            )), (20, 6, 14, 1, 27, 5),
        )
        self.assertEqual(len(receipt["materialized_u11_target_ids"]), 7)
        self.assertEqual(len({row["source_entry"]["trajectory_id"]
                              for row in receipt["schedule_lineage"]}), 324)
        humans = [row for row in receipt["schedule_lineage"] if row["human_session"] is not None]
        self.assertEqual(len(humans), 84)
        self.assertTrue(all(row["source_entry"]["scheduled_disposition"] == "pending_human_session"
                            for row in humans))
        self.assertEqual(receipt["source_descriptors"], descriptors)
        self.assertEqual(receipt["join_receipt_sha256"], canonical_json_sha256({
            key: value for key, value in receipt.items() if key != "join_receipt_sha256"
        }))
        self.assertEqual(
            receipt["target_lineage"][0]["cohort_candidate"],
            records["cohort"]["candidates"][0],
        )

    def test_coherent_owned_target_mutations_reach_join_checks(self):
        changes = (
            ("d_min", 9.0), ("resolution_tier", "T4"), ("metadata_sha256", "1" * 64),
            ("parent_model_sha256", "2" * 64), ("parent_mtz_sha256", "3" * 64),
            ("accession", "9ZZZ"), ("is_holo_or_metalloprotein", False),
        )
        for field, changed in changes:
            with self.subTest(field=field):
                records, descriptors = _fixture()
                records["cohort"]["candidates"][0][field] = changed
                _reseal_owned_source(records, descriptors, "cohort")
                with self.assertRaises(ValueError):
                    _build_join_receipt(records, descriptors)
        records, descriptors = _fixture()
        records["cohort"]["candidates"].append(copy.deepcopy(records["cohort"]["candidates"][0]))
        _reseal_owned_source(records, descriptors, "cohort")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            _build_join_receipt(records, descriptors)

    def test_session_role_refiner_repeat_and_input_joins(self):
        changes = (
            (0, "refiner_id", "R02"), (0, "tier", True), (0, "track_id", "perturbation_recovery"),
            (0, "trajectory_id", "unrelated"), (0, "role", "repeat"),
            (0, "starting_model_sha256", "1" * 64),
            (0, "common_analysis_derivative_mtz_sha256", "2" * 64),
            (0, "allowed_restraints_digest_sha256", "3" * 64),
            (0, "frozen_input_bundle_sha256", "4" * 64),
        )
        for index, key, value in changes:
            with self.subTest(key=key):
                records, descriptors = _fixture()
                records["humans"]["verified_sessions"][index][key] = value
                _reseal_owned_source(records, descriptors, "humans")
                with self.assertRaises(ValueError):
                    _build_join_receipt(records, descriptors)
        for key, value in (("repeat_of", "S002"), ("original_chronology_index", 999),
                           ("refiner_id", "R03"), ("participation_kind", "primary_owner")):
            with self.subTest(repeat_key=key):
                records, descriptors = _fixture()
                repeat = next(row for row in records["humans"]["verified_sessions"]
                              if row["session_id"] == "S073")
                repeat[key] = value
                _reseal_owned_source(records, descriptors, "humans")
                with self.assertRaises(ValueError):
                    _build_join_receipt(records, descriptors)

    def test_schedule_and_derivative_replacements_are_rejected(self):
        for mutation in ("track", "duplicate_arm", "orphan_session", "swapped_target"):
            with self.subTest(mutation=mutation):
                records, descriptors = _fixture()
                schedule = records["schedules"]["schedules_by_target_id"]["T001"]
                if mutation == "track":
                    schedule["entries"][0]["track_id"] = "perturbation_recovery"
                elif mutation == "duplicate_arm":
                    row = next(row for row in schedule["entries"] if row["arm_id"] == "1b")
                    row["arm_id"] = "1a"
                elif mutation == "orphan_session":
                    schedule["entries"][0]["session_id"] = "S999"
                else:
                    schedule["entries"][0]["target_id"] = "T002"
                records["humans"]["schedules_by_target_id"]["T001"] = copy.deepcopy(schedule)
                for key in ("schedules", "humans"):
                    _reseal_owned_source(records, descriptors, key)
                with self.assertRaises(ValueError):
                    _build_join_receipt(records, descriptors)
        for source, carrier_key, field in (
            ("plans", "plans_by_target_id", "parent_mtz_sha256"),
            ("transforms", "transformation_manifests_by_target_id", "plan_receipt_sha256"),
            ("transforms", "transformation_manifests_by_target_id", "common_analysis_derivative_mtz_sha256"),
        ):
            with self.subTest(field=field):
                records, descriptors = _fixture()
                records[source][carrier_key]["T001"][field] = "a" * 64
                _reseal_owned_source(records, descriptors, source)
                with self.assertRaises(ValueError):
                    _build_join_receipt(records, descriptors)

    def test_snapshot_digest_and_nested_governance_are_not_self_authorizing(self):
        records, descriptors = _fixture()
        descriptors["cohort"]["canonical_json_sha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "byte-verified JSON snapshot"):
            _build_join_receipt(records, descriptors)
        for key, expected in RESULT_FREE_FIELDS.items():
            replacements = (
                [True, 0, "false"] if expected is False else
                ["chosen", 0, False] if expected is None else
                [[{}], {}, None] if type(expected) is list else
                ["unregistered"]
            )
            for value in replacements:
                with self.subTest(key=key, value=value):
                    record = copy.deepcopy(RESULT_FREE_FIELDS)
                    record["nested"] = {key: value}
                    with self.assertRaises(ValueError):
                        _guard_result_free(record, require_envelope=True)

    def test_manifest_resealed_inventory_and_blocker_forgeries(self):
        manifest = _owned_manifest()
        _validate_manifest_shape(manifest)
        for mutation in ("blocker", "svg", "duplicate", "escape", "root_artifact",
                         "wrong_count", "resolved", "bool_issue"):
            with self.subTest(mutation=mutation):
                changed = copy.deepcopy(manifest)
                if mutation == "blocker":
                    changed["freeze_blocker_ids"].remove("1478_per_trajectory_packet_replay_unresolved")
                elif mutation == "svg":
                    changed["svg_family_ids"].pop()
                elif mutation == "duplicate":
                    changed["artifacts"][1] = copy.deepcopy(changed["artifacts"][0])
                elif mutation == "escape":
                    changed["artifacts"][0]["relative_path"] = "../escape.svg"
                elif mutation == "root_artifact":
                    changed["artifacts"][0]["relative_path"] = "bundle_manifest.json"
                elif mutation == "wrong_count":
                    changed["artifact_count"] = True
                elif mutation == "resolved":
                    changed["trajectory_packet_replay"]["resolved"] = True
                else:
                    changed["trajectory_packet_replay"]["issue"] = True
                _reseal_manifest(changed)
                with self.assertRaises(ValueError):
                    _validate_manifest_shape(changed)

    def test_no_caller_can_unlock_real_freeze(self):
        for selected in (None, "caller_selected_snapshot"):
            request = {
                "frozen_result_free": True, "selected_identifier": selected,
                "development_frozen": True, "held_out_enrolled": True,
                "resolved_blockers": {key: True for key in FREEZE_BLOCKERS},
            }
            with self.assertRaisesRegex(ValueError, "do not admit"):
                freeze_request_evidence(request)
        evidence = freeze_request_evidence({
            "frozen_result_free": False,
            "resolved_blockers": {key: True for key in FREEZE_BLOCKERS},
        })
        self.assertFalse(evidence["freeze_admitted"])
        self.assertEqual(evidence["blocker_ids"], list(FREEZE_BLOCKERS))
        self.assertEqual(evidence["actual_trial_outcomes"], [])


if __name__ == "__main__":
    unittest.main()
