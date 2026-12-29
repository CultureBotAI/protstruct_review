"""Replay retained development controls for #1047/#1048 on 2026-12-26.

Plan by default. With two evidence roots, check the final December 23 profile
and December 24 observation runs against their published receipts. Read the
December 25 candidate artifacts as opaque bytes. Perform no native runs or fits.
"""
import argparse
from ast import literal_eval
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import gemmi

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adhoc import fixed_population_2026_12_25 as candidate  # noqa: E402
from adhoc import native_profiles_2026_12_23 as profiles  # noqa: E402
from adhoc import observed_reflections_2026_12_24 as observations  # noqa: E402
from audit_1sar_retained_evidence import mtz_crystallographic_context  # noqa: E402
from phenix_stage4_manifest import freeze_request_evidence  # noqa: E402

DATA = profiles.DATA
DEST = DATA / "development_evidence_2026-12-26"
PROFILE_PINS = observations.INPUTS | {
    "6LE5-iso-on.json": "3e4d85462112c60d0388d287b75aaf4c29eefcb5b80572393f3b3cac7fc814a7",
    "6LE5-group-off.json": "e2b3839a13b6d7a23c7720a49664fc2da19307a5218eeffe36d6f67b255b5627",
    "6LE5-group-on.json": "b90b4da25a8c21305e8e0b54715d04403a65f5c8cb5c071c06329869bf2d6712",
}
CANDIDATE_PINS = {
    "1SAR": "e00eecdcbb0fba793edb45ab5b442250177d6aa58b1621daf80e3aa3bbe60a6c",
    "6QX0": "63779cdde19276ea4fce0b9e91398fbe9d8fde9bbfcff79b80415d5c69d7a114",
    "9TEU": "21f24c4d79813c651debc661e18589de86d58d87930cf991a8568682c808d6d7",
    "6LE5": "ae66f92085d8ee4804a0f1042edadc6cdd9b3f7b392080ebce0831403e0d0f44",
}
REFUSAL = "a939a09b8996826d5037ed3dfcfd5fc2efbc2eaf2197a2009546c0e27198ece4"
KINDS = ("bonds", "angles", "dihedrals", "chiralities", "planarities")


def check_equal(actual, expected, label):
    # Preserve JSON types and exclude private values from error messages.
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError(f"{label} differs from retained evidence")


def checked_run(root, run, local_name, published, pin, keep=()):
    """Read only files named in the independently pinned, published receipt."""
    record = json.loads(profiles.checked(published, pin))
    directory = root / run
    if directory.is_symlink() or directory.resolve() != root.resolve() / run:
        raise ValueError(f"Unexpected evidence directory {run}")
    for name in [local_name, *record["artifacts"]]:
        path = directory / name
        if path.resolve() != directory.resolve() / name:
            raise ValueError(f"Unexpected artifact location for {run}/{name}")
    profiles.checked(directory / local_name, pin)
    files = {}
    for name, identity in record["artifacts"].items():
        raw = profiles.checked(directory / name, identity["sha256"])
        check_equal(len(raw), identity["bytes"], f"{run}/{name} size")
        if name in keep:
            files[name] = raw
    return record, files


def check_input_source(case, observed):
    pin = profiles.PINS[case]
    if case == "9TEU":
        source = json.loads(profiles.checked(DATA / "control_crosscheck_2026-12-22.json", pin))
        control, = [r for r in source["controls"] if r["pdb_id"] == case]
        model, mtz = (control["input_sha256"][k] for k in ("model", "mtz"))
    elif case == "1SAR":
        source = json.loads(profiles.checked(profiles.ROOT / profiles.pilot.QUALIFICATION, pin))
        model = profiles.pilot.INPUTS["starting_model"]["sha256"]
        mtz = source["artifact_identities"]["projection"]["sha256"]
    else:
        source = json.loads(profiles.checked(DATA / "tier_controls_2026-12-23" / f"{case}.json", pin))
        model, mtz = source["pins"][case + ".cif"], source["projection"]["sha256"]
    artifacts = observed["artifacts"]
    check_equal([model, mtz], [artifacts[k]["sha256"] for k in
                (observed["phenix_args"][0], "data.mtz")], "Development input identities")


