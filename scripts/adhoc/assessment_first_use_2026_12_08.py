#!/usr/bin/env python3
"""Create once, or verify without native tools, the dated first-use examples.

--create writes the new canonical bundle and refuses existing output. --verify
replays committed inputs and contract-4 source snapshots into archival
.yaml.source files in a fresh directory; it also retains one wrong-context
refusal. Neither mode downloads inputs.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
from enum import StrEnum
import errno
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from typing import BinaryIO

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import assess_pair  # noqa: E402
import check_referential_integrity as integrity  # noqa: E402
import check_qds_trust_invariant as trust  # noqa: E402
import qds_emit  # noqa: E402
import qds_emit_contract_v4 as contract4  # noqa: E402
from t17_nmr_ensemble import run_precision, render_yaml  # noqa: E402

EXAMPLE = REPO_ROOT / "data/examples/assessment_2026-12-08"
EVAL_ID = "EVAL_1d3z_firstuse_2026-12-08"
QDS_ID = "QDS_1d3z_firstuse_2026-12-08"
NMR_INPUT = REPO_ROOT / "data/pdb_mtz/1d3z.pdb"
NMR_SHA256 = "21099cb88231455fdfab4095dddfadcc85cc4213e105cf5f9cfff2ca21993378"
METRIC = "T17_nmr_ensemble_precision_rmsd"
TOOL = "biotite ensemble"


class ReplayRefusal(StrEnum):
    """Fixed verification messages safe to include in public CI logs."""

    PAIR = "own-input report does not reproduce from retained inputs/methods"
    NMR = "NMR measurement does not reproduce from the retained input/method"
    NMR_STRUCTURE = "NMR replay differs in observation structure"
    NMR_IDENTITY = "NMR replay differs in input identity"
    NMR_METHOD = "NMR replay differs in method identity"
    NMR_VERSION = "NMR replay differs in biotite_version"
    NMR_RESULT = "NMR replay differs in result structure"
    NMR_COUNTS = "NMR replay differs in result counts"
    NMR_SUMMARY = "NMR replay differs in rounded RMSF summaries"
    NMR_VECTOR = "NMR replay differs in rmsf_values type or length"
    NMR_VALUES = "NMR replay differs in rmsf_values entries"
    INPUT = "retained 1D3Z fixture differs from its source identity"
    CHANGED_INPUT = "retained 1D3Z fixture changed during measurement"
    QDS = "contract-4 QDS differs from its retained canonical bytes"
    PINS = "source/context/emitter/output replay pins do not match"
    WRONG_CONTEXT = "wrong-context negative unexpectedly emitted a QDS"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_yaml(path: Path, value: dict) -> None:
    path.write_text(yaml.safe_dump(value, sort_keys=False, allow_unicode=True), encoding="utf-8")


def synthetic_pdb(*, changed: bool) -> str:
    """Four noncollinear Cα atoms and oxygen-only waters; not a real protein."""
    rows = [("ATOM", "CA", "ALA", 1, (0., 0., 0.), "C"),
            ("ATOM", "CA", "GLY", 2, (3., 0., 0.), "C"),
            ("ATOM", "CA", "SER", 3, (0., 3., 0.), "C"),
            ("ATOM", "CA", "VAL", 4, (0., 0., 3.5 if changed else 3.), "C"),
            ("HETATM", "O", "HOH", 10, (8., 0., 0.), "O")]
    if changed:
        rows.append(("HETATM", "O", "HOH", 11, (9., 0., 0.), "O"))
    lines = ["REMARK Synthetic first-use coordinate arithmetic fixture; not a deposition."]
    for serial, (record, atom, residue, number, xyz, element) in enumerate(rows, 1):
        x, y, z = xyz
        lines.append(f"{record:<6}{serial:5d} {atom:^4} {residue:>3} A{number:4d}    "
                     f"{x:8.3f}{y:8.3f}{z:8.3f}{1.:6.2f}{20.:6.2f}          {element:>2}  ")
    return "\n".join(lines) + "\nEND\n"


def fixture_manifest(root: Path) -> dict:
    return {"schema_version": "1", "assessment_id": "synthetic-first-use-pair",
            "selection": assess_pair.SELECTION,
            **{role: {"path": f"{role}.pdb", "sha256": sha(root / f"{role}.pdb"),
                      "subject_ref": f"pdb:sha256:{sha(root / f'{role}.pdb')}"}
               for role in ("start", "final")},
            "datasets": [], "supplied_evidence": [], "reported_claims": []}


def nmr_observation() -> dict:
    import biotite

    if sha(NMR_INPUT) != NMR_SHA256:
        raise ValueError(ReplayRefusal.INPUT)
    result = run_precision(NMR_INPUT)
    if sha(NMR_INPUT) != NMR_SHA256:
        raise ValueError(ReplayRefusal.CHANGED_INPUT)
    return {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "input_path": NMR_INPUT.relative_to(REPO_ROOT).as_posix(),
            "input_sha256": NMR_SHA256, "subject_ref": f"pdb:sha256:{NMR_SHA256}",
            "method": "scripts/t17_nmr_ensemble.py::run_precision",
            "method_sha256": sha(REPO_ROOT / "scripts/t17_nmr_ensemble.py"),
            "biotite_version": biotite.__version__, "result": result}


def source_document(observation: dict) -> dict:
    """Build the complete source owner with exact relevant registry snapshots."""
    def registry(name: str, field: str) -> list:
        return yaml.safe_load((REPO_ROOT / "ref" / name).read_text(encoding="utf-8"))[field]

    recommendations = [row for row in registry("tool_recommendations.yaml", "tool_recommendations")
                       if row.get("metric_definition_ref") == METRIC]
    assumptions = [row for row in registry("tool_assumptions.yaml", "assumptions")
                   if row.get("tool_ref") == TOOL]
    tool_ids = {TOOL} | {row["tool_ref"] for row in recommendations}
    tools = [row for row in registry("catalog.yaml", "tools") if row["id"] in tool_ids]
    measurement = yaml.safe_load(render_yaml(observation["result"], EVAL_ID, NMR_INPUT))[0]
    ensemble_id = EVAL_ID + "_ordered_core_ca"
    measurement.update(subject_ref=observation["subject_ref"], scope_selector=ensemble_id,
                       evidence_refs=[(EXAMPLE / "nmr-precision.json").relative_to(REPO_ROOT).as_posix(),
                                      observation["input_path"], "scripts/t17_nmr_ensemble.py"])
    measurement["notes"] += (
        " This is ensemble dispersion, not structural accuracy or refinement improvement. "
        f"Input SHA-256={NMR_SHA256}; method SHA-256={observation['method_sha256']}; "
        f"Biotite={observation['biotite_version']}; measurement timestamp={observation['generated_at']}."
    )
    ensemble = {"id": ensemble_id, "structure_ref": "1d3z",
                "subject_ref": observation["subject_ref"],
                "ensemble_label": "Retained deposited models; ordered-core Cα selection",
                "model_count": observation["result"]["n_models"], "tool_ref": TOOL,
                "ensemble_precision_rmsd": copy.deepcopy(measurement["oracle_measure"]),
                "notes": f"Source measurement {measurement['id']}. {measurement['notes']}"}
    headline = ("Informational 1D3Z ensemble precision from retained deposited coordinates. "
                "No restraint validation, experimental-fit measurement, cross-tool agreement, "
                "accuracy estimate, or refinement-improvement verdict is supplied.")
    context = {"id": QDS_ID + "_context", "qds_ref": QDS_ID,
               "owner_evaluation_run_ref": EVAL_ID, "snapshot_owner_evaluation_run_ref": EVAL_ID,
               "structure_ref": "1d3z", "subject_ref": observation["subject_ref"],
               "source_evaluation_run_refs": [EVAL_ID],
               "issued_at": observation["generated_at"], "coverage_scope": "partial",
               "scope_notes": "One informational T17 ordered-core mean Cα RMSF measurement only.",
               "identity_description": "Deposited 1D3Z ubiquitin NMR ensemble; exact retained PDB bytes.",
               "headline_verdict": headline}
    return {"structures": [{"id": "1d3z", "method": "nmr", "description": context["identity_description"]}],
            "tools": tools, "tool_recommendations": recommendations, "assumptions": assumptions,
            "evaluation_runs": [{"id": EVAL_ID, "eval_filename_stem": EVAL_ID, "structure_ref": "1d3z",
                                 "run_date": "2026-12-08", "catalog_tasks_applied": ["T17"],
                                 "measurements": [measurement], "nmr_ensemble_qualities": [ensemble],
                                 "headline_verdict": headline}],
            "qds_emission_contexts": [context]}


def replay_pin(document: dict, qds: dict) -> dict:
    projection = contract4.prepare_projection([document], QDS_ID, "1d3z")
    pin = {"id": QDS_ID + "_pin", "qds_ref": QDS_ID,
           "source_evaluation_run_refs": [EVAL_ID], "qds_emission_context_ref": QDS_ID + "_context",
           "emitter_contract_version": "4",
           "canonical_qds_sha256": hashlib.sha256(trust._canonical_qds_text(qds).encode("utf-8")).hexdigest(),
           "emitter_source_sha256": sha(Path(contract4.__file__))}
    for field, collection, rows in (
        ("source_tools_sha256", "tools", projection["tools"]),
        ("source_structures_sha256", "structures", projection["structures"]),
        ("source_tool_recommendations_sha256", "tool_recommendations", projection["tool_recommendations"]),
        ("source_tool_assumptions_sha256", "assumptions", projection["assumptions"]),
        ("source_qds_emission_context_sha256", "qds_emission_contexts", [projection["context"]]),
        ("source_evaluation_runs_sha256", "evaluation_runs", projection["raw_runs"]),
    ):
        pin[field] = trust._snapshot_digest(collection, rows)
    return pin


def create() -> None:
    # The dated carrier is a fresh measurement, never a backdated replay.
    if dt.datetime.now(dt.timezone.utc).date().isoformat() != "2026-12-08":
        raise ValueError("create is restricted to the dated example's actual UTC observation date")
    EXAMPLE.mkdir(parents=True, exist_ok=False)
    for role in ("start", "final"):
        (EXAMPLE / f"{role}.pdb").write_text(synthetic_pdb(changed=role == "final"), encoding="ascii")
    write_json(EXAMPLE / "pair-manifest.json", fixture_manifest(EXAMPLE))
    write_json(EXAMPLE / "pair-assessment.json", assess_pair.assess_manifest(EXAMPLE / "pair-manifest.json"))
    observation = nmr_observation()
    write_json(EXAMPLE / "nmr-precision.json", observation)
    document = source_document(observation)
    source = EXAMPLE / f"{EVAL_ID}.yaml"
    write_yaml(source, document)
    qds = qds_emit.emit_qds([source], qds_id=QDS_ID, structure_id="1d3z")
    document["qds_replay_pins"] = [replay_pin(document, qds)]
    write_yaml(source, document)
    (EXAMPLE / f"{QDS_ID}.yaml").write_text(trust._canonical_qds_text(qds), encoding="utf-8")


def without_timestamp(value: dict) -> dict:
    # The comparators only read nested data.
    result = copy.copy(value)
    result.pop("generated_at", None)
    return result


def _reject_json_constant(_token: str) -> None:
    # The standard decoder otherwise accepts bare NaN and infinities.
    raise ValueError(ReplayRefusal.NMR_STRUCTURE)


def _read_nmr_observation() -> dict:
    try:
        text = (EXAMPLE / "nmr-precision.json").read_text(encoding="utf-8")
        saved = json.loads(text, parse_constant=_reject_json_constant)
    except (ValueError, RecursionError):
        # Decoder messages can include input bytes. Keep OS errors separately classifiable.
        raise ValueError(ReplayRefusal.NMR_STRUCTURE) from None
    if not isinstance(saved, dict):
        raise ValueError(ReplayRefusal.NMR_STRUCTURE)
    return saved


def _same_json_type(left: object, right: object) -> bool:
    """JSON numbers include integers and floats. Booleans form a separate type."""
    return type(left) is type(right) or (type(left) in (int, float) and type(right) in (int, float))


def _same_nmr_value(left: object, right: object) -> bool:
    """Compare numbers exactly and handle nested inputs without consuming the call stack."""
    pending = [(left, right)]
    while pending:
        a, b = pending.pop()
        if not _same_json_type(a, b):
            return False
        if isinstance(a, dict) and isinstance(b, dict):
            if a.keys() != b.keys():
                return False
            pending.extend((value, b[key]) for key, value in a.items())
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                return False
            pending.extend(zip(a, b))
        elif a != b:
            return False
    return True


def _check_nmr_replay(observation: dict, saved: dict) -> None:
    """Keep exact equality authoritative. Report only the first known mismatch category."""
    if not isinstance(observation, dict) or not isinstance(saved, dict):
        raise ValueError(ReplayRefusal.NMR_STRUCTURE)
    actual = without_timestamp(observation)
    expected = without_timestamp(saved)
    if _same_nmr_value(actual, expected):
        return

    if actual.keys() != expected.keys():
        raise ValueError(ReplayRefusal.NMR_STRUCTURE)
    for fields, reason in (
        (("input_path", "input_sha256", "subject_ref"), ReplayRefusal.NMR_IDENTITY),
        (("method", "method_sha256"), ReplayRefusal.NMR_METHOD),
        (("biotite_version",), ReplayRefusal.NMR_VERSION),
    ):
        if any(not _same_nmr_value(actual.get(key), expected.get(key)) for key in fields):
            raise ValueError(reason)

    result, retained = actual.get("result"), expected.get("result")
    if _same_nmr_value(result, retained):
        raise ValueError(ReplayRefusal.NMR)
    if not _same_json_type(result, retained):
        raise ValueError(ReplayRefusal.NMR_RESULT)
    if not isinstance(result, dict) or not isinstance(retained, dict):
        raise ValueError(ReplayRefusal.NMR)
    if result.keys() != retained.keys():
        raise ValueError(ReplayRefusal.NMR_RESULT)
    if any(not _same_nmr_value(result.get(key), retained.get(key)) for key in ("n_models", "n_ca", "n_core")):
        raise ValueError(ReplayRefusal.NMR_COUNTS)
    summaries = ("core_rmsf", "whole_chain_rmsf", "min_rmsf", "max_rmsf")
    if any(not _same_nmr_value(result.get(key), retained.get(key)) for key in summaries):
        raise ValueError(ReplayRefusal.NMR_SUMMARY)
    values, reference = result.get("rmsf_values"), retained.get("rmsf_values")
    if not _same_nmr_value(values, reference):
        if not _same_json_type(values, reference):
            raise ValueError(ReplayRefusal.NMR_VECTOR)
        if isinstance(values, list) and isinstance(reference, list):
            if len(values) != len(reference):
                raise ValueError(ReplayRefusal.NMR_VECTOR)
            raise ValueError(ReplayRefusal.NMR_VALUES)
    # A future field outside the known groups must still fail without revealing its name.
    raise ValueError(ReplayRefusal.NMR)


def verify(output: Path) -> dict:
    """Replay sources without replacing them; persist the negative as well."""
    output.mkdir(parents=True, exist_ok=False)
    pair = assess_pair.assess_manifest(EXAMPLE / "pair-manifest.json")
    saved_pair = json.loads((EXAMPLE / "pair-assessment.json").read_text())
    if without_timestamp(pair) != without_timestamp(saved_pair):
        raise ValueError(ReplayRefusal.PAIR)
    write_json(output / "pair-assessment.json", pair)
    observation = nmr_observation()
    saved_observation = _read_nmr_observation()
    _check_nmr_replay(observation, saved_observation)
    write_json(output / "nmr-precision.json", observation)
    source = EXAMPLE / f"{EVAL_ID}.yaml"
    document = yaml.safe_load(source.read_text(encoding="utf-8"))
    qds = qds_emit.emit_qds([source], qds_id=QDS_ID, structure_id="1d3z",
                           emitter_contract_version="4", require_pinned_tool_snapshot=True)
    canonical = trust._canonical_qds_text(qds)
    if canonical != (EXAMPLE / f"{QDS_ID}.yaml").read_text(encoding="utf-8"):
        raise ValueError(ReplayRefusal.QDS)
    if document["qds_replay_pins"] != [replay_pin(document, qds)]:
        raise ValueError(ReplayRefusal.PINS)
    replay_archive = output / f"{QDS_ID}.yaml.source"
    replay_archive.write_text(canonical, encoding="utf-8")
    wrong = copy.deepcopy(document)
    wrong["qds_emission_contexts"][0]["subject_ref"] = "pdb:sha256:" + "0" * 64
    wrong.pop("qds_replay_pins")
    wrong_dir = output / "wrong-context"
    wrong_dir.mkdir()
    wrong_source = wrong_dir / f"{source.name}.source"
    write_yaml(wrong_source, wrong)
    try:
        qds_emit.emit_qds([wrong_source], qds_id=QDS_ID, structure_id="1d3z")
    except qds_emit.QdsCompletenessError as exc:
        if "no active evidence remains for the requested subject" not in str(exc):
            raise
        refusal = {"status": "refused", "reason": str(exc),
                   "source_archive": wrong_source.name, "source_archive_sha256": sha(wrong_source),
                   "mutation": "Context requests a different model; measured subject and retained input remain unchanged."}
        write_json(wrong_dir / "refusal.json", refusal)
    else:
        raise ValueError(ReplayRefusal.WRONG_CONTEXT)
    receipt = {"status": "verified", "example": EXAMPLE.relative_to(REPO_ROOT).as_posix(),
               "emitter_contract_version": qds["emitter_contract_version"],
               "subject_ref": qds["subject_ref"], "source_evaluation_run_refs": qds["derived_from_evaluation_run_refs"],
               "canonical_qds_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
               "replay_qds_archive": replay_archive.name,
               "wrong_context_archive": wrong_source.relative_to(output).as_posix(),
               "wrong_context_archive_sha256": sha(wrong_source),
               "pair_manifest_sha256": pair["manifest_sha256"], "wrong_context_status": "refused"}
    write_json(output / "receipt.json", receipt)
    return receipt


def _failure_cause(stderr: BinaryIO) -> str:
    """Classify a bounded tail of the original stderr handle without copying free text."""
    limit = 4096
    try:
        size = stderr.seek(0, os.SEEK_END)
        if not size:
            return "empty stderr"
        stderr.seek(max(0, size - limit))
        data = stderr.read(limit)
    except OSError:
        return "stderr unavailable"
    if size > limit:
        data = data.partition(b"\n")[2]  # Discard the potentially partial first line.
    line = data.rstrip().rpartition(b"\n")[2].decode("utf-8", errors="replace")
    kind, _, detail = line.partition(": ")
    # T17 reports a dependency import failure via SystemExit, without a traceback.
    if kind == "t17_nmr_ensemble" and detail == "biotite not importable — install it (`pip install biotite`).":
        return "Biotite dependency import failed"
    if kind == "first-use example refused":
        for refusal in ReplayRefusal:
            if detail == refusal:
                return refusal.value
    if kind in {"first-use example refused", "T05 diagnostic refused", "OSError",
                "FileNotFoundError", "FileExistsError", "PermissionError", "NotADirectoryError"}:
        for number, name in errno.errorcode.items():
            if detail.startswith(f"[Errno {number}] "):
                return name
        return kind
    if kind in {"ModuleNotFoundError", "ImportError", "ValueError", "KeyError", "TypeError",
                "RuntimeError", "MemoryError", "AssertionError"}:
        return kind
    return "unrecognized stderr"


_HASWELL_FLAGS = frozenset({"avx", "avx2", "fma", "bmi1", "bmi2", "sse4_2"})


def _common_cpu_flags() -> set[str]:
    """Return only features confirmed for every Linux x86-64 processor."""
    if sys.platform != "linux" or platform.machine() != "x86_64":
        return set()
    try:
        cpuinfo = Path("/proc/cpuinfo").read_text(encoding="ascii")
    except (OSError, UnicodeError):
        return set()
    # Require support on every listed processor. No inference from model names.
    features = []
    processors = [block for block in cpuinfo.split("\n\n") if block.strip()]
    if not processors:
        return set()
    for block in processors:
        flags = [line.partition(":")[2].split() for line in block.splitlines()
                 if line.partition(":")[0].strip() == "flags"]
        if len(flags) != 1:
            return set()
        features.append(set(flags[0]))
    return set.intersection(*features)


def _replay_core() -> str | None:
    """Select the verified #2063 kernel only on compatible Linux x86-64 hosts."""
    return "Haswell" if _HASWELL_FLAGS.issubset(_common_cpu_flags()) else None


