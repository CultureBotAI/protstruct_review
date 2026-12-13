#!/usr/bin/env python3
"""Verify retained case/evaluator rows without rerunning scientific measurements.

The fixed source pins identify the reviewed historical records. This helper
checks their bytes and the row's joins, not scientific quality or independence.
Its stdout is a JSON receipt suitable for retention outside the source tree.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[2]
MATRIX = Path("ref/research/data/retained_case_evaluator_qualification_2026-12-12.json")
PILOT = "data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01"
SOURCES = {
    "capture_manifest": {
        "path": f"{PILOT}/manifest.json",
        "sha256": "9b162742515fe2bebcd32021105d1d276eea6eb5cc129fa27f13a0e85be7ac1d",
    },
    "installed_report": {
        "path": "ref/research/data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json",
        "sha256": "6dc28118321ba72e1388fdf2a0c27eabb3dc9696194772910a84545465b0cb7f",
    },
    "audit_implementation": {
        "path": "scripts/t03_reflection_retention.py",
        "sha256": "fdf2b3650f844d6dd602b0b695586bff2b25a5b9202748b1f1c07b79ff353d4a",
    },
}
IDENTITY = {
    "row_id": "1SAR-pilot-T03-retention",
    "case_id": "1SAR",
    "record_kind": "subject_level_retained_audit",
    "baseline": "archived START used as the one-cycle pilot input",
    "endpoint": "2026-12-09 one-cycle reporting pilot output; not historical R4",
    "metric": "T03 reflection retention",
    "units": "reflection counts and integer Miller indices; retention status is categorical",
}
METHOD = {
    "function": "audit_mtz_retention",
    "source_pointer": "/report/reflection_retention/audit",
    "input_domain": (
        "finite F, including zero or negative F; finite positive SIGF; "
        "explicitly encoded integer flags over the input HKL domain"
    ),
    "population_evidence": (
        "retained MTZ bytes and the existing T03 audit; this verifier does not "
        "reconstruct membership from counts or rerun the MTZ audit"
    ),
    "execution": "retained audit result; no new scientific computation",
    "added_row_interpretation": (
        "added_all_nan_rows describes only the selected F-obs/SIGF-obs/R-free-flags "
        "triplet, not every exported MTZ column"
    ),
}
INDEPENDENT_EVIDENCE = {
    "status": "not_established",
    "reason": (
        "The installed report repeats the same capture audit. Equality checks "
        "retained interpretation, not an independent oracle or a new native observation."
    ),
}
COMPARISON = {
    "supported": "subject-level accounting of the retained input and output reflection domains",
    "fixed_domain_paired_fit_supported": False,
    "refinement_benefit_supported": False,
    "reason": (
        "Eleven input-eligible work reflections became ineligible. The unchanged "
        "free count and surviving-intersection agreement do not establish "
        "preservation of the full input-defined domain."
    ),
}
CASE_SOURCE = {
    "path": "ref/research/data/refinement_assessment_1sar_and_controls_2026-10-18.json",
    "sha256": "db100e926bfcf6331c303087846c4d51117a4411c6afdf58877aada5dbf14245",
}
ASSESSMENT_METHOD = {
    "path": "scripts/assess_refinement.py",
    "sha256": "ecfc6f16f9e5b1c845427934036e8f0efd8274c15d8145467444cbca9fb0628d",
}
POPULATION_SOURCE = {
    "path": "data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/populations.json",
    "sha256": "aecce2e6853c52228c67aa217f55381ecf6c4e0112bb4a14defd1a35f22755b2",
}
POPULATION_COMPARISON = {
    "path": "data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04/comparison.json",
    "sha256": "60632134f5413cd3de03ca3e6e6866227055d63e11669b3ea2f5182ff08ad5b8",
}
POPULATION_METHOD = {
    "path": "scripts/onesar_t05_native_population.py",
    "sha256": "9beecf24e5b3fdaf6813b486640c576e9c08927144c810eddcee15354678cc09",
}
ARCHIVE = {
    "path": "data/coscientists/openscientist/cdba2c07-daff-4f60-ae96-12452b3a5fbb_artifacts.zip",
    "sha256": "9fc5352284b7ffa7763c633a3eb4d3d0db96b8c25a1be9bcea361722d2c53054",
}
MODEL_MEMBERS = {
    "START": ("data/1sar.pdb", "6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4"),
    "R4": ("data/1sar_final.pdb", "8cbc1650f8be5a3833f98833fa514ec7d490c2c3bb9aa930413abac05e2a510b"),
    "R5": ("data/1sar_round5.pdb", "25c140b46e18a1d1ec211d985868894f227c827ea0c76f7187d41e1f75c03733"),
    "R6": ("data/1sar_round6.pdb", "5d01ce3645d1295a42f620987785fd8368441418e82a0b6d6992d7f79500c110"),
}
R4_DATA_MEMBER = (
    "data/1sar.mtz", "f36d5fe685a3e524e8809d17d19ce12073acdf339eba2cfd3b0347a818850ab2",
)
HISTORICAL_FIT_SOURCES = {
    "R4": {
        "path": "data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-07.yaml",
        "sha256": "34973db5ae89ca5276cee44f3b5e72c3ef6256810683a20af6a24b1d2c4c3c37",
    },
    "other_stages": {
        "path": "data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-23.yaml",
        "sha256": "1d971c69997d19456d288fa5882547bcdde608c689407d275186f2319a1ae310",
    },
}
HISTORICAL_FIT_IDS = {
    "START": {"r_work": "EVAL_1sar_cdba2c07_2026-09-23_M_round0_rwork",
              "r_free": "EVAL_1sar_cdba2c07_2026-09-23_M_round0_rfree"},
    "R4": {"r_work": "EVAL_1sar_cdba2c07_2026-09-07_M_001",
           "r_free": "EVAL_1sar_cdba2c07_2026-09-07_M_002"},
    "R5": {"r_work": "EVAL_1sar_cdba2c07_2026-09-23_M_round5_rwork",
           "r_free": "EVAL_1sar_cdba2c07_2026-09-23_M_round5_rfree"},
    "R6": {"r_work": "EVAL_1sar_cdba2c07_2026-09-23_M_round6_rwork",
           "r_free": "EVAL_1sar_cdba2c07_2026-09-23_M_round6_rfree"},
}
R4_COMMAND_SOURCE = {
    "path": "data/coscientists/openscientist/EVAL_1sar_cdba2c07_2026-09-07.md",
    "sha256": "c236333e6ffbc7afc33a6eae4cc5ec682ccc3568ed11ab5c2ac700bc2c817408",
}
R4_RECORDED_COMMAND = ["phenix.model_vs_data", "data/1sar_final.pdb", "data/1sar.mtz"]
ROUND4_SOURCE = {
    "path": "ref/research/data/negative_control_round4_recover.json",
    "sha256": "dee4b3994c81ec2e5aecfe86569c36b720f8fd0a9c04581dc96585edb275afdf",
}
ENROLLMENT_SOURCE = {
    "path": "ref/research/data/negative_control_round2_enrolled.json",
    "sha256": "02fc974da9d1f8a2d8fb3c496c13196c200b31d182f1b7323cb25dcc59cbe7da",
}
SCREEN_METHOD = {
    "path": "scripts/screen_round1.py",
    "sha256": "2174ee00f8abba906cd1b6308198514625d7bd7f3f2509a76745308e71cac046",
}
CONTROL_METHOD = {
    "path": "scripts/bench_negative_control.py",
    "sha256": "33632cca718be10e7923a3fbabb1b2b17f26676fdb8be5e1ea22d8664483eeaa",
}
ROUND9_REFMAC_METHOD = {
    "path": "scripts/bench_round8.py",
    "sha256": "cd2dbc74c8d56c754f8cd3927883f6b6712239a4dcbb2bf32c0e7fa0a0b875b0",
    "function": "refmac_conv",
}
ROUND9_REFMAC_CALLER = {
    "path": "scripts/bench_round9.py",
    "sha256": "c671ce0c703845709f4b5dbd7bd5118e567b3290cb7ed736f200c5d34553bb49",
    "function": "regen_null",
}
RECOVERY_METHOD = {
    "path": "scripts/bench_recover_leg.py",
    "sha256": "b5686def212d890e4678d041dedce425a18f60a66128e1f958f88d3ccab3726f",
}
THRESHOLD_SOURCE = {
    "path": "ref/thresholds_and_standards.md",
    "sha256": "b1a78a4072f5fb8e69bd21859da28f7805e8467b8e8b8a90149abbc12fc260cc",
}
THRESHOLD_CRITERION = {
    "source_path": THRESHOLD_SOURCE["path"],
    "historical_source_commit": "70b30e21f7904510ea9e3721671ce0ad69bc8a3f",
    "historical_full_file_sha256": THRESHOLD_SOURCE["sha256"],
    "row_label": "Independent-code-path R-work offset",
    "row_sha256": "77c44135c5693a3b0b4a3c5e871c3bc97d2880e84e0bcfc90109a3abfd10f9f9",
    "row_encoding": "exact UTF-8 Markdown table row including its final LF",
    "current_validation_scope": "exact applicable row only; the historical full-file hash does not attest today's unrelated registry rows",
    "use": "estimator applicability context, not a criterion applied to these historical R-free values",
}
ROUND9_SOURCE = {
    "path": "ref/research/data/negative_control_round9_anis.json",
    "sha256": "d323cdf1ccbb02d5a131b7f1a0912a31fd607e78c63618adb5c9bafb39ebbb46",
}
FIGURE_SOURCE = {
    "path": "data/coscientists/openscientist/slides_2026-12-08_case_series/figures.json",
    "sha256": "52efaf653a0860a9de8b29957286073b61a3b3c8d218ad01a08712cca6b87e5a",
}
FULL_SCOPE = (
    "Eight retained case/readout groups for 1SAR, 7R2H, 6Q01 and 2VXN; "
    "partial DQ05 evidence qualification, not study qualification or a new measurement"
)
ROW_IDS = [
    "1SAR-pilot-T03-retention",
    "1SAR-START-R4-coordinates-inventory",
    "1SAR-historical-fit-trajectory",
    "1SAR-START-native-T05",
    "7R2H-Round4-recovery",
    "6Q01-Round4-recovery",
    "2VXN-Round9-conventions",
    "Round9-structure-aggregate",
]
CONTROL_ABSENCE = {
    "status": "not_located_in_bounded_search",
    "searched": (
        "ignored-inclusive canonical data/ref/.orchestration/.temp and "
        "agent-work/protstruct_review; documented protstruct_bench_inputs cache "
        "and historical temporary cache/work paths"
    ),
    "excluded": "Git stores, environments and recovery internals",
    "not_exhaustive": "arbitrary filenames, archive contents, other user directories or machines",
    "prohibition": "Round-5 agent finals and Round-10 perturbations are not substitutes",
    "observation": "2026-12-12T04:13:56Z source-inspection preflight; not a new runtime search",
}


def _regular_bytes(path: Path) -> bytes:
    """Admit a regular file before reading, including on the opened descriptor."""
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"not a regular source file: {path}")
    flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError(f"not an opened regular source file: {path}")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = -1
            return stream.read()
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f"nonfinite JSON constant: {value}")


def _json(raw: bytes):
    return json.loads(raw, object_pairs_hook=_object, parse_constant=_invalid_constant)


def _same(actual, expected, name: str) -> None:
    # JSON comparison preserves distinctions such as true versus 1.
    options = {"sort_keys": True, "allow_nan": False, "separators": (",", ":")}
    if json.dumps(actual, **options) != json.dumps(expected, **options):
        raise ValueError(f"{name} contradicts retained source")


def _pinned_bytes(repo_root: Path, reference: dict) -> bytes:
    raw = _regular_bytes(repo_root / reference["path"])
    if hashlib.sha256(raw).hexdigest() != reference["sha256"]:
        raise ValueError(f"source digest mismatch: {reference['path']}")
    if "bytes" in reference and len(raw) != reference["bytes"]:
        raise ValueError(f"source size mismatch: {reference['path']}")
    return raw


def _check_pilot_document(repo_root: Path, document: dict) -> dict:
    """Verify the single actual Phase A row against fixed retained sources."""
    try:
        _same(
            sorted(document),
            ["new_scientific_measurements", "rows", "schema_version", "scope"],
            "document fields",
        )
        _same(document["schema_version"], "retained_case_evaluator_qualification_v1", "schema")
        _same(document["new_scientific_measurements"], False, "measurement scope")
        _same(
            document["scope"],
            "Phase A: one retained 1SAR T03 population row; four-case expansion pending",
            "document scope",
        )
        rows = document["rows"]
        if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
            raise ValueError("Phase A requires exactly one actual 1SAR row")
        row = rows[0]
        _same(
            sorted(row),
            sorted([
                *IDENTITY, "sources", "artifacts", "method", "producer", "readout",
                "independent_evidence", "comparison", "holds",
            ]),
            "row fields",
        )
        _same({key: row[key] for key in IDENTITY}, IDENTITY, "case identity (stage/metric included)")
        _same(row["sources"], SOURCES, "source identities")
        _same(row["method"], METHOD, "method and population definition")
        _same(row["independent_evidence"], INDEPENDENT_EVIDENCE, "independent-evidence limit")
        _same(row["comparison"], COMPARISON, "comparison boundary")

        source_bytes = {key: _pinned_bytes(repo_root, value) for key, value in SOURCES.items()}
        capture = _json(source_bytes["capture_manifest"])
        installed = _json(source_bytes["installed_report"])
        report = capture["report"]
        _same(capture["subject"], row["case_id"], "capture subject")
        _same(report["subject"], row["case_id"], "report subject")
        _same(installed["source_kind"], "phenix_refine_capture_v1", "installed source kind")
        _same(installed["capture_report"], report, "installed/capture report equality")

        roles = {
            "baseline_model": report["inputs"]["starting_model"],
            "baseline_data": report["inputs"]["original_data"],
            "endpoint_model": report["outputs"]["roles"]["final_model"],
            "endpoint_data": report["outputs"]["roles"]["combined_reflection_export"],
        }
        expected_artifacts = {
            role: {
                "path": f"{PILOT}/{identity['artifact']}",
                "bytes": identity["bytes"],
                "sha256": identity["sha256"],
            }
            for role, identity in roles.items()
        }
        _same(row["artifacts"], expected_artifacts, "artifact role")
        for identity in expected_artifacts.values():
            _pinned_bytes(repo_root, identity)

        _same(row["readout"], report["reflection_retention"], "retained audit projection")
        audit = row["readout"]["audit"]
        _same(audit["input_sha256"], roles["baseline_data"]["sha256"], "audit input identity")
        _same(audit["output_sha256"], roles["endpoint_data"]["sha256"], "audit output identity")
        _same(audit["audit_status"], "not_preserved", "retention interpretation")
        producer = {
            "refinement_build": report["producer"]["build"]["parsed_build"],
            "source_pointer": "/report/producer",
            "native_returncode": report["execution_evidence"]["native_returncode"],
            "worker_returncode": report["execution_evidence"]["worker"]["returncode"],
            "operational_status": report["status"],
            "scientific_status": report["scientific_status"],
        }
        _same(row["producer"], producer, "producer and operational evidence")
        _same(row["holds"], capture["holds"], "capture holds")
        _same(row["holds"], report["holds"], "report holds")
    except (KeyError, TypeError) as error:
        raise ValueError(f"incomplete qualification row or retained source: {error}") from error

    return {
        "status": "verified",
        "row_count": 1,
        "verified_row_ids": [row["row_id"]],
        "source_join_complete": True,
        "scientific_admission": False,
        "native_execution_performed": False,
        "verified_source_files": len(SOURCES),
        "verified_model_and_mtz_artifacts": len(roles),
        "retention_status": audit["audit_status"],
        "new_scientific_measurements": False,
        "mtz_audit_reexecuted": False,
        "independent_oracle_established": False,
        "fixed_domain_paired_fit_supported": False,
        "scope": "byte identities and explicit retained joins; narrative requires separate review",
    }


def _load_source(repo_root: Path, reference: dict):
    return _json(_pinned_bytes(repo_root, reference))


def _unique(records: list, field: str, value: str) -> dict:
    selected = [item for item in records if item[field] == value]
    if len(selected) != 1:
        raise ValueError(f"source must contain exactly one {field}={value}")
    return selected[0]


def _measurement(value, units: str, estimator: str, population: str, denominator, pointer: str):
    return {
        "value": value,
        "units": units,
        "estimator": estimator,
        "population": population,
        "denominator": denominator,
        "source_pointer": pointer,
    }


def _archive_models_and_r4_data(repo_root: Path, case: dict) -> tuple[dict, dict]:
    provenance = case["provenance"]
    _same(provenance["archive_path"], ARCHIVE["path"], "historical archive path")
    _same(provenance["archive_sha256"], ARCHIVE["sha256"], "historical archive identity")
    artifacts = {}
    with zipfile.ZipFile(io.BytesIO(_pinned_bytes(repo_root, ARCHIVE))) as archive:
        for stage, (member, expected_hash) in {**MODEL_MEMBERS, "R4_data": R4_DATA_MEMBER}.items():
            members = [info for info in archive.infolist() if info.filename == member]
            if len(members) != 1 or members[0].is_dir():
                raise ValueError(f"historical archive member must be unique: {member}")
            raw = archive.read(members[0])
            if hashlib.sha256(raw).hexdigest() != expected_hash:
                raise ValueError(f"historical archive member digest mismatch: {member}")
            artifacts[stage] = {
                "archive": ARCHIVE,
                "member": member,
                "sha256": expected_hash,
                "bytes": len(raw),
                "availability": "actual archive and member bytes verified",
            }
    models = {stage: artifacts[stage] for stage in MODEL_MEMBERS}
    for stage, key in (("START", "starting_model"), ("R4", "packaged_final_model")):
        _same(provenance[key]["archive_member"], models[stage]["member"], "historical model role")
        _same(provenance[key]["sha256"], models[stage]["sha256"], "historical model identity")
    return models, artifacts["R4_data"]


def _historical_evaluator_evidence(repo_root: Path, stage: str, model: dict, values: dict) -> dict:
    """Join eight fixed, full-byte-pinned EVAL rows; not a general YAML parser."""
    reference = HISTORICAL_FIT_SOURCES["R4" if stage == "R4" else "other_stages"]
    lines = _pinned_bytes(repo_root, reference).decode("utf-8").splitlines()
    measurement_ids = HISTORICAL_FIT_IDS[stage]
    for metric, measurement_id in measurement_ids.items():
        starts = [index for index, line in enumerate(lines) if line == f"  - id: {measurement_id}"]
        _same(len(starts), 1, "historical evaluator measurement identity")
        start = starts[0]
        stop = next((index for index in range(start + 1, len(lines))
                     if lines[index].startswith("  - id: ")), len(lines))
        block = lines[start:stop]
        for expected in (
            "    oracle_tool_ref: phenix.model_vs_data",
            f"    metric_definition_ref: T03_{metric.replace('_', '-')}",
            f"    subject_ref: artifact:cdba2c07-daff-4f60-ae96-12452b3a5fbb#{model['member']}",
        ):
            _same(block.count(expected), 1, "historical evaluator tool/metric/subject")
        prefix = "      value_numeric: "
        stored = [line[len(prefix):] for line in block if line.startswith(prefix)]
        _same(len(stored), 1, "historical evaluator value cardinality")
        _same(float(stored[0]), values[metric], "historical evaluator/summary value")
    return {
        "tool_ref": "phenix.model_vs_data",
        "source": reference,
        "measurement_ids": measurement_ids,
        "evidence_status": "historical reported oracle rows; no retained raw-output replay or new evaluator execution",
    }


def _threshold_criterion(repo_root: Path) -> dict:
    raw = _regular_bytes(repo_root / THRESHOLD_CRITERION["source_path"])
    label = THRESHOLD_CRITERION["row_label"].encode("utf-8")
    selected = []
    for line in raw.splitlines(keepends=True):
        cells = line.split(b"|", 2)
        if len(cells) == 3 and not cells[0].strip() and cells[1].strip() == label:
            selected.append(line)
    if len(selected) != 1 or hashlib.sha256(selected[0]).hexdigest() != THRESHOLD_CRITERION["row_sha256"]:
        raise ValueError("applicable R-work criterion context changed or is not unique")
    return THRESHOLD_CRITERION


def _pilot_row(repo_root: Path) -> dict:
    report = _load_source(repo_root, SOURCES["capture_manifest"])["report"]
    roles = {
        "baseline_model": report["inputs"]["starting_model"],
        "baseline_data": report["inputs"]["original_data"],
        "endpoint_model": report["outputs"]["roles"]["final_model"],
        "endpoint_data": report["outputs"]["roles"]["combined_reflection_export"],
    }
    return {
        **IDENTITY,
        "sources": SOURCES,
        "artifacts": {
            name: {"path": f"{PILOT}/{item['artifact']}", "bytes": item["bytes"], "sha256": item["sha256"]}
            for name, item in roles.items()
        },
        "method": METHOD,
        "producer": {
            "refinement_build": report["producer"]["build"]["parsed_build"],
            "source_pointer": "/report/producer",
            "native_returncode": report["execution_evidence"]["native_returncode"],
            "worker_returncode": report["execution_evidence"]["worker"]["returncode"],
            "operational_status": report["status"],
            "scientific_status": report["scientific_status"],
        },
        "readout": report["reflection_retention"],
        "independent_evidence": INDEPENDENT_EVIDENCE,
        "comparison": COMPARISON,
        "holds": report["holds"],
    }


def _historical_coordinate_row(case: dict, models: dict) -> dict:
    base = "/case_study_1sar/change_relative_to_input/coordinate_and_b_factor_changes/shared_ca_atoms"
    ca = case["change_relative_to_input"]["coordinate_and_b_factor_changes"]["shared_ca_atoms"]
    population = "shared C-alpha atoms from archived START and packaged R4, chains A/B"
    denominator = {
        "atom_count": ca["atom_count"],
        "by_chain": {chain: values["ca_count"] for chain, values in ca["by_chain"].items()},
        "complete_selected_keys": "not retained in the summary or reconstructed by this verifier",
    }
    water = {}
    for stage, key in (("START", "starting_model"), ("R4", "packaged_final_model")):
        water[stage] = _measurement(
            case["provenance"][key]["inventory"]["water_atom_count"],
            "written water atom records",
            "summarize_pdb_inventory",
            f"water atoms in the {stage} model; separate inventory, not the C-alpha denominator",
            {"normalizing_denominator": None, "reason": "absolute inventory count"},
            f"/case_study_1sar/provenance/{key}/inventory/water_atom_count",
        )
    return {
        "row_id": "1SAR-START-R4-coordinates-inventory",
        "case_id": "1SAR",
        "record_kind": "subject_level_retained_measurements",
        "comparison_kind": "historical actual input versus packaged Round-4 endpoint",
        "sources": {"assessment": CASE_SOURCE, "method": ASSESSMENT_METHOD},
        "baseline_artifact": models["START"],
        "endpoint_artifact": models["R4"],
        "readouts": {
            "raw_ca_rmsd": _measurement(ca["unsuperposed_rmsd_angstrom"], "angstrom", "unweighted raw RMSD; no superposition", population, denominator, base + "/unsuperposed_rmsd_angstrom"),
            "aligned_ca_rmsd": _measurement(ca["kabsch_superposed_ca_rmsd_angstrom"], "angstrom", "global Kabsch-superposed RMSD", population, denominator, base + "/kabsch_superposed_ca_rmsd_angstrom"),
            "water_inventory": water,
        },
        "producer": "retained assess_refinement.py coordinate/inventory summary",
        "method_source_scope": "current pdb_atoms/summarize_pdb_inventory/compare_pdb_pair/kabsch_rmsd semantics; not proof of historical executable bytes",
        "independent_evidence": "no second independent displacement or model-quality result established by this source join",
        "supportable_comparison": "descriptive displacement and written inventory change on the exact two retained models; not refinement benefit",
    }


def _historical_fit_row(repo_root: Path, case: dict, models: dict, r4_data: dict) -> dict:
    key = "r_factor_trajectory_across_retained_eval_and_logs"
    trajectory = case["change_relative_to_input"]["model_composition_and_experimental_fit_trajectory"][key]
    pointer = "/case_study_1sar/change_relative_to_input/model_composition_and_experimental_fit_trajectory/" + key
    stages = {}
    for stage, source_key in (
        ("START", "round0_starting_model_phenix"),
        ("R4", "round4_packaged_final_phenix"),
        ("R5", "round5_intermediate_phenix"),
        ("R6", "round6_intermediate_phenix"),
    ):
        source = trajectory[source_key]
        _same(source["archive_member"], models[stage]["member"], "fit-stage artifact")
        readouts = {}
        for metric, population in (("r_work", "historical evaluator work reflections"), ("r_free", "historical evaluator free reflections")):
            readouts[metric] = _measurement(
                source[metric], "fraction", "phenix.model_vs_data; historical reported evaluator value",
                population,
                {"count": None, "membership": "effective historical selection not retained here", "scaling_equivalence": "not established across stages"},
                f"{pointer}/{source_key}/{metric}",
            )
        stages[stage] = {
            "artifact": models[stage], "source_reference": source["source"], "readouts": readouts,
            "evaluator_evidence": _historical_evaluator_evidence(repo_root, stage, models[stage], source),
            "documented_data_artifact": r4_data if stage == "R4" else None,
            "data_evidence_limit": (
                "the retained R4 command names this archive member; effective runtime selection is not retained"
                if stage == "R4" else
                "no exact dataset is assigned to this stage by this source join"
            ),
        }
    command_lines = _pinned_bytes(repo_root, R4_COMMAND_SOURCE).decode("utf-8").splitlines()
    _same(command_lines.count(" ".join(R4_RECORDED_COMMAND)), 1, "historical R4 documented command")
    stages["R4"].update({
        "recorded_command": R4_RECORDED_COMMAND,
        "command_source": {**R4_COMMAND_SOURCE, "selector": "Commands: first phenix.model_vs_data command"},
        "command_evidence_status": "retained documented command; not an effective runtime argv receipt",
    })
    _same(trajectory["round7_log_reported_unarchived"]["archive_member"], None, "absent R7 coordinates")
    return {
        "row_id": "1SAR-historical-fit-trajectory",
        "case_id": "1SAR",
        "record_kind": "subject_level_producer_report_sequence",
        "comparison_kind": "historical START/R4/R5/R6 reports, not the December pilot",
        "source": CASE_SOURCE,
        "stages": stages,
        "R7": {"coordinate_artifact": None, "status": "reported log stage without retained coordinates; no coordinate point", "source_pointer": pointer + "/round7_log_reported_unarchived"},
        "R4_header_note": "PDB header 0.1563/0.2114 and retained evaluator 0.1564/0.2116 are distinct reported sources; do not substitute the header for the evaluator",
        "independent_evidence": "no independent matched-domain trajectory or producer/scaling equivalence established",
        "supportable_comparison": "trace the historical reported sequence and retained stage identities; no independently demonstrated refinement-benefit trend",
    }


def _collection_witness(values, pointer: str) -> dict:
    raw = json.dumps(values, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    return {
        "source_pointer": pointer,
        "count": len(values),
        "canonical_json_sha256": hashlib.sha256(raw).hexdigest(),
        "canonicalization": "UTF-8 JSON; sorted object keys; compact separators; array order preserved; finite numbers",
        "membership": "complete collection remains in pinned source; not inferred from count",
    }


def _population_row(repo_root: Path) -> dict:
    populations = _load_source(repo_root, POPULATION_SOURCE)
    comparison = _load_source(repo_root, POPULATION_COMPARISON)
    _pinned_bytes(repo_root, POPULATION_METHOD)
    parent = str(Path(POPULATION_SOURCE["path"]).parent)
    prepared_paths = {"standalone": "standalone/prepared.pdb", "phenix": "phenix-stock/prepared.pdb"}
    original = {"path": parent + "/original.pdb", "sha256": MODEL_MEMBERS["START"][1], "bytes": 118588}
    _pinned_bytes(repo_root, original)
    producers = {}
    for name in ("standalone", "phenix"):
        source = populations[name]
        _same(source["original_input"]["sha256"], original["sha256"], "native T05 original subject")
        prepared = {"path": parent + "/" + prepared_paths[name], **source["prepared_input"]}
        _pinned_bytes(repo_root, prepared)
        collections = {
            field: _collection_witness(source[field], f"/{name}/{field}")
            for field in ("prepared_source_keys", "prepared_target_keys", "denominator_keys", "prepared_hydrogen_keys", "serious_pairs", "raw_contact_rows")
        }
        _same(source["denominator_count"], collections["denominator_keys"]["count"], "native T05 denominator membership")
        _same(source["clash_pair_count"], collections["serious_pairs"]["count"], "native T05 serious-pair membership")
        _same(source["independent_oracle"], False, "native T05 independence")
        _same(source["scientific_comparison_admitted"], False, "native T05 admission")
        producers[name] = {
            "producer": source["producer"],
            "prepared_artifact": prepared,
            "collections": collections,
            "clash_pair_count": _measurement(source["clash_pair_count"], "serious native label pairs", source["contact_definition"], "the retained producer-specific serious-pair collection", {"normalizing_denominator": None, "reason": "absolute pair count"}, f"/{name}/clash_pair_count"),
            "clashscore": _measurement(source["clashscore"], "serious native label pairs per 1000 denominator atoms", source["contact_definition"], source["denominator_semantics"], {"count": source["denominator_count"], "membership_pointer": f"/{name}/denominator_keys"}, f"/{name}/clashscore"),
            "invocations": {"contact": f"/{name}/contact_invocation", "count": f"/{name}/count_invocation", "provenance": f"/{name}/provenance"},
            "record_sha256": source["record_sha256"],
        }
    return {
        "row_id": "1SAR-START-native-T05",
        "case_id": "1SAR",
        "record_kind": "same_original_subject_distinct_preparation_and_counting_routes",
        "comparison_kind": "START validation preparation; not a refinement trajectory",
        "sources": {"populations": POPULATION_SOURCE, "comparison": POPULATION_COMPARISON, "method": POPULATION_METHOD},
        "original_artifact": original,
        "producers": producers,
        "equal_dimensions": comparison["equal_dimensions"],
        "hydrogen_coordinates_equal": comparison["hydrogen_coordinates_equal"],
        "causal_decomposition_established": comparison["causal_decomposition_established"],
        "scientific_comparison_admitted": comparison["scientific_comparison_admitted"],
        "independent_evidence": "shared Probe lineage and differing preparation/selection/contact semantics; no independent oracle or isolated counting effect",
        "method_source_scope": "current build_native_population_record/_contact_rows/compare_native_population_materials semantics; no native replay or installed-binary attestation by this checker",
        "supportable_comparison": "inspect actual retained native populations and route-specific scores; equality of denominator keys does not establish matched preparation or causal score decomposition",
        "distribution_limit": "invocation/build/dictionary identities remain in source records; this matrix does not distribute every external tool or dictionary byte",
    }


def _control_fit(value, channel: str, pointer: str) -> dict:
    estimators = {
        "phenix": "PHENIX model_vs_data with source-selected FOBS/SIGFOBS and free flags",
        "gemmi": "Gemmi sfcalc --scale-to then gemmi_rfactor.compute(...,20), work-fitted 20-bin post-rescaling; not raw FC",
        "refmac": "historical REFMAC NCYC 0, deposited structural CIF/refined PDB and ISOT route",
        "refmac_isot": "REFMAC NCYC 0 with ISOT convention; deposited structural CIF and refined PDB routes",
        "refmac_anis": "REFMAC NCYC 0 with ANIS convention; deposited structural CIF and refined PDB routes",
    }
    measurement = _measurement(
        value,
        "fraction; state-minus-deposition R-free",
        estimators[channel],
        "effective free-reflection selection of this historical evaluator route",
        {"count": None, "complete_hkl_membership": "unavailable in selected summaries", "matched_scaling_or_free_domain": "not established across producers"},
        pointer,
    )
    measurement["upstream_scaling_qualification"] = (
        "work-only post-rescaling does not prove upstream global scaling was work-only; "
        "native compatibility and the reciprocal bin-domain convention remain unqualified"
        if channel == "gemmi"
        else "matched historical scaling and effective populations are not established here"
    )
    return measurement


def _recovery_row(case_id: str, round4: dict, enrollment: dict) -> dict:
    source = _unique(round4["rows"], "pdb_id", case_id)
    entry = _unique(enrollment["entries"], "pdb_id", case_id)
    pointer = f"/rows/{round4['rows'].index(source)}"
    states = {}
    for state in ("perturbed", "recovered"):
        item = source[state]
        numbers = item["numbers"]
        state_pointer = f"{pointer}/{state}"
        fit = {
            channel: _control_fit(numbers[f"d_{channel}"], channel, f"{state_pointer}/numbers/d_{channel}")
            for channel in ("phenix", "gemmi", "refmac")
        }
        states[state] = {
            "source_state": item["state"],
            "status": item["status"],
            "endpoint_artifact": {"sha256": None, "availability": CONTROL_ABSENCE},
            "fit": fit,
            "raw_all_shared_ca_rmsd": _measurement(
                item["shift_all_residue"], "angstrom", "raw unsuperposed C-alpha RMSD; unmasked_ca_shift third return",
                "all C-alpha keys shared by this state and deposited model",
                {"atom_count": None, "reason": "all-shared count not retained by source return; unmasked subset count is not a substitute"},
                f"{state_pointer}/shift_all_residue",
            ),
            "raw_unmasked_ca_rmsd": _measurement(
                numbers["shift_unmasked"], "angstrom", "raw unsuperposed C-alpha RMSD; unmasked_ca_shift first return",
                "shared C-alpha keys excluding the registered masked subset",
                {"atom_count": item["n_unmasked_pairs"], "complete_selected_keys": "not retained in this summary"},
                f"{state_pointer}/numbers/shift_unmasked",
            ),
            "historical_classification": {
                "flags": item["flags"], "conflicts": item["conflicts"],
                "fit_degraded": item["fit_degraded"], "verdict": item["verdict"],
                "units": "categorical historical C1 outcome; not a current QDS grade",
                "population": "this subject/state under the registered combined rule",
                "source_pointer": state_pointer,
            },
        }
    return {
        "row_id": f"{case_id}-Round4-recovery",
        "case_id": case_id,
        "record_kind": "subject_level_historical_recovery_control",
        "comparison_kind": "Round-4 perturbed and recovered states each versus deposition, not direct input-output R-free or a later perturbation",
        "sources": {"results": ROUND4_SOURCE, "enrollment": ENROLLMENT_SOURCE, "evaluator_methods": SCREEN_METHOD, "population_method": CONTROL_METHOD, "classification_method": RECOVERY_METHOD},
        "baseline_artifact": {"declared_hashes": entry["input_hashes"], "array_selection": entry["array_selection"], "evidence_status": "source-declared enrollment identities, not reopened raw input bytes", "availability": CONTROL_ABSENCE},
        "input_role_limit": "REFMAC baseline uses the source-declared structural CIF route, not the PDB hash alone; structural CIF is not a shared ligand-restraint dictionary",
        "states": states,
        "status": source["status"],
        "historical_recovery_success": source["recovery_success"],
        "historical_applied_fit_thresholds": round4["run"]["fit_thresholds"],
        "threshold_scope": "historical Round-4 ISOT criteria only; no new threshold or scientific admission",
        "method_source_scope": "current pinned source semantics, not proof of exact historical executable bytes",
        "independent_evidence": "multiple implementation summaries exist; absent exact raw populations prevent complete matched-estimator agreement qualification",
        "supportable_comparison": "describe retained state-relative deltas, displacement and historical combined-rule outcome; no new quality or causal benefit verdict",
    }


def _convention_row(round9: dict, enrollment: dict, criterion: dict) -> dict:
    source = _unique(round9["rows"], "pdb_id", "2VXN")
    entry = _unique(enrollment["entries"], "pdb_id", "2VXN")
    pointer = f"/rows/{round9['rows'].index(source)}"
    channels = {}
    for name, item, item_pointer in (
        ("phenix", source["paths"]["phenix"], pointer + "/paths/phenix"),
        ("gemmi", source["paths"]["gemmi"], pointer + "/paths/gemmi"),
        ("refmac_isot", source["refmac"]["isot"], pointer + "/refmac/isot"),
        ("refmac_anis", source["refmac"]["anis"], pointer + "/refmac/anis"),
    ):
        values = {}
        for field in ("pre", "post", "delta"):
            metric = _control_fit(item[field], name, f"{item_pointer}/{field}")
            if field != "delta":
                metric["units"] = "R-free fraction"
                metric["state"] = "deposition" if field == "pre" else "Round-9 null-refined state"
            values[field] = metric
        channels[name] = values
    return {
        "row_id": "2VXN-Round9-conventions",
        "case_id": "2VXN",
        "record_kind": "subject_level_historical_convention_comparison",
        "comparison_kind": "Round-9 null refinement within four separate evaluator conventions; not a recovery leg",
        "sources": {"results": ROUND9_SOURCE, "enrollment": ENROLLMENT_SOURCE, "screen_method": SCREEN_METHOD, "refmac_method": ROUND9_REFMAC_METHOD, "refmac_caller": ROUND9_REFMAC_CALLER},
        "method_source_scope": "pinned current refmac_conv and regen_null source semantics; not proof of exact historical executable bytes",
        "baseline_artifact": {"declared_hashes": source["input_hashes"], "array_selection": source["array_selection"], "evidence_status": "source-declared input identities, not reopened raw inputs", "availability": CONTROL_ABSENCE},
        "supplementary_enrollment_hashes": entry["input_hashes"],
        "input_role_limit": "enrollment includes the source-declared structural CIF for the REFMAC baseline route; the model/PDB hash alone does not bind that input, and structural CIF is not a ligand-restraint dictionary",
        "endpoint_artifact": {"sha256": None, "availability": CONTROL_ABSENCE},
        "status": source["status"],
        "refined_has_aniso": source["refined_has_aniso"],
        "channels": channels,
        "independent_evidence": "channel summaries expose convention sensitivity; complete matched HKL/free-set/scale evidence is unavailable here",
        "supportable_comparison": "report each within-channel pre/post/delta separately, including opposite ISOT/ANIS delta signs; do not average conventions or claim independent benefit",
        "criterion_limit": "the registry's directly summed matched-radii R-work envelope is not an R-free or bin-rescaled Gemmi criterion",
        "criterion_context": criterion,
    }


def _aggregate_row(figures: dict, round9: dict) -> dict:
    figure = _unique(figures["figures"], "id", "fig02")
    historical = figure["historical"]
    pdb_ids = historical["pdb_ids"]
    refmac_ids = historical["refmac_pdb_ids"]
    if len(set(pdb_ids)) != len(pdb_ids) or len(set(refmac_ids)) != len(refmac_ids):
        raise ValueError("aggregate structure membership is duplicated")
    if not set(refmac_ids) <= set(pdb_ids):
        raise ValueError("aggregate common structures are not a subset")
    for case_id in pdb_ids:
        source = _unique(round9["rows"], "pdb_id", case_id)
        for channel in ("phenix", "gemmi"):
            source["paths"][channel]["delta"]
        if case_id in refmac_ids:
            source["refmac"]["anis"]["delta"]
    _same(historical["n_groups"]["phenix_native"], len(pdb_ids), "aggregate PHENIX structure count")
    _same(historical["n_groups"]["gemmi_native"], len(pdb_ids), "aggregate Gemmi structure count")
    _same(historical["n_groups"]["refmac_anis_native"], len(refmac_ids), "aggregate REFMAC structure count")
    _same(historical["n_groups"]["common_subset"], len(refmac_ids), "aggregate common structure count")
    return {
        "row_id": "Round9-structure-aggregate",
        "case_id": "Round-9 enrolled cohort; not one protein or the four selected examples",
        "record_kind": "retained_structure_level_aggregation",
        "comparison_kind": "existing cohort distribution summaries of within-estimator state-minus-deposition R-free",
        "sources": {"figure_ledger": FIGURE_SOURCE, "subject_rows": ROUND9_SOURCE},
        "population": {"phenix_and_gemmi_pdb_ids": pdb_ids, "refmac_and_common_pdb_ids": refmac_ids, "n_groups": historical["n_groups"], "count_unit": "structures, not atoms, HKLs, trials or agent wins", "missing_refmac": sorted(set(pdb_ids) - set(refmac_ids))},
        "record_selectors": historical["record_selectors"],
        "retained_summaries": historical["derived_summaries"],
        "estimator": "retained distribution summaries: mean, median, quartiles and extrema; no new statistic calculated by this verifier",
        "units": "delta-R-free fraction for value statistics; n counts structures",
        "within_subject_denominators": "effective HKL/free populations remain unavailable in selected historical summaries",
        "independent_evidence": "structure membership joins do not establish matched native populations or independent scientific agreement",
        "supportable_comparison": "describe the retained 22-structure PHENIX/Gemmi and 21-structure REFMAC/common summaries separately; no four-case pooling or agent-success rate",
    }


def build_matrix(repo_root: Path) -> dict:
    """Derive eight declared groups from pinned records, without new measurements."""
    case = _load_source(repo_root, CASE_SOURCE)["case_study_1sar"]
    for reference in (ASSESSMENT_METHOD, SCREEN_METHOD, CONTROL_METHOD, RECOVERY_METHOD,
                      ROUND9_REFMAC_METHOD, ROUND9_REFMAC_CALLER):
        _pinned_bytes(repo_root, reference)
    criterion = _threshold_criterion(repo_root)
    models, r4_data = _archive_models_and_r4_data(repo_root, case)
    round4 = _load_source(repo_root, ROUND4_SOURCE)
    enrollment = _load_source(repo_root, ENROLLMENT_SOURCE)
    round9 = _load_source(repo_root, ROUND9_SOURCE)
    figures = _load_source(repo_root, FIGURE_SOURCE)
    rows = [
        _pilot_row(repo_root),
        _historical_coordinate_row(case, models),
        _historical_fit_row(repo_root, case, models, r4_data),
        _population_row(repo_root),
        _recovery_row("7R2H", round4, enrollment),
        _recovery_row("6Q01", round4, enrollment),
        _convention_row(round9, enrollment, criterion),
        _aggregate_row(figures, round9),
    ]
    # Callers may edit emitted data without changing the verifier's expectations.
    # This detaches every nested source/method/comparison dictionary, not just the
    # two scientific-promotion fields that exposed the original aliasing defect.
    return copy.deepcopy({
        "schema_version": "retained_case_evaluator_qualification_v1",
        "scope": FULL_SCOPE,
        "new_scientific_measurements": False,
        "rows": rows,
    })


def check_matrix(repo_root: Path, document: dict) -> dict:
    """Check exact declared rows, including their method and comparison limits."""
    try:
        _same([row["row_id"] for row in document["rows"]], ROW_IDS, "case row identities/order")
        pilot_document = {
            "schema_version": document["schema_version"],
            "scope": "Phase A: one retained 1SAR T03 population row; four-case expansion pending",
            "new_scientific_measurements": document["new_scientific_measurements"],
            "rows": [document["rows"][0]],
        }
        _check_pilot_document(repo_root, pilot_document)
        expected = build_matrix(repo_root)
        for actual, reference in zip(document["rows"][1:], expected["rows"][1:], strict=True):
            _same(actual, reference, f"{reference['row_id']} readout/method/population/comparison")
        _same(document, expected, "complete qualification matrix")
    except (KeyError, TypeError, zipfile.BadZipFile) as error:
        raise ValueError(f"incomplete qualification matrix or retained source: {error}") from error
    return {
        "status": "verified",
        "row_count": len(ROW_IDS),
        "verified_row_ids": ROW_IDS.copy(),
        "source_join_complete": True,
        "source_join_scope": "declared retained-source references and joins; not universal artifact availability",
        "all_case_artifacts_available": False,
        "prospective_qualification_complete": False,
        "scientific_admission": False,
        "native_execution_performed": False,
        "new_scientific_measurements": False,
        "mtz_audit_reexecuted": False,
        "retention_status": "not_preserved",
        "independent_oracle_established": False,
        "scope": "complete check of the declared matrix; scientific comparisons remain qualified or unavailable as stated per row",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, default=REPO_ROOT / MATRIX)
    parser.add_argument("--emit-matrix", action="store_true", help="derive the bounded matrix from pinned records and print JSON")
    args = parser.parse_args(argv)
    try:
        if args.emit_matrix:
            result = build_matrix(REPO_ROOT)
            check_matrix(REPO_ROOT, result)
        else:
            result = check_matrix(REPO_ROOT, _json(_regular_bytes(args.matrix)))
    except (OSError, UnicodeError, ValueError) as error:
        print(json.dumps({"status": "refused", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