def warning_contexts(log, expected_lines):
    """Recover peptide chain/conformer totals. The log supplies no restraint IDs."""
    prefix = "Unresolved non-hydrogen "
    blocks = {}
    peptide_scopes = set()
    chain = conformer = classification = None
    details = {}
    for line in log.splitlines():
        if line.strip() and not line.startswith("    "):
            chain = conformer = classification = None
        if match := re.fullmatch(r'    Chain: "([^"]+)"', line):
            chain = match[1]
            conformer = classification = None
        elif match := re.fullmatch(r'      Conformer: "([^"]*)"', line):
            conformer = match[1]
            classification = None
            details = {}
        elif line.startswith("          Classifications: "):
            classification = literal_eval(line.split(": ", 1)[1])
            if chain and conformer is not None and "peptide" in classification:
                scope = (chain, conformer)
                if scope in peptide_scopes:
                    raise ValueError(f"Repeated peptide context {scope}")
                peptide_scopes.add(scope)
        elif match := re.fullmatch(r"          Incomplete info: \{'truncation_to_alanine': (\d+)\}", line):
            details["truncation_to_alanine"] = int(match[1])
        elif match := re.fullmatch(r"          Chain breaks: (\d+)", line):
            details["chain_breaks"] = int(match[1])
        elif prefix in line:
            match = re.fullmatch(r"          Unresolved non-hydrogen (\w+): ([1-9]\d*)", line)
            if (not match or match[1] not in KINDS or not chain or conformer is None
                    or not classification or set(classification) != {"peptide"}):
                raise ValueError("Unrecognized or unscoped non-H restraint message")
            key = (chain, conformer)
            block = blocks.setdefault(key, {"chain": chain, "conformer": conformer,
                                            "peptide_residues": classification["peptide"],
                                            **details, "reported_counts": {}})
            if match[1] in block["reported_counts"]:
                raise ValueError("Repeated non-H restraint category in peptide context")
            block["reported_counts"][match[1]] = int(match[2])
    count = sum(len(b["reported_counts"]) for b in blocks.values())
    check_equal(count, expected_lines, "Number of restraint messages")
    return list(blocks.values())


def coordinate_context(case, model, atoms):
    """Inspect author identities only. No dictionary completion or modeled geometry."""
    if case not in {"9TEU", "6LE5"}:
        return {}
    residues = defaultdict(lambda: defaultdict(set))
    for (chain, num, ins, res, name, alt, _), kind in atoms.items():
        if kind == "protein":
            residues[chain, num, ins, res][alt].add(name)
    if case == "9TEU":
        annotations = re.findall(rb"^REMARK 470     (\w+) (\w)\s+(-?\d+)\s+([A-Z0-9 ]+)$",
                                 model, re.MULTILINE)
        check_equal(len(annotations), 1, "REMARK 470 residue rows")
        res, chain, num, names = (v.decode().strip() for v in annotations[0])
        key = chain, int(num), "", res
        lys = residues.get(key)
        if not lys or set(names.split()) & set.union(*lys.values()):
            raise ValueError("REMARK 470 disagrees with coordinate example")
        examples = {}
        for site in (key, ("A", 112, "", "LYS")):
            if site not in residues:
                raise ValueError("Missing coordinate example")
            label = f"{site[0]}/{site[1]}/{site[3]}"
            examples[label] = {alt: sorted(names) for alt, names in residues[site].items()}
        return {"remark_470": [chain, int(num), res, names.split()],
                "protein_residues_with_each_explicit_alt": dict(Counter(
                    alt for alts in residues.values() for alt in alts if alt)),
                "coordinate_atom_names_by_alt": examples}
    block = gemmi.cif.read_string(model).sole_block()
    fields = ["PDB_model_num", "polymer_flag", "occupancy_flag", "auth_asym_id",
              "auth_seq_id", "PDB_ins_code", "auth_comp_id", "auth_atom_id", "label_alt_id"]
    declared = defaultdict(set)
    for m, polymer, flag, chain, num, ins, res, name, alt in block.find(
            "_pdbx_unobs_or_zero_occ_atoms.", fields):
        if (m, polymer, flag, ins, alt) != ("1", "Y", "1", "?", "?"):
            raise ValueError("Unsupported deposited atom annotation context")
        key = chain, int(num), "", res
        if key not in residues or name in declared[key] or any(name in a for a in residues[key].values()):
            raise ValueError("Duplicated or conflicting deposited atom annotation")
        declared[key].add(name)
    example = ("A", 126, "", "LYS")
    if not declared.get(example):
        raise ValueError("Missing deposited A/126/LYS context")
    return {"annotated_atom_names": sum(map(len, declared.values())),
            "annotated_residues_by_chain": dict(Counter(k[0] for k in declared)),
            "protein_residues_with_explicit_alt": sum(any(alts) for alts in residues.values()),
            "modeled_MSE_residues_by_chain": dict(Counter(k[0] for k in residues if k[3] == "MSE")),
            "A/126/LYS": {"deposited_atom_annotations": sorted(declared[example]),
                          "coordinate_atom_names_by_alt": {a: sorted(v) for a, v in residues[example].items()}}}