def canary(output: Path) -> dict:
    """Exercise the documented CLI paths in the current installed environment."""
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    unavailable = output / "native-tools-not-installed"
    environment = dict(os.environ)
    # Interpreter shutdown traces can displace the refusal from the bounded stderr tail.
    for setting in ("PYTHONVERBOSE", "PYTHONMALLOCSTATS"):
        environment.pop(setting, None)
    environment.update(UV_OFFLINE="1", PATH=str(unavailable), PYTHONNOUSERSITE="1",
                       PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    native_keys = ("PROTSTRUCT_PHENIX_BIN", "PROTSTRUCT_CCP4_SETUP", "PROTSTRUCT_TMALIGN",
                   "PROTSTRUCT_DSSP", "PROTSTRUCT_GEMMI", "PROTSTRUCT_PROBE",
                   "PROTSTRUCT_REDUCE", "PROTSTRUCT_REDUCE_HET_DICT")
    environment.update({key: str(unavailable / key) for key in native_keys})
    control = (REPO_ROOT / "data/coscientists/openscientist/"
               "retained_1sar_t05_population_2026_12_06_phantom_control01")
    commands = [
        ("retained-assessment", [sys.executable, "scripts/assess_refinement.py",
                                 "--output-json", str(output / "retained-assessment.json")]),
        ("t05-control-replay", [sys.executable, "scripts/onesar_t05_diagnostic.py",
                                "--replay", str(control)]),
        ("contract4", [sys.executable, "scripts/adhoc/assessment_first_use_2026_12_08.py",
                       "--verify", "--output-dir", str(output / "contract4")]),
    ]
    receipt = {"status": "running", "executed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
               "python": sys.executable, "offline": True,
               "native_configuration": {key: environment[key] for key in ("PATH", *native_keys)},
               "commands": []}
    receipt_path = output / "canary-receipt.json"
    try:
        for name, argv in commands:
            stdout_path = output / f"{name}.stdout.json"
            stderr_path = output / f"{name}.stderr.txt"
            with stdout_path.open("wb") as stdout, stderr_path.open("w+b") as stderr:
                child_env = environment
                if name == "contract4":
                    # The numerical library reads this setting at import. Keep it
                    # local to the exact replay, including when the parent differs.
                    core = _replay_core()
                    if core is not None:
                        child_env = {**environment, "OPENBLAS_CORETYPE": core}
                        receipt["replay_openblas_core_requested"] = core
                result = subprocess.run(argv, cwd=REPO_ROOT, env=child_env,
                                        stdout=stdout, stderr=stderr, check=False)
                cause = _failure_cause(stderr) if result.returncode else None
            receipt["commands"].append({"name": name, "argv": argv, "returncode": result.returncode,
                                         "stdout": stdout_path.name, "stderr": stderr_path.name})
            if result.returncode:
                raise ValueError(f"canary {name} failed (returncode={result.returncode}, "
                                 f"cause={cause}). Local stderr: {stderr_path.name}")
            write_json(receipt_path, receipt)
        retained = json.loads((output / "retained-assessment.json").read_text())
        case = retained["case_study_1sar"]
        if (retained["generated_at"] != "2026-10-18"
                or case["assessment_verdict_status"] != "informational"
                or case["pass_criterion_bindings"] != []
                or not all(case[name] for name in ("implementation_agreement", "final_model_quality_support",
                                                   "change_relative_to_input", "missing_conflicting_and_inapplicable_evidence"))
                or len(retained["control_cohorts_evaluation"]["cohorts"]) != 5):
            raise ValueError("retained assessment has missing or inconsistent informational content")
        provenance = case["provenance"]
        for key, suffix in (("starting_model", "#data/1sar.pdb"),
                            ("packaged_final_model", "#data/1sar_final.pdb")):
            if not provenance[key]["subject_ref"].endswith(suffix) or len(provenance[key]["sha256"]) != 64:
                raise ValueError("retained assessment changed model identities")
        replay = json.loads((output / "t05-control-replay.stdout.json").read_text())
        if (replay["complete"] is not True or replay["status"] != "retained_instrumented_diagnostic_replayed"
                or replay["subject"] != "owned_three_oxygen_water_control"
                or replay["artifacts_verified"] != 147 or not replay["populations"]["owned_control"]):
            raise ValueError("control replay lacks the actual 147-artifact receipt")
        holds = replay["scientific_holds"]
        if (any(holds[key] is not False for key in ("development_frozen", "execution_authorized",
                                                  "frozen_result_free", "held_out_enrolled", "outcomes_included"))
                or holds["actual_outcomes"] != [] or holds["pass_criterion_bindings"] != []
                or holds["selected_identifier"] is not None or holds["refmac_followup"] != "held"):
            raise ValueError("diagnostic replay changed a scientific hold")
        parent_path = control / "parent-start/manifest.json"
        parent = json.loads(parent_path.read_text())
        parent_sha = sha(parent_path)
        if (parent_sha != "ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979"
                or parent["subject"] != "archived_1sar_START" or len(parent["artifacts"]) != 106):
            raise ValueError("portable START parent identity differs from the documented source")
        replay_archive = output / "contract4" / f"{QDS_ID}.yaml.source"
        qds = yaml.safe_load(replay_archive.read_text())["quality_data_sheets"][0]
        scalar = qds["nmr_validation_summary"]["nmr_ensemble_precision_rmsd"]
        observation = _read_nmr_observation()
        if (qds["emitter_contract_version"] != "4" or qds["subject_ref"] != f"pdb:sha256:{NMR_SHA256}"
                or scalar["pass_status"] != "informational" or not scalar["source_measurement_ref"]
                or scalar["value_numeric"] != observation["result"]["core_rmsf"]
                or not qds["issued_at"].startswith("2026-12-08T")):
            raise ValueError("current EVAL-to-QDS replay lost its measured value or source context")
        refusal = json.loads((output / "contract4/wrong-context/refusal.json").read_text())
        wrong_archive = output / "contract4/wrong-context" / f"{EVAL_ID}.yaml.source"
        wrong = yaml.safe_load(wrong_archive.read_text())
        if (refusal["status"] != "refused"
                or "no active evidence remains for the requested subject" not in refusal["reason"]
                or refusal["source_archive"] != wrong_archive.name
                or refusal["source_archive_sha256"] != sha(wrong_archive)
                or wrong["qds_emission_contexts"][0]["subject_ref"] != "pdb:sha256:" + "0" * 64
                or wrong["evaluation_runs"][0]["measurements"][0]["subject_ref"] != f"pdb:sha256:{NMR_SHA256}"):
            raise ValueError("wrong-context refusal receipt is incomplete")
        replay_receipt = json.loads((output / "contract4/receipt.json").read_text())
        if (replay_receipt["replay_qds_archive"] != replay_archive.name
                or replay_receipt["canonical_qds_sha256"] != sha(replay_archive)
                or replay_receipt["wrong_context_archive"] != wrong_archive.relative_to(output / "contract4").as_posix()
                or replay_receipt["wrong_context_archive_sha256"] != sha(wrong_archive)):
            raise ValueError("replay receipt does not bind the persisted archives")
        carrier_violations = integrity.check_repository_record_carriers(output)
        if carrier_violations:
            raise ValueError("canary output contains noncanonical record carriers: " + "; ".join(carrier_violations))
        receipt.update(status="verified", retained_study_date=retained["generated_at"],
                       t05_artifacts_verified=147, parent_start_artifacts_verified=106,
                       parent_start_manifest_sha256=parent_sha, emitter_contract_version="4",
                       nmr_subject_ref=qds["subject_ref"], wrong_context_status="refused",
                       canonical_carrier_check={"status": "passed", "scope": ".", "violations": []})
    except (OSError, ValueError, KeyError, TypeError) as exc:
        receipt.update(status="failed", reason=str(exc))
        try:
            write_json(receipt_path, receipt)
        except OSError as write_error:
            # A failed child already has a sanitized summary. Keep it if saving the receipt also fails.
            if not receipt["commands"] or not receipt["commands"][-1]["returncode"]:
                raise
            code = errno.errorcode.get(write_error.errno, "OSError")
            raise ValueError(f"{exc}. Could not save {receipt_path.name} ({code}).") from None
        raise
    write_json(receipt_path, receipt)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create", action="store_true")
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--canary", action="store_true")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    if args.create and args.output_dir is not None:
        parser.error("--create uses the canonical new example directory")
    if (args.verify or args.canary) and args.output_dir is None:
        parser.error("--verify/--canary requires a fresh --output-dir")
    try:
        if args.create:
            create()
            print(EXAMPLE)
        elif args.verify:
            print(json.dumps(verify(args.output_dir), indent=2))
        else:
            print(json.dumps(canary(args.output_dir), indent=2))
    except (OSError, ValueError, qds_emit.QdsCompletenessError) as exc:
        print(f"first-use example refused: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
