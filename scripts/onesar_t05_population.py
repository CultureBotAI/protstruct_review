"""Offline, prospective 1SAR clashscore population evidence (#1006).

This module reads supplied bytes; it neither runs a tool nor infers its selected
population.  It preserves the legacy standalone numerator/denominator definition
and the separately named PHENIX non-fast, non-condensed raw-contact definition.
An optional retained selection report is checked for internal consistency and
coordinate identity, including source-key inclusion in the target population.
Its presence is NOT proof that a native process emitted a
complete selection, that preparation ran, or that two algorithms are equivalent.
Count-only Probe output cannot replace selected keys.  Every returned record
keeps scientific admission false, including complete owned synthetic fixtures.

See ref/research/1sar_t05_population_amendment_2026-12-05.md for source anchors and
the intentionally narrower boundary than a native execution adapter.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import struct
from typing import Any


LEGACY = "standalone_legacy_ec"
PHENIX = "phenix_clashscore_raw_nonfast"
SCHEMA = "onesar_t05_population_evidence_v1"
LEDGER_SCHEMA = "onesar_t05_retained_selection_report_v1"
ARTIFACT_ROLES = frozenset({
    "producer_source", "probe_source", "probe_executable",
    "preparation_executable", "preparation_dictionary",
})
CONTACT_RULES = {
    LEGACY: "unordered bo/wo pairs; field5 min_gap <= -0.4; no H-bond subtraction",
    PHENIX: (
        "adjacent identical directed atom labels grouped; first type and minimum "
        "field6 gap retained; unordered bo pairs at gap <= -0.4 minus hb pairs"
    ),
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _identity(data: bytes) -> dict[str, Any]:
    _require(type(data) is bytes, "Evidence material must be bytes")
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode()).hexdigest()


def _argv(value: Any, name: str) -> list[str]:
    _require(type(value) is list and bool(value), f"{name} must be a nonempty argv list")
    _require(all(type(s) is str and s and "\0" not in s for s in value),
             f"{name} contains an invalid argument")
    return list(value)


def _atoms(data: bytes) -> list[dict[str, Any]]:
    """A bounded PDB inventory, retaining 7-key identities and literal records.

    A sole explicit MODEL is supported, with four literal ASCII spaces in its
    reserved columns and a positive signed decimal id. Residue fields allow
    leading ASCII spaces, an optional minus sign and decimal digits, with no
    trailing spaces. XYZ/occupancy/B use signed fixed-decimal tokens with at least
    one digit and at most one decimal point. MODEL and real tokens permit only
    ASCII-space padding; exponents, underscores and malformed tokens are refused.
    A literal-space chain requires four literal SEGID spaces; named chains may
    retain a SEGID.
    Ambiguous keys, hybrid-36 residue ids, two-character chains, inferred elements
    and multiple models are refused.
    Native water classification and phantom atoms are not reconstructed here.
    """
    _identity(data)
    lines = data.decode("ascii").splitlines()
    models = [i for i, line in enumerate(lines) if line[:6] == "MODEL "]
    ends = [i for i, line in enumerate(lines) if line[:6] == "ENDMDL"]
    _require(len(models) <= 1 and len(ends) == len(models), "Unsupported MODEL boundaries")
    if models:
        _require(models[0] < ends[0], "Invalid MODEL order")
        _require(lines[models[0]][6:10] == "    ", "Unsupported MODEL reserved padding")
        model_token = lines[models[0]][10:14].strip(" ")
        _require(bool(re.fullmatch(r"[+-]?[0-9]+", model_token)),
                 "Unsupported MODEL integer syntax")
        model = int(model_token)
        _require(model > 0, "MODEL identity must be positive")
    else:
        model = 1
    seen: set[tuple] = set()
    atoms = []
    for number, line in enumerate(lines):
        if line[:6] not in ("ATOM  ", "HETATM"):
            continue
        _require(not models or models[0] < number < ends[0], "Atom outside sole MODEL")
        _require(len(line) >= 78 and line[20] == " ", "Unsupported PDB atom layout")
        _require(line[21] != " " or line[72:76] == "    ",
                 "Blank-chain PDB atoms with nonblank SEGID are unsupported")
        _require(bool(re.fullmatch(r"[A-Z]{1,2}", line[76:78].strip())),
                 "Explicit uppercase element required")
        _require(bool(line[12:16].strip()) and bool(line[17:20].strip()),
                 "Missing atom/residue identity")
        residue_token = line[22:26]
        _require(bool(re.fullmatch(r" *-?[0-9]+", residue_token)),
                 "Unsupported residue integer syntax")
        key = (model, line[21].strip(), int(residue_token), line[26].strip(),
               line[17:20].strip(), line[12:16].strip(), line[16].strip())
        _require(key not in seen, "Duplicate or ambiguous atom key")
        seen.add(key)
        tokens = [line[a:b].strip(" ") for a, b in
                  ((30, 38), (38, 46), (46, 54), (54, 60), (60, 66))]
        _require(all(re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", token)
                     for token in tokens),
                 "Unsupported PDB numeric syntax: signed fixed-decimal values required")
        numbers = [float(token) for token in tokens]
        _require(all(math.isfinite(x) for x in numbers), "Nonfinite PDB values")
        _require(numbers[3] >= 0, "Negative occupancy is unsupported")
        atoms.append({
            "key": list(key), "record_type": line[:6].strip(),
            "element": line[76:78].strip(), "xyz": numbers[:3],
            "occupancy": numbers[3], "b": numbers[4],
            "legacy_hoh": line[17:20] == "HOH",
            # Probe writeRaw's ordinary two-column chain form, not its segid mode.
            "probe_label": line[20:22] + line[22:27] + line[17:20]
                           + " " + line[12:16] + line[16],
        })
    _require(bool(atoms), "No PDB atom records")
    labels = [a["probe_label"] for a in atoms]
    _require(len(labels) == len(set(labels)), "Ambiguous Probe atom label")
    return atoms


def source_occupancy_partition(pdb_bytes: bytes, percent: int) -> dict[str, Any]:
    """Predict only the source-defined ``ogtN`` occupancy condition, not native membership.

    The inspected Probe stores occupancy as C float (binary32), then promotes it
    for comparison with the double expression ``N / 100.0``. Decimal 0.33 thus
    passes ogt33; exactly representable 0.50 still fails ogt50's strict comparison.
    This prediction accepts only the bounded fixed-decimal PDB grammar above;
    it does not reproduce the vendor parser's permissive prefix handling.
    No water, altloc interaction, phantom-H, bonding or contact filter is implied.
    This prediction must never be substituted for a retained native selection.
    """
    _require(type(percent) is int and 0 <= percent <= 100, "Invalid occupancy percent")
    atoms = _atoms(pdb_bytes)
    try:
        occupancies = [struct.unpack("!f", struct.pack("!f", a["occupancy"]))[0] for a in atoms]
    except OverflowError as exc:
        raise ValueError("Occupancy cannot be represented by the inspected binary32 storage") from exc
    _require(all(math.isfinite(value) for value in occupancies), "Nonfinite binary32 occupancy")
    return {
        "status": "source_prediction_only_not_native_membership",
        "arithmetic": "binary32 occupancy promoted for comparison with binary64 integer/100.0",
        "input": _identity(pdb_bytes), "selector": f"ogt{percent}",
        "passing_keys": [a["key"] for a, occ in zip(atoms, occupancies) if occ > percent / 100],
        "excluded_keys": [a["key"] for a, occ in zip(atoms, occupancies) if occ <= percent / 100],
    }


def _contact_rows(raw: bytes, atoms: list[dict]) -> list[dict]:
    labels = {a["probe_label"]: a["key"] for a in atoms}
    rows = []
    for line in raw.decode("ascii").splitlines():
        if not line.strip():
            continue
        fields = line.split(":")
        _require(len(fields) == 19 and fields[2] in {"wc", "cc", "wh", "so", "bo", "wo", "hb"},
                 "Unsupported raw Probe contact grammar")
        _require(fields[1] == "1->2" and fields[3] in labels and fields[4] in labels,
                 "Contact has foreign, ambiguous or unsupported atom labels")
        _require(bool(fields[12].strip()) and bool(fields[13].strip()),
                 "Contact atom types are missing")
        _require(fields[3] != fields[4], "Self contact is unsupported")
        values = [float(fields[i]) for i in (*range(5, 12), *range(14, 19))]
        _require(all(math.isfinite(v) for v in values), "Nonfinite contact value")
        rows.append({"source": fields[3], "target": fields[4], "type": fields[2],
                     "min_gap": values[0], "gap": values[1]})
    return rows


def _pairs(rows: list[dict], producer: str, atoms: list[dict]) -> list[list[list]]:
    """Reconstruct the named narrow source rule without executing Probe/PHENIX."""
    labels = {a["probe_label"]: a["key"] for a in atoms}
    if producer == LEGACY:
        selected = {tuple(sorted((r["source"], r["target"]))) for r in rows
                    if r["type"] in {"bo", "wo"} and r["min_gap"] <= -0.4}
    else:
        grouped: list[dict] = []
        for row in rows:
            if (grouped and row["source"] == grouped[-1]["source"]
                    and row["target"] == grouped[-1]["target"]):
                grouped[-1]["gap"] = min(grouped[-1]["gap"], row["gap"])
            else:
                grouped.append(dict(row))
        selected = {tuple(sorted((r["source"], r["target"]))) for r in grouped
                    if r["type"] == "bo" and r["gap"] <= -0.4}
        selected -= {tuple(sorted((r["source"], r["target"]))) for r in grouped
                     if r["type"] == "hb"}
    return sorted([sorted([labels[a], labels[b]]) for a, b in selected])


def _json_object(raw: bytes) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, "Duplicate JSON key")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")

    result = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                        parse_constant=invalid_constant)
    _require(type(result) is dict, "Selection report must be a JSON object")
    return result


def _keys(value: Any, atoms: list[dict], name: str) -> list[list]:
    _require(type(value) is list, f"{name} must be a list")
    valid = {tuple(a["key"]) for a in atoms}
    seen = set()
    for key in value:
        _require(type(key) is list and len(key) == 7, f"Malformed {name} key")
        _require(type(key[0]) is int and type(key[2]) is int
                 and all(type(key[i]) is str for i in (1, 3, 4, 5, 6)),
                 f"Malformed {name} key types")
        item = tuple(key)
        _require(item in valid and item not in seen, f"Foreign or duplicate {name} key")
        seen.add(item)
    return [list(key) for key in sorted(seen)]


def build_population_record(
    *, producer: str, original_pdb: bytes, prepared_pdb: bytes,
    contact_argv: list[str], contacts: bytes | None,
    source_artifacts: dict[str, dict[str, Any]], preparation: dict[str, Any],
    count_argv: list[str] | None = None, count_output: bytes | None = None,
    selection_report: bytes | None = None, synthetic: bool = False,
) -> dict[str, Any]:
    """Bind retained material and check a prospective selection report offline.

    ``source_artifacts`` has exactly ARTIFACT_ROLES, each ``{source_id, data}``;
    data are actual bytes, source_id is a portable source label. ``preparation``
    declares argv, hydrogen_regime and flip_policy. Hashing preparation inputs
    does not prove preparation execution or identity of native internal atoms.

    Selection reports bind ``binding_sha256`` from a missing-report invocation
    of this same function and give source_keys, target_keys, denominator_keys,
    and numerator_pairs. Both supported routes require source keys to be a subset
    of target keys, consistent with their shared occupancy/global filters and the
    source-only water exclusion. They cannot confer native completeness or execution
    attestation. ``origin`` distinguishes owned synthetic fixtures from retained
    producer reports. A consistent report yields record-level evidence only.
    """
    _require(producer in CONTACT_RULES, "Unsupported producer")
    _require(type(synthetic) is bool, "synthetic must be a bool")
    original_atoms, prepared_atoms = _atoms(original_pdb), _atoms(prepared_pdb)
    _require(type(source_artifacts) is dict and set(source_artifacts) == ARTIFACT_ROLES,
             "Source artifact roles are incomplete or unknown")
    sources = {}
    for role, artifact in source_artifacts.items():
        _require(type(artifact) is dict and set(artifact) == {"source_id", "data"},
                 "Invalid source artifact")
        source_id = artifact["source_id"]
        _require(type(source_id) is str and bool(source_id)
                 and not source_id.startswith("/") and "\0" not in source_id,
                 "A portable source_id is required")
        identity = _identity(artifact["data"])
        _require(identity["bytes"] > 0, "Empty source artifact")
        sources[role] = {"source_id": source_id, **identity}
    _require(type(preparation) is dict
             and set(preparation) == {"argv", "hydrogen_regime", "flip_policy"},
             "Exact preparation declarations are required")
    prep = {"argv": _argv(preparation["argv"], "preparation.argv")}
    for name in ("hydrogen_regime", "flip_policy"):
        _require(type(preparation[name]) is str and bool(preparation[name]),
                 f"Invalid preparation {name}")
        prep[name] = preparation[name]
    argv = _argv(contact_argv, "contact_argv")
    percent = 33 if producer == LEGACY else int(min(10, max(a["occupancy"] for a in original_atoms)))
    expected = ["-u", "-q", "-mc", "-het", "-once"]
    if producer == PHENIX:
        expected.append("-NOVDWOUT")
    expected += [f"ogt{percent} not water", f"ogt{percent}"]
    _require(argv[1:-1] == expected, "Contact argv does not match the supported producer route")
    count_args = None
    if producer == PHENIX:
        if count_argv is not None:
            count_args = _argv(count_argv, "count_argv")
            _require(count_args[0] == argv[0] and count_args[-1] == argv[-1]
                     and count_args[1:-1] == ["-q", "-mc", "-het", "-dumpatominfo",
                                             f"ogt{percent} not water"],
                     "Count argv does not match contact producer/input/selector")
        _require((count_args is None) == (count_output is None),
                 "Count argv and retained count output must be supplied together")
    else:
        _require(count_argv is None and count_output is None,
                 "Legacy denominator is a Python record count, not a Probe count command")
    binding = {
        "producer": producer, "synthetic": synthetic,
        "original_model": _identity(original_pdb), "prepared_model": _identity(prepared_pdb),
        "source_artifacts": sources, "preparation": prep, "contact_argv": argv,
        "contacts": None if contacts is None else _identity(contacts),
        "count_argv": count_args,
        "count_output": None if count_output is None else _identity(count_output),
        "contact_rule": CONTACT_RULES[producer],
    }
    rows = None if contacts is None else _contact_rows(contacts, prepared_atoms)
    numerator = None if rows is None else _pairs(rows, producer, prepared_atoms)
    legacy_keys = sorted(a["key"] for a in prepared_atoms if not a["legacy_hoh"])
    count = None
    if count_output is not None:
        match = re.fullmatch(r"atoms selected: ([0-9]+)\s*", count_output.decode("ascii"))
        _require(match is not None, "Unsupported or ambiguous Probe count output")
        count = int(match[1])
        _require(count > 0, "Nonpositive denominator is unavailable")
    population = None
    if selection_report is not None:
        _identity(selection_report)
        report = _json_object(selection_report)
        _require(set(report) == {"schema", "binding_sha256", "origin", "source_keys",
                                 "target_keys", "denominator_keys", "numerator_pairs"},
                 "Unknown or missing selection report fields")
        _require(report["schema"] == LEDGER_SCHEMA
                 and report["binding_sha256"] == _digest(binding),
                 "Selection report binding changed")
        origin = "owned_synthetic_fixture" if synthetic else "retained_producer_report"
        _require(report["origin"] == origin, "Selection report origin mismatch")
        _require(numerator is not None, "Selection report requires actual contact bytes")
        if producer == PHENIX:
            _require(count is not None, "PHENIX selection report requires retained count evidence")
        source_keys = _keys(report["source_keys"], prepared_atoms, "source")
        target_keys = _keys(report["target_keys"], prepared_atoms, "target")
        denominator_keys = _keys(report["denominator_keys"], prepared_atoms, "denominator")
        _require(bool(source_keys) and bool(target_keys) and bool(denominator_keys),
                 "Empty selected population is unavailable")
        _require({tuple(k) for k in source_keys} <= {tuple(k) for k in target_keys},
                 "Reported source population must be a subset of target population")
        predicted = {tuple(k) for k in source_occupancy_partition(prepared_pdb, percent)["passing_keys"]}
        _require(all(tuple(k) in predicted for k in source_keys + target_keys),
                 "Reported contact selection contradicts occupancy selector")
        labels = {a["probe_label"]: a["key"] for a in prepared_atoms}
        for row in rows:
            _require(labels[row["source"]] in source_keys and labels[row["target"]] in target_keys,
                     "Raw contact endpoint is absent from reported selection")
        if producer == LEGACY:
            _require(denominator_keys == legacy_keys, "Legacy denominator population mismatch")
        else:
            _require(len(denominator_keys) == count, "Selected denominator count mismatch")
            _require(all(tuple(k) in predicted for k in denominator_keys),
                     "PHENIX denominator contradicts occupancy selector")
            _require(denominator_keys == source_keys,
                     "PHENIX denominator differs from same-input same-selector source population")
        _require(report["numerator_pairs"] == numerator, "Numerator population mismatch")
        population = {"source_keys": source_keys, "target_keys": target_keys,
                      "denominator_keys": denominator_keys, "numerator_pairs": numerator,
                      "origin": origin}
    record = {
        "schema": SCHEMA, "binding": binding, "binding_sha256": _digest(binding),
        "selection_report": None if selection_report is None else _identity(selection_report),
        "selection_status": ("unavailable_selected_membership" if population is None else
                             "retained_report_consistent_not_native_attestation"),
        "reported_population": population,
        "legacy_denominator_keys": legacy_keys if producer == LEGACY else None,
        "legacy_denominator_count": len(legacy_keys) if producer == LEGACY else None,
        "probe_reported_denominator_count": count,
        "raw_contact_numerator_pairs": numerator,
        "occupancy_prediction": source_occupancy_partition(prepared_pdb, percent),
        "hydrogen_inventory_sha256": _digest(sorted([
            a for a in prepared_atoms if a["element"] in {"H", "D"}
        ], key=lambda atom: atom["key"])),
        "native_membership_completeness_established": False,
        "native_execution_verified": False, "preparation_execution_verified": False,
        "scientific_comparison_supported": False, "counting_only_causation_established": False,
        "execution_authorized": False, "outcomes_included": False,
        "actual_trial_outcomes": [], "pass_criterion_bindings": [],
    }
    record["record_sha256"] = _digest(record)
    return record


def compare_population_evidence(left: dict, right: dict) -> dict[str, Any]:
    """Rebuild both sides from their actual byte-bearing builder arguments.

    No receipt-only or digest-only acceptance route exists. This compares retained
    reports, not native execution or selected-population completeness.
    """
    left, right = build_population_record(**left), build_population_record(**right)
    _require(left["binding"]["original_model"] == right["binding"]["original_model"],
             "Comparison requires the same original model bytes")
    for record in (left, right):
        _require(record["reported_population"] is not None,
                 "Comparison unavailable: selected membership evidence missing")
    lp, rp = left["reported_population"], right["reported_population"]
    return {
        "left_record_sha256": left["record_sha256"], "right_record_sha256": right["record_sha256"],
        "scope": "retained_report_comparison_only_not_native_attestation",
        "recorded_contact_selection_equal": (lp["source_keys"] == rp["source_keys"]
                                              and lp["target_keys"] == rp["target_keys"]),
        "recorded_denominator_population_equal": lp["denominator_keys"] == rp["denominator_keys"],
        "hydrogen_inventory_equal": left["hydrogen_inventory_sha256"] == right["hydrogen_inventory_sha256"],
        "preparation_declarations_equal": left["binding"]["preparation"] == right["binding"]["preparation"],
        "contact_definitions_equal": left["binding"]["contact_rule"] == right["binding"]["contact_rule"],
        "scientific_comparison_supported": False,
        "counting_only_causation_established": False,
        "pass_criterion_bindings": [],
    }