def profile_evidence(case, variant, root, observed):
    tier = profiles.CASES[case][1].lower()
    run = f"{tier}-r3" if variant == "fixed" else f"{tier}-{variant}-r3"
    name = f"{case}-{variant}.json"
    model = observed["phenix_args"][0]
    row, raw = checked_run(root, run, "receipt.json", DATA / "native_profiles_2026-12-23" / name,
                           PROFILE_PINS[name], [model, "refine.log", "initial.json", "effective.json"])
    check_equal(row["source_record_sha256"], profiles.PINS[case], "Profile input record")
    check_equal([row["pdb_id"], row["variant"], row["tier"]], [case, variant, observed["tier"]], name)
    for item in (model, "data.mtz"):
        check_equal(row["artifacts"][item], observed["artifacts"][item], f"{variant} shared {item}")
    atoms = profiles.atoms(raw[model], model[-3:])
    initial = json.loads(raw["initial.json"])
    selections = profiles.verify_selections(atoms, initial["atoms"], row["requested"])
    check_equal(selections, row["selections"], "Input atom membership")
    check_equal(initial["parameters"], profiles.expected_readback(case, row["requested"]), "Requested PHIL readback")
    check_equal(initial["ready_set"], row["ready_set_parsed_only"], "ReadySet parameter readback")
    check_equal(json.loads(raw["effective.json"])["parameters"], row["initial_eff"], "Effective PHIL readback")
    guards = profiles.guards(model[-3:], observed["labels"], observed["free_value"])
    check_equal(row["initial_eff"], initial["parameters"] | guards, "Dry run and diagnostic flag settings")
    diagnostics = row["diagnostics"]
    count = diagnostics["unresolved_non_hydrogen_messages"]
    blocks = warning_contexts(raw["refine.log"].decode(), count)
    details = {"profile_sha256": PROFILE_PINS[name], "refine_log_sha256": row["artifacts"]["refine.log"]["sha256"],
               "warning_lines": count, "iso": diagnostics["iso"], "aniso": diagnostics["aniso"],
               "group_atoms": diagnostics["active_group_adp_atoms"], "tls_atoms": diagnostics["tls_atoms"],
               "tls_groups": diagnostics["tls_groups"]}
    return details, blocks, coordinate_context(case, raw[model], atoms)


