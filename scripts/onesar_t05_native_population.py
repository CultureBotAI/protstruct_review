"""Replay supplied native T05 bytes with complete, node-aware Probe populations.

The observer is a separately built output-only instrument. Byte-equal stock and
observer output supports the retained invocation comparison; it does not attest
to installed-binary internals or make these related producers independent.
Executable/dictionary/source pins are the collector's pre/post observations,
distinct from the raw bytes validated here. This module runs no native process.
The prepared-atom-only v1 contract remains unchanged.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import struct
from typing import Any

if __package__:
    from . import onesar_t05_population as v1
else:
    import onesar_t05_population as v1
if __package__:
    from .onesar_probe_observer import parse_observer_trace
else:
    from onesar_probe_observer import parse_observer_trace


SCHEMA = "protstruct_onesar_t05_native_population_v1"
SET1, SET2, IGNORE_FLAG = 1, 2, 4
ATOM_O, ATOM_HOD = 9, 5
WATER_PROP = 1 << 10
REQUIRED_ARTIFACT_ROLES = frozenset({
    "producer_source", "probe_source_manifest", "preparation_executable",
    "preparation_dictionary", "observer_source", "observer_build_receipt",
})
CONTACT_TYPES = frozenset({"wc", "cc", "wh", "so", "bo", "wo", "hb"})
NATIVE_NUMERIC_PRECISION = {
    **dict.fromkeys(range(5, 11), 3), 11: 4,
    **dict.fromkeys(range(14, 17), 3), 17: 2, 18: 2,
}
RAW_IDENTITY_FIELDS = (
    "chain_hex", "segid_hex", "hy36_residue_hex", "resname_hex",
    "atomname_hex", "icode_hex", "altloc_hex",
)
STABLE_NODE_FIELDS = (
    "id", "parent_id", "flags", "model", "file_number", "residue_number",
    *RAW_IDENTITY_FIELDS, "coordinates", "occupancy", "b_factor", "generated",
)


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _bytes_identity(value: bytes) -> dict:
    if not isinstance(value, bytes):
        raise ValueError("retained material must be bytes")
    return {"sha256": hashlib.sha256(value).hexdigest(), "bytes": len(value)}


def _pin(value: dict) -> dict:
    """Validate a declared collector identity, not a runtime attestation."""
    if not isinstance(value, dict):
        raise ValueError("identity must be an object")
    path, digest, size = value.get("path"), value.get("sha256"), value.get("bytes")
    if (not isinstance(path, str) or not path or "\0" in path
            or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or type(size) is not int or size <= 0):
        raise ValueError("invalid declared path/hash/size identity")
    result = {"path": path, "sha256": digest, "bytes": size}
    if "content" in value:
        if _bytes_identity(value["content"]) != {"sha256": digest, "bytes": size}:
            raise ValueError("retained identity content disagrees with its pin")
        result["retained_content_verified"] = True
    else:
        result["retained_content_verified"] = False
    return result


def _argv(value: Any) -> list[str]:
    if (not isinstance(value, list) or not value
            or any(not isinstance(x, str) or not x or "\0" in x for x in value)):
        raise ValueError("argv must contain nonempty literal strings")
    return list(value)


def _provenance(identities: dict, *, original_pdb: bytes, prepared_pdb: bytes, synthetic: bool) -> dict:
    if not isinstance(identities, dict):
        raise ValueError("identities must be an object")
    artifacts = identities.get("artifacts")
    preparations = identities.get("preparation_argv")
    mode = identities.get("preparation_mode", "recorded_native_preparation")
    not_applicable = set()
    if mode == "owned_unprepared_control":
        if not synthetic or original_pdb != prepared_pdb or preparations != []:
            raise ValueError("unprepared control requires synthetic unchanged bytes and no preparation argv")
        not_applicable = {"preparation_executable", "preparation_dictionary"}
        if isinstance(artifacts, dict) and not_applicable & artifacts.keys():
            raise ValueError("unprepared control must not fabricate applied preparation identities")
    elif mode == "recorded_native_preparation":
        if not isinstance(preparations, list) or not preparations:
            raise ValueError("effective preparation argv are missing")
    else:
        raise ValueError("unsupported preparation mode")
    required = REQUIRED_ARTIFACT_ROLES - not_applicable
    if not isinstance(artifacts, dict) or not required <= artifacts.keys():
        raise ValueError("required preparation/source/build identities are missing")
    return {
        "preparation_mode": mode,
        "preparation_argv": [_argv(x) for x in preparations],
        "not_applicable_artifact_roles": sorted(not_applicable),
        "artifacts": {role: _pin(value) for role, value in sorted(artifacts.items())},
        "identity_origin": "collector_pre_post_observations_not_runtime_attestation",
    }


def _float32(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("non-finite native value")
    try:
        result = struct.unpack("!f", struct.pack("!f", value))[0]
    except (OverflowError, struct.error) as error:
        raise ValueError("value outside binary32") from error
    if not math.isfinite(result):
        raise ValueError("value outside finite binary32")
    return result


def _text(node: dict, field: str) -> str:
    try:
        return bytes.fromhex(node[field]).decode("ascii")
    except (KeyError, TypeError, ValueError, UnicodeDecodeError) as error:
        raise ValueError("invalid native identity text") from error


def _prepared_material(prepared: bytes) -> tuple[list[dict], dict[str, dict], bool]:
    atoms = v1._atoms(prepared)
    lines = [x for x in prepared.decode("ascii").splitlines()
             if x.startswith(("ATOM  ", "HETATM"))]
    if len(lines) != len(atoms) or not atoms:
        raise ValueError("prepared atom material is incomplete")
    if len({a["key"][0] for a in atoms}) != 1:
        raise ValueError("native route supports one prepared model")
    by_label = {}
    for atom, line in zip(atoms, lines, strict=True):
        if len(line) < 78:
            raise ValueError("native route requires explicit canonical PDB identity fields")
        label = atom["probe_label"]
        if label in by_label:
            raise ValueError("prepared raw labels are ambiguous")
        by_label[label] = {"atom": atom, "line": line}
    explicit_model = any(x.startswith("MODEL ") for x in prepared.decode("ascii").splitlines())
    return atoms, by_label, explicit_model


def _native_label(node: dict) -> str:
    chain = _text(node, "chain_hex")
    if len(chain) != 2:
        raise ValueError("unsupported native chain representation")
    return (chain + _text(node, "hy36_residue_hex") + _text(node, "icode_hex")
            + _text(node, "resname_hex") + " " + _text(node, "atomname_hex")
            + _text(node, "altloc_hex"))


def _bind_originals(trace: dict, by_label: dict[str, dict], explicit_model: bool) -> dict[int, dict]:
    original = trace["phases"]["original"]
    bound = {}
    seen = set()
    for node in original:
        label = _native_label(node)
        if label not in by_label or label in seen:
            raise ValueError("native original population is not a prepared-atom bijection")
        item = by_label[label]
        atom, line = item["atom"], item["line"]
        raw_expected = {
            "chain_hex": line[20:22], "segid_hex": line[72:76],
            "hy36_residue_hex": line[22:26], "resname_hex": line[17:20],
            "atomname_hex": line[12:16], "icode_hex": line[26], "altloc_hex": line[16],
        }
        if any(_text(node, field) != value for field, value in raw_expected.items()):
            raise ValueError("native fixed-width identity disagrees with prepared input")
        expected_model = atom["key"][0] if explicit_model else 0
        if (node["model"] != expected_model or node["file_number"] != 1
                or node["residue_number"] != atom["key"][2]
                or node["parent_id"] != 0 or node["generated"]):
            raise ValueError("native model/file/residue/original identity mismatch")
        if (node["coordinates"] != [_float32(x) for x in atom["xyz"]]
                or node["occupancy"] != _float32(atom["occupancy"])
                or node["b_factor"] != _float32(atom["b"])):
            raise ValueError("native coordinates/occupancy/B are not prepared binary32 values")
        if node["flags"] & ~(SET1 | SET2 | IGNORE_FLAG):
            raise ValueError("unsupported native selection flags")
        if node["flags"] & IGNORE_FLAG and node["flags"] & (SET1 | SET2):
            raise ValueError("ignored native atom is selected")
        bound[node["id"]] = atom
        seen.add(label)
    if seen != set(by_label):
        raise ValueError("native original population omits prepared atoms")
    effective = {node["id"]: node for node in trace["phases"]["effective"]}
    for node in original:
        if any(effective[node["id"]][field] != node[field] for field in STABLE_NODE_FIELDS):
            raise ValueError("original identity or selection changed during hydrogen processing")
    return bound


def _invocation(value: dict, prepared: bytes, expected_tail: list[str]) -> tuple[dict, dict, bytes]:
    if not isinstance(value, dict) or set(value) != {"stock", "observer"}:
        raise ValueError("invocation requires separate stock and observer observations")
    records = {}
    for role in ("stock", "observer"):
        item = value[role]
        if not isinstance(item, dict):
            raise ValueError("invalid invocation observation")
        argv = _argv(item.get("argv"))
        if argv[1:] != expected_tail:
            raise ValueError("unsupported or mismatched actual argv")
        if type(item.get("returncode")) is not int or item["returncode"] != 0:
            raise ValueError("native invocation did not exit successfully")
        if item.get("input_bytes") != prepared:
            raise ValueError("native invocation input differs from prepared bytes")
        stdout, stderr = item.get("stdout"), item.get("stderr")
        _bytes_identity(stdout)
        _bytes_identity(stderr)
        if stderr.strip():
            raise ValueError("native stderr requires assessment; evidence is not accepted")
        executable = _pin(item.get("executable"))
        if executable["path"] != argv[0]:
            raise ValueError("literal executable argv does not match its declared identity path")
        records[role] = {
            "argv": argv, "input": _bytes_identity(prepared),
            "stdout": _bytes_identity(stdout), "stderr": _bytes_identity(stderr),
            "returncode": 0, "executable": executable,
        }
    if value["stock"]["stdout"] != value["observer"]["stdout"]:
        raise ValueError("stock and observer raw outputs disagree")
    if records["stock"]["argv"][0] == records["observer"]["argv"][0]:
        raise ValueError("observer must be a separately identified executable")
    trace_bytes = value["observer"].get("trace")
    _bytes_identity(trace_bytes)
    trace = parse_observer_trace(trace_bytes)
    records["observer"]["trace"] = _bytes_identity(trace_bytes)
    records["stock_observer_stdout_equal"] = True
    return records, trace, value["stock"]["stdout"]


def unavailable_native_population_record(
    original_pdb: bytes, prepared_pdb: bytes, *, producer: str, reason: str, synthetic: bool,
) -> dict:
    """Retain explicit lack of native observations without fabricating membership."""
    if producer not in (v1.LEGACY, v1.PHENIX) or type(synthetic) is not bool:
        raise ValueError("unsupported producer or synthetic designation")
    if not isinstance(reason, str) or not reason:
        raise ValueError("unavailability requires an explicit reason")
    return {
        "schema": SCHEMA, "producer": producer, "synthetic": synthetic,
        "original_input": _bytes_identity(original_pdb),
        "prepared_input": _bytes_identity(prepared_pdb),
        "status": "native_membership_unavailable", "reason": reason,
        "native_membership_available": False,
        "installed_binary_internals_attested": False,
        "scientific_comparison_admitted": False,
        "study_execution_authorized": False,
    }


def build_native_population_record(
    original_pdb: bytes, prepared_pdb: bytes, *, producer: str,
    contact: dict | None, count: dict | None, identities: dict, synthetic: bool,
) -> dict:
    """Validate supplied native capture bytes and return a serializable receipt.

    Each invocation has stock/observer objects with literal argv, input_bytes,
    stdout/stderr bytes, integer returncode and an executable path/hash/size pin.
    The observer additionally supplies trace bytes. Identities contains actual
    preparation_argv lists and named artifacts with path/hash/size pins; optional
    content bytes are checked when retained. The owned_unprepared_control mode
    requires synthetic unchanged input, no preparation argv and no applied
    preparation-executable/dictionary pins: no Reduce/H preparation was performed.
    The collector, not this pure replay,
    owns actual process execution and pre/post filesystem identity observations.
    """
    if producer not in (v1.LEGACY, v1.PHENIX) or type(synthetic) is not bool:
        raise ValueError("unsupported producer or synthetic designation")
    if (contact is None or count is None
            or isinstance(contact, dict) and isinstance(contact.get("observer"), dict)
            and contact["observer"].get("trace") is None
            or isinstance(count, dict) and isinstance(count.get("observer"), dict)
            and count["observer"].get("trace") is None):
        return unavailable_native_population_record(
            original_pdb, prepared_pdb, producer=producer,
            reason="complete contact and supplemental/count native traces are required",
            synthetic=synthetic,
        )
    provenance = _provenance(identities, original_pdb=original_pdb,
                             prepared_pdb=prepared_pdb, synthetic=synthetic)
    original_atoms = v1._atoms(original_pdb)
    atoms, by_label, explicit_model = _prepared_material(prepared_pdb)
    percent = 33 if producer == v1.LEGACY else int(min(10, max(x["occupancy"] for x in original_atoms)))
    stock_argv = _argv(contact["stock"]["argv"])
    input_arg = stock_argv[-1]
    if producer == v1.PHENIX and input_arg != "-":
        raise ValueError("PHENIX raw route must use its retained stdin input")
    contact_tail = ["-u", "-q", "-mc", "-het", "-once"]
    if producer == v1.PHENIX:
        contact_tail.append("-NOVDWOUT")
    contact_tail += [f"ogt{percent} not water", f"ogt{percent}", input_arg]
    count_tail = ["-q", "-mc", "-het", "-dumpatominfo", f"ogt{percent} not water", input_arg]
    contact_record, contact_trace, raw = _invocation(contact, prepared_pdb, contact_tail)
    count_record, count_trace, count_raw = _invocation(count, prepared_pdb, count_tail)
    for role in ("stock", "observer"):
        if (contact_record[role]["executable"] != count_record[role]["executable"]
                or contact_record[role]["argv"][0] != count_record[role]["argv"][0]):
            raise ValueError("contact and count executable identities differ")
    bound = _bind_originals(contact_trace, by_label, explicit_model)
    count_bound = _bind_originals(count_trace, by_label, explicit_model)
    if contact_trace["counts"] or "count" in contact_trace["phases"]:
        raise ValueError("contact trace contains an unexpected count phase")
    if count_trace["generated"] or len(count_trace["counts"]) != 1 or "count" not in count_trace["phases"]:
        raise ValueError("count trace requires one ungenerated complete count phase")
    count_effective = {n["id"]: n for n in count_trace["phases"]["effective"]}
    for node in count_trace["phases"]["count"]:
        if any(node[field] != count_effective[node["id"]][field] for field in STABLE_NODE_FIELDS):
            raise ValueError("count population changed after effective inventory")
    source_ids = {n["id"] for n in contact_trace["phases"]["original"] if n["flags"] & SET1}
    target_ids = {n["id"] for n in contact_trace["phases"]["original"] if n["flags"] & SET2}
    if not source_ids <= target_ids:
        raise ValueError("prepared contact source is not a target subset")
    if any(n["id"] in source_ids and n["properties"] & WATER_PROP
           for n in contact_trace["phases"]["original"]):
        raise ValueError("native source contradicts the not-water selector")
    passing = {tuple(k) for k in v1.source_occupancy_partition(prepared_pdb, percent)["passing_keys"]}
    source_keys = {tuple(bound[i]["key"]) for i in source_ids}
    if not source_keys <= passing:
        raise ValueError("observed source contradicts necessary occupancy condition")
    target_keys = {tuple(bound[i]["key"]) for i in target_ids}
    if not target_keys <= passing:
        raise ValueError("observed target contradicts necessary occupancy condition")
    count_nodes = count_trace["phases"]["count"]
    if any(n["flags"] & SET2 for n in count_nodes):
        raise ValueError("count invocation unexpectedly selects targets")
    count_keys = {tuple(count_bound[n["id"]]["key"]) for n in count_nodes if n["flags"] & SET1}
    match = re.fullmatch(rb"atoms selected: ([0-9]+)\s*", count_raw)
    observation = count_trace["counts"][0]
    if (match is None or observation["flag"] != SET1
            or observation["cardinality"] != len(count_keys)
            or observation["visited"] != len(atoms)
            or int(match.group(1)) != len(count_keys) or count_keys != source_keys):
        raise ValueError("independent count population/cardinality differs from contact source")
    effective = {n["id"]: n for n in contact_trace["phases"]["effective"]}
    generated = []
    generated_by_label: dict[str, list[int]] = {}
    for creation in contact_trace["generated"]:
        node = effective[creation["id"]]
        parent_id = creation["parent_id"]
        parent = effective[parent_id]
        if parent_id not in bound:
            raise ValueError("generated node parent is not a prepared atom")
        if (node["flags"] != SET2 or node["atom_type"] != ATOM_HOD
                or _text(node, "atomname_hex") != " H? "
                or not parent["flags"] & SET2 or parent["flags"] & SET1
                or parent["atom_type"] != ATOM_O or not parent["properties"] & WATER_PROP
                or bound[parent_id]["element"] != "O"):
            raise ValueError("unsupported generated node or parent selection/type")
        inherited = ("model", "file_number", "residue_number", "chain_hex", "segid_hex",
                     "hy36_residue_hex", "resname_hex", "icode_hex", "altloc_hex", "occupancy", "b_factor")
        if any(node[field] != parent[field] for field in inherited):
            raise ValueError("generated identity does not inherit its observed parent")
        label = _native_label(node)
        if label in by_label:
            raise ValueError("generated raw label collides with prepared atom")
        generated.append({
            "node": node, "parent_observer_id": parent_id,
            "parent_prepared_key": bound[parent_id]["key"], "raw_label": label,
        })
        generated_by_label.setdefault(label, []).append(node["id"])
    rows, row_bindings = _contact_rows(raw, by_label, bound, source_ids, target_ids, generated_by_label)
    pairs = v1._pairs(rows, producer, atoms)
    denominator = ([a["key"] for a in atoms if not a["legacy_hoh"]]
                   if producer == v1.LEGACY else [list(k) for k in sorted(count_keys)])
    if not denominator:
        raise ValueError("empty denominator")
    result = {
        "schema": SCHEMA, "producer": producer, "synthetic": synthetic,
        "status": "instrumented_native_membership_consistent",
        "native_membership_available": True,
        "original_input": _bytes_identity(original_pdb), "prepared_input": _bytes_identity(prepared_pdb),
        "provenance": provenance, "contact_invocation": contact_record, "count_invocation": count_record,
        "prepared_atoms": atoms, "contact_phase_inventories": contact_trace["phases"],
        "count_phase_inventories": count_trace["phases"],
        "prepared_source_keys": [list(k) for k in sorted(source_keys)],
        "prepared_target_keys": sorted(bound[i]["key"] for i in target_ids),
        "denominator_keys": sorted(denominator), "denominator_count": len(denominator),
        "denominator_semantics": ("all prepared ATOM/HETATM except literal HOH; occupancy unfiltered"
                                  if producer == v1.LEGACY else "native count-selected source population"),
        "count_role": "supplemental_membership_check" if producer == v1.LEGACY else "score_denominator",
        "generated_target_nodes": generated,
        "effective_target": {"prepared_keys": sorted(bound[i]["key"] for i in target_ids),
                             "generated_observer_ids": sorted(n["node"]["id"] for n in generated)},
        "raw_contact_rows": row_bindings, "serious_pairs": pairs, "clash_pair_count": len(pairs),
        "contact_definition": v1.CONTACT_RULES[producer],
        "clashscore": 1000.0 * len(pairs) / len(denominator),
        "prepared_hydrogen_keys": sorted(a["key"] for a in atoms if a["element"] in {"H", "D"}),
        "model_binding": "explicit sole MODEL" if explicit_model else "native implicit 0 to prepared default 1",
        "installed_binary_internals_attested": False, "independent_oracle": False,
        "scientific_comparison_admitted": False, "study_execution_authorized": False,
        "limitations": [
            "Collector process and pre/post identity receipts remain separate from this supplied-byte replay.",
            "Duplicate generated raw labels give candidate node groups, not unique endpoint attribution.",
            "Preparation, selection, contact and denominator differences do not isolate causal effects.",
        ],
    }
    result["record_sha256"] = _digest(result)
    return result


def _contact_rows(raw: bytes, by_label: dict, bound: dict, source_ids: set[int],
                  target_ids: set[int], generated: dict[str, list[int]]) -> tuple[list[dict], list[dict]]:
    source_labels = {bound[i]["probe_label"] for i in source_ids}
    target_labels = {bound[i]["probe_label"] for i in target_ids}
    rows, bindings = [], []
    for line_number, line in enumerate(raw.decode("ascii").splitlines(), 1):
        if not line.strip():
            continue
        fields = line.split(":")
        if (len(fields) != 19 or fields[0:2] != ["", "1->2"] or fields[2] not in CONTACT_TYPES):
            raise ValueError("unsupported raw contact row")
        if not fields[12].strip() or not fields[13].strip() or fields[3] == fields[4]:
            raise ValueError("raw atom types must be nonblank and contacts must not be self contacts")
        for index, places in NATIVE_NUMERIC_PRECISION.items():
            if not re.fullmatch(rf"-?[0-9]+\.[0-9]{{{places}}}", fields[index]):
                raise ValueError("raw numeric field does not match native fixed-decimal precision")
        try:
            values = {i: float(fields[i]) for i in NATIVE_NUMERIC_PRECISION}
        except ValueError as error:
            raise ValueError("invalid raw contact numeric field") from error
        if any(not math.isfinite(value) for value in values.values()):
            raise ValueError("non-finite raw contact numeric field")
        source, target, kind = fields[3], fields[4], fields[2]
        if source not in source_labels:
            raise ValueError("contact source is not an observed selected prepared atom")
        if target in generated:
            if kind != "hb":
                raise ValueError("generated target is supported only for hydrogen bonds")
            target_binding = {"kind": "generated_label_group", "observer_ids": sorted(generated[target]),
                              "unique_row_to_node_association_available": False}
        elif target in target_labels:
            target_binding = {"kind": "prepared", "key": by_label[target]["atom"]["key"]}
        else:
            raise ValueError("contact target is not an observed selected target")
        rows.append({"source": source, "target": target, "type": kind,
                     "min_gap": values[5], "gap": values[6]})
        bindings.append({"line_number": line_number, "type": kind,
                         "source_label": source, "source_key": by_label[source]["atom"]["key"],
                         "target_label": target, "target_binding": target_binding})
    return rows, bindings


def compare_native_population_materials(left: dict, right: dict) -> dict:
    """Rebuild both supplied-byte receipts before comparing distinct dimensions."""
    records = [build_native_population_record(**material) for material in (left, right)]
    if records[0]["original_input"] != records[1]["original_input"]:
        raise ValueError("comparisons require the same original input bytes")
    if any(not record["native_membership_available"] for record in records):
        return {"status": "native_comparison_unavailable", "scientific_comparison_admitted": False}
    dimensions = ("prepared_input", "prepared_source_keys", "prepared_target_keys", "denominator_keys",
                  "contact_definition", "prepared_hydrogen_keys")
    return {
        "status": "separate_population_dimensions_reported",
        "records": [record["record_sha256"] for record in records],
        "equal_dimensions": {name: records[0][name] == records[1][name] for name in dimensions},
        "hydrogen_coordinates_equal": (
            sorted((tuple(a["key"]), tuple(a["xyz"])) for a in records[0]["prepared_atoms"]
                   if a["element"] in {"H", "D"})
            == sorted((tuple(a["key"]), tuple(a["xyz"])) for a in records[1]["prepared_atoms"]
                      if a["element"] in {"H", "D"})),
        "causal_decomposition_established": False, "scientific_comparison_admitted": False,
    }
