"""Pure, result-free Stage 1–4 joins; this module never admits a study freeze.

The bundle builder supplies byte-verified upstream snapshots after invoking the
public Stage 2 and Stage 3 verifiers. These pure joins preserve that ancestry;
they neither execute scientific tools nor turn caller assertions into execution
authority. A successful synthetic contract replay is not a frozen study.
"""
from __future__ import annotations

import copy
from collections import Counter
from collections.abc import Mapping
from typing import Any

from phenix_stage3_contracts import (
    assert_no_forged_status_claims,
    canonical_json_sha256,
    validate_finite_number,
    validate_non_empty_str,
    validate_portable_relpath,
    validate_sha256,
    validate_strict_int,
)

STAGE4_MANIFEST_SCHEMA = "phenix_stage4_result_free_bundle_manifest_v1"
STAGE4_JOIN_SCHEMA = "phenix_stage4_verified_upstream_joins_v1"
REGISTRATION_STATUS = "selected_decisions_recorded"
TIERS = ("T1", "T2", "T3", "T4")
COMPUTATIONAL_SOURCE_ARMS = (
    "1a", "1b", "3a_derivative", "3b-refine-only", "3b-plus-readyset",
)
RESULT_FREE_FIELDS: dict[str, Any] = {
    "registration_status": REGISTRATION_STATUS,
    "selected_identifier": None,
    "selected_provider": None,
    "selected_model": None,
    "development_frozen": False,
    "held_out_enrolled": False,
    "frozen_result_free": False,
    "execution_authorized": False,
    "outcomes_included": False,
    "allocation_approved_for_live_panel": False,
    "pass_criterion_bindings": [],
    "actual_trial_outcomes": [],
    "execution_records": [],
}
FREEZE_BLOCKERS = (
    "selected_provider_snapshot_unselected",
    "development_not_frozen",
    "held_out_cohort_not_enrolled",
    "1478_per_trajectory_packet_replay_unresolved",
    "live_statistical_synthesis_conventions_unselected",
    "tier_adp_tls_levels_unselected",
    "perturbation_execution_conventions_unselected",
    "reciprocal_bin_domain_declaration_unselected",
    "t16_stage2_readout_contract_unselected",
    "full_site_and_sequence_fold_coverage_unverified",
    "human_accounting_and_live_allocation_unapproved",
)
_FALSE_FIELDS = frozenset(
    key for key, value in RESULT_FREE_FIELDS.items() if value is False
)
_NULL_FIELDS = frozenset(
    key for key, value in RESULT_FREE_FIELDS.items() if value is None
)
_EMPTY_FIELDS = frozenset(
    key for key, value in RESULT_FREE_FIELDS.items() if type(value) is list
)


def _mapping(value: Any, label: str) -> dict[str, Any]:
    if type(value) is not dict:
        raise ValueError(f"{label} must be a JSON object.")
    return value


def _list(value: Any, label: str) -> list[Any]:
    if type(value) is not list:
        raise ValueError(f"{label} must be a JSON array.")
    return value


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _guard_result_free(record: Mapping[str, Any], *, require_envelope: bool) -> None:
    """Reject nested promotions and type aliases, including Stage 4-only fields."""
    assert_no_forged_status_claims(record, context="stage4")
    if require_envelope:
        for key, expected in RESULT_FREE_FIELDS.items():
            _require(key in record, f"stage4 missing required governance field {key}.")
            actual = record[key]
            _require(
                type(actual) is type(expected) and actual == expected,
                f"stage4.{key} must remain {expected!r}.",
            )

    def visit(value: Any) -> None:
        if isinstance(value, Mapping):
            for key, child in value.items():
                if key in _FALSE_FIELDS:
                    _require(child is False, f"stage4.{key} must remain false.")
                elif key in _NULL_FIELDS:
                    _require(child is None, f"stage4.{key} must remain null.")
                elif key in _EMPTY_FIELDS:
                    _require(
                        type(child) is list and not child,
                        f"stage4.{key} must remain an empty array.",
                    )
                visit(child)
        elif type(value) is list:
            for child in value:
                visit(child)

    visit(record)


def _result_free(payload: Mapping[str, Any]) -> dict[str, Any]:
    _guard_result_free(payload, require_envelope=False)
    result = {**copy.deepcopy(dict(payload)), **copy.deepcopy(RESULT_FREE_FIELDS)}
    _guard_result_free(result, require_envelope=True)
    return result