def evaluator_evidence(case, root):
    name = f"{case}.json"
    pin = candidate.PINS[case]
    obs, raw = checked_run(root, f"{case}-r4", "record.json", DATA / "observed_reflections_2026-12-24" / name,
                           pin, ["data.mtz", "native.json", "native.log"])
    check_equal(obs["pdb_id"], case, "Evaluator control")
    model = obs["phenix_args"][0]
    check_equal(obs["profile_sha256"], observations.INPUTS[obs["profile"]], "Evaluator profile pin")
    check_equal(obs["profile"], f"{case}-{profiles.variants(case)[0]}.json", "Evaluator profile")
    fixed, _ = checked_run(root, f"{case}-c2", "candidate.json", DATA / "fixed_population_2026-12-25" / name,
                           CANDIDATE_PINS[case])
    for item in (model, "data.mtz"):
        key = "model-only/" + model if item == model else item
        check_equal(fixed["artifacts"][key], obs["artifacts"][item], f"Candidate {item}")
    rows = observations.input_rows(raw["data.mtz"], obs["labels"], obs["free_value"])
    trace = json.loads(raw["native.json"])
    header = mtz_crystallographic_context(raw["data.mtz"])
    cell = gemmi.UnitCell(*map(float, header["cell_a_b_c_alpha_beta_gamma"]))
    populations = observations.compare(rows, trace, cell, obs["phenix_args"], obs["free_value"])
    check_equal(populations, obs["populations"], "Replayed native arrays")
    observations.check_log(raw["native.log"].decode(), populations, obs["free_value"])
    summary = candidate.summarize(case, rows, obs, {"metrics": fixed["partitions"]})
    check_equal({k: fixed[k] for k in summary}, summary, "Candidate partitions and source")
    return obs, {"observed_sha256": pin, "native_log_sha256": obs["artifacts"]["native.log"]["sha256"],
                 "candidate_sha256": CANDIDATE_PINS[case], "free_value": obs["free_value"],
                 "labels": obs["labels"], "native_losses": summary["native_exclusions_included"],
                 "native_preserves_input_partitions": populations["preserves_input_partitions"],
                 "eligible_partitions": fixed["partitions"], "candidate_registered": fixed["registered_channel"]}


def replay(case, profile_root, observation_root):
    refusal = json.loads(profiles.checked(DATA / "phenix_stage4_2026-11-28/freeze_refusal.json", REFUSAL))
    check_equal(freeze_request_evidence({"frozen_result_free": False}), refusal, "Stage 4 refusal")
    observed, evaluator = evaluator_evidence(case, observation_root)
    check_input_source(case, observed)
    variants = {}
    contexts = coordinates = None
    for variant in profiles.variants(case):
        details, blocks, inventory = profile_evidence(case, variant, profile_root, observed)
        if contexts is not None:
            check_equal(blocks, contexts, "Warning contexts across variants")
            check_equal(inventory, coordinates, "Coordinate contexts across variants")
        variants[variant] = details
        contexts, coordinates = blocks, inventory
    return {"case": case, "tier": observed["tier"], "model_sha256": observed["artifacts"][
                observed["phenix_args"][0]]["sha256"], "mtz_sha256": observed["artifacts"]["data.mtz"]["sha256"],
            "profiles": variants, "peptide_warning_contexts": contexts,
            "distinct_chain_conformer_categories": sum(len(b["reported_counts"]) for b in contexts),
            "coordinates": coordinates, "evaluation": evaluator, "stage4_refusal_sha256": REFUSAL,
            "frozen_result_free": refusal["frozen_result_free"], "held_out_enrolled": refusal["held_out_enrolled"],
            "execution_authorized": refusal["execution_authorized"], "sleep_custody_evidenced": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=profiles.CASES)
    parser.add_argument("--profiles", type=Path)
    parser.add_argument("--observations", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Create one new dated receipt")
    mode.add_argument("--check", action="store_true", help="Compare the complete dated receipt byte for byte")
    args = parser.parse_args()
    if not (args.write or args.check):
        for case in ([args.case] if args.case else profiles.CASES):
            print(case, ", ".join(profiles.variants(case)), "-> observation, candidate, Stage 4 refusal")
        return
    if not (args.case and args.profiles and args.observations):
        parser.error("Replay needs one --case and both evidence roots")
    result = replay(args.case, args.profiles, args.observations)
    payload = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    path = DEST / (args.case + ".json")
    if args.write:
        DEST.mkdir(exist_ok=True)
        with path.open("xb") as stream:
            stream.write(payload)
    if path.read_bytes() != payload:
        raise ValueError(f"Receipt differs for {args.case}")
    print(path.name, sha256(payload).hexdigest())


if __name__ == "__main__":
    main()