def freeze_request_evidence(request: Mapping[str, Any]) -> dict[str, Any]:
    """Return refusal evidence; no caller-provided resolution can unlock a freeze."""
    _mapping(request, "freeze request")
    if request.get("frozen_result_free") is not False:
        raise ValueError(
            "Stage 4 synthetic contracts do not admit frozen_result_free=true; "
            "a separately reviewed real-freeze implementation and evidence are required."
        )
    _guard_result_free(request, require_envelope=False)
    return _result_free({
        "schema": "phenix_stage4_freeze_refusal_v1",
        "freeze_admitted": False,
        "blocker_ids": list(FREEZE_BLOCKERS),
        "caller_claimed_resolution_is_not_authority": True,
        "refmac_f3_attempt05_status": (
            "HELD until real frozen_result_free Stage 4 lands on main "
            "and separate execution approval"
        ),
    })


def _unique(rows: Any, key: str, label: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for raw in _list(rows, label):
        row = _mapping(raw, label + " row")
        identity = validate_non_empty_str(row.get(key), field_name=label + "." + key)
        _require(identity not in result, f"{label} duplicate {key}: {identity}.")
        result[identity] = row
    return result


def _source_record(
    records: Mapping[str, Any], descriptors: Mapping[str, Any], key: str,
) -> dict[str, Any]:
    record = _mapping(records.get(key), "upstream " + key)
    descriptor = _mapping(descriptors.get(key), "upstream descriptor " + key)
    validate_portable_relpath(descriptor.get("relpath"), field_name=key + ".relpath")
    validate_sha256(descriptor.get("sha256"), field_name=key + ".sha256")
    validate_strict_int(
        descriptor.get("size_bytes"), field_name=key + ".size_bytes", min_value=1,
    )
    expected = validate_sha256(
        descriptor.get("canonical_json_sha256"),
        field_name=key + ".canonical_json_sha256",
    )
    _require(
        canonical_json_sha256(record) == expected,
        f"{key} differs from its byte-verified JSON snapshot.",
    )
    _guard_result_free(record, require_envelope=False)
    return record


def _build_join_receipt(
    records: Mapping[str, Any], descriptors: Mapping[str, Any],
) -> dict[str, Any]:
    """Join already verified snapshots without granting them new readiness."""
    cohort = _source_record(records, descriptors, "cohort")
    pool = _source_record(records, descriptors, "pool")
    schedules = _source_record(records, descriptors, "schedules")
    humans = _source_record(records, descriptors, "humans")
    u11 = _source_record(records, descriptors, "u11")
    reciprocal = _source_record(records, descriptors, "reciprocal")
    plans = _source_record(records, descriptors, "plans")
    transforms = _source_record(records, descriptors, "transforms")
    dev_digest = validate_sha256(
        cohort.get("dev_exclusions_manifest_sha256"), field_name="cohort dev exclusions",
    )
    _require(pool.get("dev_exclusions_manifest_sha256") == dev_digest,
             "Cohort and source pool development exclusions disagree.")
    candidates = _unique(cohort.get("candidates"), "target_id", "cohort")
    accessions = _mapping(pool.get("private_accession_by_target_id"), "source accessions")
    pool_targets = _unique(pool.get("target_digests"), "target_id", "source pool")
    human_targets = _unique(humans.get("verified_targets"), "target_id", "human targets")
    source_schedules = _mapping(schedules.get("schedules_by_target_id"), "schedules")
    _require(
        len(candidates) == 48
        and set(candidates) == set(pool_targets) == set(human_targets)
        == set(source_schedules),
        "Stage 4 requires the exact same 48 target identities across source joins.",
    )
    _require(
        humans.get("schedules_by_target_id") == source_schedules,
        "Human and comparative source schedules differ.",
    )
    sessions = _unique(humans.get("verified_sessions"), "session_id", "human sessions")
    _require(len(sessions) == 84, "The retained synthetic schedule has 84 pending sessions.")
    _require(
        humans.get("allocation_approved_for_live_panel") is False,
        "Synthetic human accounting is not approved live allocation.",
    )
    partition_plans = _mapping(plans.get("plans_by_target_id"), "partition plans")
    transformations = _mapping(
        transforms.get("transformation_manifests_by_target_id"), "transformations",
    )
    _require(
        set(partition_plans) == set(candidates) == set(transformations),
        "Partition and derivative inventories must match all retained targets.",
    )
    target_inventory: list[dict[str, Any]] = []
    target_lineage: list[dict[str, Any]] = []
    schedule_lineage: list[dict[str, Any]] = []
    used_sessions: set[str] = set()
    used_trajectories: set[str] = set()
    tier_counts: Counter[str] = Counter()
    holo_counts: Counter[str] = Counter()
    for target_id in sorted(candidates):
        candidate, source, human_target = (
            candidates[target_id], pool_targets[target_id], human_targets[target_id],
        )
        tier = candidate.get("resolution_tier")
        _require(candidate.get("accession") == accessions.get(target_id),
                 "Cohort/source accession identity mismatch.")
        _require(tier in TIERS and source.get("tier_id") == tier, "Target tier mismatch.")
        tier_number = validate_strict_int(
            human_target.get("tier"), field_name="human target tier",
            min_value=1, max_value=4,
        )
        _require(TIERS[tier_number - 1] == tier, "Human target tier mismatch.")
        d_min = validate_finite_number(
            candidate.get("d_min"), field_name="candidate d_min", strictly_positive=True,
        )
        _require(
            validate_finite_number(source.get("d_min"), field_name="pool d_min",
                                   strictly_positive=True) == d_min,
            "Source resolution mismatch.",
        )
        for field in ("metadata_sha256", "parent_model_sha256", "parent_mtz_sha256"):
            validate_sha256(candidate.get(field), field_name=target_id + "." + field)
            _require(candidate[field] == source.get(field), f"{target_id} {field} mismatch.")
        summary_sha = validate_sha256(
            source.get("target_source_summary_sha256"), field_name="target source summary",
        )
        _require(
            type(candidate.get("is_holo_or_metalloprotein")) is bool
            and type(source.get("is_holo_or_metalloprotein")) is bool
            and candidate["is_holo_or_metalloprotein"]
            == source.get("is_holo_or_metalloprotein"),
            "Target holo classification mismatch.",
        )
        tier_counts[tier] += 1
        holo_counts[tier] += int(candidate["is_holo_or_metalloprotein"])
        plan = _mapping(partition_plans[target_id], "target partition plan")
        transform = _mapping(transformations[target_id], "target transformation")
        for carrier in (plan, transform):
            _require(
                carrier.get("parent_mtz_sha256") == source["parent_mtz_sha256"],
                "Target parent reflection identity mismatch.",
            )
        _require(
            transform.get("plan_receipt_sha256") == plan.get("plan_receipt_sha256"),
            "Derivative transformation does not bind the retained partition plan.",
        )
        for field, expected in (
            ("starting_model_sha256", source["parent_model_sha256"]),
            ("common_analysis_derivative_mtz_sha256",
             transform.get("common_analysis_derivative_mtz_sha256")),
            ("allowed_restraints_digest_sha256", source.get("allowed_restraints_digest_sha256")),
        ):
            validate_sha256(expected, field_name=target_id + "." + field)
            _require(human_target.get(field) == expected, f"Human target {field} mismatch.")
        validate_sha256(human_target.get("frozen_input_bundle_sha256"), field_name="frozen input")
        schedule = _mapping(source_schedules[target_id], "target schedule")
        _require(schedule.get("target_id") == target_id, "Schedule target mismatch.")
        _require(
            human_target.get("schedule_id") == schedule.get("schedule_id")
            and human_target.get("schedule_sha256") == schedule.get("schedule_sha256"),
            "Human target schedule identity mismatch.",
        )
        rows = _list(schedule.get("entries"), "schedule entries")
        comp_counts: Counter[str] = Counter()
        target_sessions: list[str] = []
        target_human_trajectories: list[str] = []
        for raw in rows:
            entry = _mapping(raw, "schedule entry")
            _require(entry.get("target_id") == target_id, "Entry target mismatch.")
            _require(entry.get("track_id") == "clean_null", "Retained schedule track changed.")
            trajectory = validate_non_empty_str(
                entry.get("trajectory_id"), field_name="trajectory_id",
            )
            _require(trajectory not in used_trajectories, "Reused trajectory identity.")
            used_trajectories.add(trajectory)
            arm = entry.get("arm_id")
            session: dict[str, Any] | None = None
            if arm == "2":
                session_id = validate_non_empty_str(entry.get("session_id"), field_name="session")
                _require(session_id in sessions and session_id not in used_sessions,
                         "Missing, orphaned or reused human session.")
                session = sessions[session_id]
                _require(entry.get("scheduled_disposition") == "pending_human_session",
                         "Human source session must remain pending.")
                for key, expected in (
                    ("target_id", target_id), ("trajectory_id", trajectory),
                    ("track_id", "clean_null"), ("tier", tier_number),
                    ("starting_model_sha256", human_target["starting_model_sha256"]),
                    ("common_analysis_derivative_mtz_sha256",
                     human_target["common_analysis_derivative_mtz_sha256"]),
                    ("allowed_restraints_digest_sha256",
                     human_target["allowed_restraints_digest_sha256"]),
                    ("frozen_input_bundle_sha256", human_target["frozen_input_bundle_sha256"]),
                ):
                    _require(type(session.get(key)) is type(expected)
                             and session[key] == expected, f"Human session {key} mismatch.")
                refiner = validate_non_empty_str(session.get("refiner_id"), field_name="refiner_id")
                _require(refiner in humans.get("refiner_ids", []), "Unknown retained human refiner.")
                role = session.get("role")
                participation = {
                    "primary": "primary_owner", "overlap": "overlap_participant",
                    "repeat": "blinded_repeat",
                }
                _require(role in participation
                         and session.get("participation_kind") == participation[role],
                         "Human role/participation identity mismatch.")
                chronology = validate_strict_int(
                    session.get("chronology_index"), field_name="session chronology", min_value=0,
                )
                if role == "primary":
                    _require(refiner == human_target.get("primary_refiner_id"),
                             "Primary session refiner differs from target allocation.")
                elif role == "overlap":
                    _require(human_target.get("is_overlap_target") is True
                             and refiner != human_target.get("primary_refiner_id"),
                             "Overlap session disagrees with target allocation.")
                if role == "repeat":
                    original_id = session.get("repeat_of")
                    _require(type(original_id) is str and original_id in sessions,
                             "Repeat lacks a retained original session.")
                    original = sessions[original_id]
                    _require(original.get("role") in ("primary", "overlap"),
                             "Repeat cannot refer to another repeat.")
                    for key in (
                        "target_id", "tier", "track_id", "refiner_id",
                        "starting_model_sha256", "common_analysis_derivative_mtz_sha256",
                        "allowed_restraints_digest_sha256", "frozen_input_bundle_sha256",
                    ):
                        _require(session.get(key) == original.get(key),
                                 f"Repeat/original {key} identity mismatch.")
                    original_chronology = validate_strict_int(
                        session.get("original_chronology_index"),
                        field_name="original chronology", min_value=0,
                    )
                    _require(original_chronology == original.get("chronology_index")
                             and original_chronology < chronology,
                             "Repeat chronology does not follow its original session.")
                else:
                    _require(session.get("repeat_of") is None
                             and session.get("original_chronology_index") is None,
                             "Nonrepeat session cannot carry repeat ancestry.")
                used_sessions.add(session_id)
                target_sessions.append(session_id)
                target_human_trajectories.append(trajectory)
            else:
                _require(arm in COMPUTATIONAL_SOURCE_ARMS, "Unknown computational source arm.")
                _require(entry.get("session_id") is None
                         and entry.get("scheduled_disposition") == "scheduled_active",
                         "Computational source disposition changed.")
                comp_counts[arm] += 1
            schedule_lineage.append({
                "target_id": target_id, "tier_id": tier, "d_min": d_min,
                "source_entry": copy.deepcopy(entry),
                "human_session": copy.deepcopy(session),
                "target_input_identity": copy.deepcopy(human_target),
            })
        _require(comp_counts == Counter({arm: 1 for arm in COMPUTATIONAL_SOURCE_ARMS}),
                 "Each retained target needs its five distinct computational arms.")
        _require(
            sorted(target_sessions) == sorted(human_target.get("allocated_human_session_ids", []))
            and sorted(target_human_trajectories)
            == sorted(human_target.get("allocated_human_trajectory_ids", [])),
            "Human allocation and schedule session identities disagree.",
        )
        target_inventory.append({
            "target_id": target_id, "tier_id": tier, "d_min": d_min,
            "source_sha256": summary_sha,
        })
        target_lineage.append({
            "target_id": target_id, "cohort_candidate": copy.deepcopy(candidate),
            "source_pool_target": copy.deepcopy(source),
            "human_target": copy.deepcopy(human_target),
            "partition_plan_receipt_sha256": plan["plan_receipt_sha256"],
            "transformation_manifest_sha256": transform["transformation_manifest_sha256"],
        })
    _require(tier_counts == Counter({tier: 12 for tier in TIERS}), "Unbalanced retained tiers.")
    _require(all(holo_counts[tier] >= 4 for tier in TIERS), "Retained holo quota mismatch.")
    _require(used_sessions == set(sessions), "Orphan human sessions remain.")
    _require(len(schedule_lineage) == 324, "Retained comparative schedule must have 324 entries.")
    materialized = _mapping(u11.get("materialized_by_target_id"), "U11 materialization")
    reciprocal_by_target = _mapping(reciprocal.get("reciprocal_by_target_id"), "reciprocal")
    _require(set(materialized) <= set(candidates), "U11 target outside retained cohort.")
    _require(set(reciprocal_by_target) <= set(candidates), "Evaluator target outside retained cohort.")
    materialized_holo = sum(
        candidates[target_id]["is_holo_or_metalloprotein"] for target_id in materialized
    )
    total_holo = sum(holo_counts.values())
    _require(Counter(row["role"] for row in sessions.values())
             == Counter({"primary": 48, "overlap": 24, "repeat": 12}),
             "Retained human role accounting changed.")
    receipt = _result_free({
        "schema": STAGE4_JOIN_SCHEMA,
        "synthetic": True,
        "source_descriptors": copy.deepcopy(dict(descriptors)),
        "target_inventory": target_inventory,
        "target_lineage": target_lineage,
        "schedule_lineage": schedule_lineage,
        "counts": {
            "targets": 48, "tier_counts": dict(tier_counts),
            "holo_or_metal_by_tier": dict(holo_counts),
            "comparative_entries": 324, "computational_entries": 240,
            "pending_human_sessions": 84,
            "u11_materialized_targets": len(materialized),
            "reciprocal_targets": len(reciprocal_by_target),
            "holo_or_metal_targets": total_holo,
            "materialized_holo_or_metal_targets": materialized_holo,
            "unmaterialized_holo_or_metal_targets": total_holo - materialized_holo,
            "materialized_apo_targets": len(materialized) - materialized_holo,
            "unmaterialized_apo_targets": 48 - total_holo - (len(materialized) - materialized_holo),
        },
        "materialized_u11_target_ids": sorted(materialized),
        "reciprocal_target_ids": sorted(reciprocal_by_target),
        "live_human_accounting_selected": False,
        "freeze_blocker_ids": list(FREEZE_BLOCKERS),
    })
    receipt["join_receipt_sha256"] = canonical_json_sha256(receipt)
    return receipt


def _validate_manifest_shape(manifest: Mapping[str, Any]) -> None:
    """Check closed governance/inventory facts before trusted byte comparison."""
    _mapping(manifest, "Stage 4 manifest")
    _guard_result_free(manifest, require_envelope=True)
    _require(manifest.get("schema") == STAGE4_MANIFEST_SCHEMA
             and manifest.get("synthetic") is True,
             "Wrong Stage 4 synthetic manifest schema.")
    _require(manifest.get("freeze_blocker_ids") == list(FREEZE_BLOCKERS),
             "The complete source-backed freeze blocker inventory is required.")
    artifacts = _list(manifest.get("artifacts"), "manifest artifacts")
    count = validate_strict_int(manifest.get("artifact_count"), field_name="artifact count", min_value=1)
    _require(count == len(artifacts), "Artifact count differs from inventory.")
    paths: set[str] = set()
    for descriptor in artifacts:
        _mapping(descriptor, "artifact descriptor")
        _require(set(descriptor) == {"relative_path", "sha256", "size_bytes", "artifact_kind"},
                 "Unexpected artifact descriptor fields.")
        path = validate_portable_relpath(descriptor["relative_path"], field_name="artifact relative path")
        _require(path not in paths and path != "bundle_manifest.json", "Duplicate/root artifact path.")
        paths.add(path)
        validate_sha256(descriptor["sha256"], field_name="artifact sha256")
        validate_strict_int(descriptor["size_bytes"], field_name="artifact size", min_value=1)
        validate_non_empty_str(descriptor["artifact_kind"], field_name="artifact kind")
    _require(manifest.get("svg_family_ids")
             == ["D5b-1", "D5b-2", "D5b-3", "D5b-4", "P6-1", "P6-2", "P6-3"],
             "All seven distinct SVG families must remain in the manifest.")
    _require(
        {path for path in paths if path.endswith(".svg")}
        == {"figures/" + family.lower() + ".svg" for family in manifest["svg_family_ids"]},
        "SVG artifact inventory differs from the seven declared families.",
    )
    trajectory = _mapping(manifest.get("trajectory_packet_replay"), "trajectory replay")
    _require(type(trajectory.get("issue")) is int and trajectory["issue"] == 1478
             and trajectory.get("resolved") is False,
             "Per-trajectory packet replay remains unresolved.")
    declared = validate_sha256(manifest.get("manifest_sha256"), field_name="manifest sha256")
    payload = {key: value for key, value in manifest.items() if key != "manifest_sha256"}
    _require(canonical_json_sha256(payload) == declared, "Manifest self-digest mismatch.")
