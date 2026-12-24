"""Check four development-only PHENIX input profiles for #1047/#1048, 2026-12-23.

Read only pinned starting coordinates and reflections. Default to planning.
Keep native input processing and all raw outputs in a new private directory.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import gemmi

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from adhoc import qualify_phenix_reporting_pilot_2026_12_08 as pilot  # noqa: E402
from adhoc import tier_controls_2026_12_23 as tiers  # noqa: E402
import phenix_stage2_profiles as profiles  # noqa: E402
import toolchain  # noqa: E402

DATA = ROOT / "ref/research/data"
START = ROOT / "data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_phantom_control01/parent-start/original.pdb"
CASES = {"9TEU": (0.90, "T1"), "6QX0": (1.35, "T2"), "1SAR": (2.50, "T3"), "6LE5": (3.10, "T4")}
PINS = {
    "6QX0": "a3ee0e3209b472e2b3c71006daef5b80afac498c33ca1687a815e0106c26477d",
    "6LE5": "1a986cbedc5518f3c49158675bec4b442a8fa57ab00658bdc618f2c64f349c17",
    "9TEU": "96cb3064edb3abd8b6e16d314f37a7c315cf1634274e6fd1736ab86a3c61fd20",
    "1SAR": pilot.QUALIFICATION_SHA256,
}
FLAG = "R-free-flags"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source bytes for {path.name}")
    return raw


def inputs(case, cache):
    if case == "1SAR":
        source = json.loads(checked(ROOT / pilot.QUALIFICATION, PINS[case]))
        mtz = source["artifact_identities"]["projection"]
        return (checked(START, pilot.INPUTS["starting_model"]["sha256"]),
                checked(ROOT / mtz["path"], mtz["sha256"]), source["declared_encoding"]["labels"],
                source["declared_encoding"]["free_value"], "pdb")
    if case == "9TEU":
        source = json.loads(checked(DATA / "control_crosscheck_2026-12-22.json", PINS[case]))
        record, = [c for c in source["controls"] if c["pdb_id"] == case]
        note = checked(ROOT / "data/agents/round5/9TEU/decisions.md",
                       "3c712ced74c31f09998a401736530b4ce950965b30efc2f842ce770c818cb8c2")
        if (record["mtz_identity"] != "enrollment_exact" or record["enrollment_d_min_angstrom"] != 0.9
                or b"`FOBS,SIGFOBS`; free flags `R-free-flags` (flag value 0)" not in note):
            raise ValueError("Missing 9TEU diagnostic flag convention")
        pins = record["input_sha256"]
        return (checked(cache / "9teu.pdb", pins["model"]), checked(cache / "9teu.mtz", pins["mtz"]),
                ["FOBS", "SIGFOBS", FLAG], 0, "pdb")
    source = json.loads(checked(DATA / "tier_controls_2026-12-23" / (case + ".json"), PINS[case]))
    receipt, data = tiers.prepare(case, cache)
    if (receipt != source or receipt["role"] != "development_only"
            or receipt["declared_resolution_angstrom"] != CASES[case][0]):
        raise ValueError("Rebuilt tier input differs from pinned projection")
    return checked(cache / (case + ".cif"), source["pins"][case + ".cif"]), data, list(tiers.LABELS), 1, "cif"


def atoms(raw, fmt):
    """Build an independent Gemmi census of the exact input, including alternates."""
    if fmt == "pdb":
        model = gemmi.read_pdb_string(raw)
    else:
        model = gemmi.make_structure_from_block(gemmi.cif.read_string(raw).sole_block())
    if len(model) != 1:
        raise ValueError("Expected one model")
    result = {}
    for chain in model[0]:
        for res in chain:
            for atom in res:
                key = (chain.name, res.seqid.num, res.seqid.icode.strip(), res.name, atom.name,
                       atom.altloc.strip("\x00 "), atom.element.name.upper())
                if key in result or atom.element.name == "X":
                    raise ValueError(f"Bad atom identity {key}")
                if atom.element.is_hydrogen:
                    kind = "hydrogen"
                elif res.is_water():
                    kind = "water"
                elif gemmi.find_tabulated_residue(res.name).is_amino_acid() and (
                        res.het_flag == "A" or res.name == "MSE"):
                    kind = "protein"
                else:
                    kind = "other"
                result[key] = kind
    if "protein" not in result.values():
        raise ValueError("Missing protein")
    return result


def variants(case):
    if case != "6LE5":
        return ["fixed"]
    return ["iso-off", "iso-on", "group-off", "group-on"]


def binding(case, variant, inventory):
    if variant not in variants(case):
        raise ValueError("Unknown development profile")
    if case in {"9TEU", "6QX0"}:
        return {"adp_isotropic_selection": "water or element Cl",
                "adp_anisotropic_selection": "not (water or element Cl)"}
    chains = sorted({k[0] for k, v in inventory.items() if v == "protein"})
    if chains != list("AB" if case == "1SAR" else "ABCDEFGH"):
        raise ValueError("Unexpected chains")
    groups = ["chain " + c + (" and not resname SO4" if case == "1SAR" else "") for c in chains]
    group = variant.startswith("group")
    strategy = ["individual_sites", "group_adp" if group else "individual_adp", "tls"]
    result = {"refine_strategy": strategy, "tls_group_selections": groups}
    if case == "1SAR":
        return result | {"adp_isotropic_selection": "all"}
    weights = variant.endswith("-on")
    return result | {
        "t4_adp_mode": "group_adp_plus_tls" if group else "isotropic_plus_tls",
        "adp_selection": "all",
        "t4_weight_optimization_policy": dict.fromkeys(
            ["optimize_xyz_weight", "optimize_adp_weight", "force_optimize_weights"], weights),
    }


def profile(case, variant, inventory):
    d_min, tier = CASES[case]
    params = binding(case, variant, inventory)
    spec = profiles.fixed_profile(d_min, "Arm 3b-refine-only")
    refine = profiles.render_eff(spec, params)
    combined = profiles.render_eff(profiles.fixed_profile(d_min, "Arm 3b-plus-readyset"), params)
    if spec["tier_id"] != tier or not refine.is_complete or refine.ready_set_eff is not None:
        raise ValueError("Incomplete profile")
    if not combined.ready_set_eff or not combined.is_complete:
        raise ValueError("Incomplete ready-set profile")
    if refine.refine_eff != combined.refine_eff:
        raise ValueError("Different refinement assignments between arms")
    expected = dict(spec["known_refine_phil"])
    if tier in {"T1", "T2"}:
        expected[profiles.ADP_ANISO_SELECTION_PHIL_PATH] = params["adp_anisotropic_selection"]
        expected[profiles.ADP_ISO_SELECTION_PHIL_PATH] = params["adp_isotropic_selection"]
    else:
        expected[profiles.REFINE_STRATEGY_PHIL_PATH] = params["refine_strategy"]
        expected[profiles.TLS_SELECTION_PHIL_PATH] = params["tls_group_selections"]
        if variant.startswith("group"):
            expected[profiles.ADP_GROUP_MODE_PHIL_PATH] = "group_selection"
            expected[profiles.ADP_GROUP_SELECTION_PHIL_PATH] = ["all"]
        else:
            expected[profiles.ADP_ISO_SELECTION_PHIL_PATH] = "all"
        for k, v in params.get("t4_weight_optimization_policy", {}).items():
            expected["refinement.target_weights." + k] = v
    return refine.refine_eff, combined.ready_set_eff, expected


def expected_readback(case, requested):
    # T1 and T2 leave strategy to this build. Check its defaults separately
    # without claiming that the renderer requested them explicitly.
    if case in {"9TEU", "6QX0"}:
        return requested | {profiles.REFINE_STRATEGY_PHIL_PATH: [
            "individual_sites", "individual_sites_real_space", "individual_adp", "occupancies",
        ]}
    return requested


def write_json(path, obj):
    with path.open("x") as stream:
        json.dump(obj, stream, allow_nan=False, indent=2)
        stream.write("\n")


def check_installation(directory):
    build = toolchain.phenix_build_evidence()
    write_json(directory / "version.json", build)
    if build["parsed_build"] != toolchain.PHENIX_VERSION:
        raise ValueError("Unverified PHENIX version")
    prefix = Path(build["version_probe"]["resolved_prefix"])
    for path, pin in pilot.SOURCE_ANCHORS.items():
        checked(prefix / pilot.SITE_PACKAGES / path, pin)
    return build["parsed_build"]


def run_native(directory, phase):
    path = Path(__file__).with_name("read_profile_phil_2026_12_23.py")
    run = toolchain.run_logged([toolchain.phenix("phenix.python"), path, phase],
                               directory / (phase + ".log"), cwd=directory, timeout=180)
    run.check_returncode()
    return json.loads((directory / (phase + ".json")).read_bytes())


def verify_selections(inventory, observed, expected):
    """Use exact input keys. An equal count can hide substitutions or overlap."""
    protein = {k for k, v in inventory.items() if v == "protein"}
    reference = {"all": set(inventory),
                 "water": {k for k, v in inventory.items() if v == "water"},
                 "element H or element D": {k for k, v in inventory.items() if v == "hydrogen"}}
    if profiles.ADP_ANISO_SELECTION_PHIL_PATH in expected:
        reference[expected[profiles.ADP_ANISO_SELECTION_PHIL_PATH]] = protein
        reference[expected[profiles.ADP_ISO_SELECTION_PHIL_PATH]] = inventory.keys() - protein
    if reference["element H or element D"]:
        raise ValueError("Profiles require H/D-free input")
    groups = expected.get(profiles.TLS_SELECTION_PHIL_PATH, [])
    chains = sorted({k[0] for k in protein})
    if groups:
        for chain, selection in zip(chains, groups, strict=True):
            reference[selection] = {k for k in protein if k[0] == chain}
    if observed.keys() != reference.keys():
        raise ValueError("Wrong selection names")
    evidence = {}
    for query, keys in reference.items():
        if len(observed[query]) != len(keys) or set(map(tuple, observed[query])) != keys:
            raise ValueError(f"Atom membership changed for {query}")
        digest = sha256(json.dumps(sorted(keys), separators=(",", ":")).encode()).hexdigest()
        evidence[query] = {"atoms": len(keys), "sha256": digest}
    return evidence


def dry_args(fmt, labels, free):
    return ["model." + fmt, "data.mtz", "refine.eff",
            "refinement.dry_run=True", "output.prefix=profile",
            "miller_array.labels.name=" + ",".join(labels[:2]),
            "miller_array.labels.name=" + labels[2],
            "data_manager.fmodel.xray_data.r_free_flags.generate=False",
            "data_manager.fmodel.xray_data.r_free_flags.ignore_r_free_flags=False",
            "data_manager.fmodel.xray_data.r_free_flags.test_flag_value=" + str(free)]


def require_equal(actual, expected):
    # Distinguish the integer test value from a boolean and preserve list order.
    if json.dumps(actual, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True, allow_nan=False):
        raise ValueError(f"Native parameter mismatch: {actual!r} vs {expected!r}")


def guards(fmt, labels, free):
    arrays = [",".join(labels[:2]), labels[2]]
    return {
        "refinement.dry_run": True, "data_manager.fmodel.xray_data.r_free_flags.generate": False,
        "data_manager.fmodel.xray_data.r_free_flags.test_flag_value": free,
        "data_manager.fmodel.xray_data.r_free_flags.ignore_r_free_flags": False,
        "input": {"model": "model." + fmt, "mtz": "data.mtz", "labels": arrays, "user_selected_labels": arrays},
    }


def digest(path):
    data = path.read_bytes()
    if not data:
        raise ValueError(f"Missing artifact {path.name}")
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def unique_match(pattern, text):
    matches = list(re.finditer(pattern, text, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError(f"Missing or repeated native evidence for {pattern}")
    return matches[0].groups()


def check_contact(raw, log):
    """Check the reported water pair from input coordinates and crystal operators."""
    match = unique_match(
        r'nonbonded pdb=" O   HOH A 395 "\s+pdb=" O   HOH A 408 "\s+'
        r'model\s+vdw sym.op.\s+([0-9.]+)\s+[0-9.]+\s+(\S+)', log)
    st = gemmi.make_structure_from_block(gemmi.cif.read_string(raw).sole_block())
    pair = []
    for seq in (395, 408):
        atom, = [a for chain in st[0] if chain.name == "A" for res in chain
                 if res.name == "HOH" and res.seqid.num == seq for a in res if a.name == "O"]
        pair.append(atom)
    op = gemmi.Op(match[1])
    if op.wrap() not in list(st.find_spacegroup().operations()):
        raise ValueError("Operator not in deposited space group")
    xyz = st.cell.fractionalize(pair[1].pos)
    image = gemmi.Op(match[1]).apply_to_xyz([xyz.x, xyz.y, xyz.z])
    distance = pair[0].pos.dist(st.cell.orthogonalize(gemmi.Fractional(*image)))
    if abs(distance - float(match[0])) > 0.0005:
        raise ValueError("Independent check disagrees with logged water distance")
    return {"author_water_oxygen": ["A395", "A408"], "occupancy": [a.occ for a in pair],
            "op_on_second": match[1], "log_angstrom": float(match[0]),
            "gemmi_angstrom": round(distance, 8)}


def diagnostics(case, variant, counts, model, log, geo):
    """Read active flags and counts separately. Disabled modes may list atoms."""
    flags, = unique_match(r"^Refinement flags and selection counts:\n((?:[^\n]+\n)+)(?=\n|\Z)", log)
    # The pinned build lists eight strategies. Match each row exactly once
    # and reject extra rows, including any previously unseen active mode.
    if len(flags.splitlines()) != 8:
        raise ValueError("Unexpected native refinement flag rows")
    sites, = unique_match(r"^  individual_sites += +True \((\d+) atoms\)$", flags)
    unique_match(r"^  torsion_angles += +False \(\d+ atoms\)$", flags)
    unique_match(r"^  rigid_body += +False \(\d+ atoms in \d+ groups\)$", flags)
    unique_match(r"^  group_anomalous += +False$", flags)
    i, iso, aniso = unique_match(r"^  individual_adp += +(True|False) \(iso = (\d+) aniso = (\d+)\)$", flags)
    g, grouped, ng = unique_match(r"^  group_adp += +(True|False) \((\d+) atoms in (\d+) groups\)$", flags)
    t, tls, nt = unique_match(r"^  tls += +(True|False) \((\d+) atoms in (\d+) groups\)$", flags)
    o, occ = unique_match(r"^  occupancies += +(True|False) \((\d+) atoms\)$", flags)
    total = sum(counts.values())
    if int(sites) != total:
        raise ValueError("Unexpected native individual site population")
    # These counts describe the pinned development inputs and build only.
    expected_occ = {"9TEU": 421, "6QX0": 186, "1SAR": 0, "6LE5": 0}[case]
    if (o == "True", int(occ)) != (expected_occ > 0, expected_occ):
        raise ValueError("Unexpected native occupancy population")
    is_group = variant.startswith("group")
    n_aniso = counts["protein"] if case in ("9TEU", "6QX0") else 0
    n_iso = 0 if is_group else total - n_aniso
    tls_groups = {"1SAR": 2, "6LE5": 8}.get(case, 0)
    if ((i == "True", int(iso), int(aniso)) != (not is_group, n_iso, n_aniso)
            or (g == "True") != is_group or (is_group and (int(grouped), int(ng)) != (total, 1))
            or (t == "True", int(tls), int(nt)) != (bool(tls_groups), counts["protein"] if tls_groups else 0, tls_groups)):
        raise ValueError("Unexpected native ADP or TLS population")
    library, = unique_match(r"^  Geometry Restraints Library: (.+)$", log)
    headings = {}
    for line in geo.splitlines():
        entry = re.fullmatch(r"([A-Za-z][^:]+) restraints: (\d+)", line)
        if entry:
            name, value = entry.groups()
            if name in headings:
                raise ValueError("Repeated geometry heading")
            headings[name] = int(value)
    if "Bond | covalent geometry |" not in headings:
        raise ValueError("Missing covalent restraint evidence")
    if case == "6LE5":
        number, = unique_match(r"^Number of torsion NCS restraints: (\d+)$", log)
        if (int(number) <= 0 or headings.get("NCS torsion angle") != int(number)
                or not headings.get("Bond angle | Secondary Structure restraints around h-bond |")):
            raise ValueError("Missing or inconsistent low-resolution restraint evidence")
    return {
        "individual_sites": True, "site_atoms": int(sites),
        "individual_adp": i == "True", "iso": int(iso), "aniso": int(aniso),
        "group_adp": g == "True", "active_group_adp_atoms": int(grouped) if is_group else 0,
        "active_adp_groups": int(ng) if is_group else 0,
        "tls": t == "True", "tls_atoms": int(tls), "tls_groups": int(nt),
        "occupancies": o == "True", "occupancy_atoms": int(occ),
        "geometry_library": library, "geometry_headings": headings,
        "unresolved_non_hydrogen_messages": log.count("Unresolved non-hydrogen "),
        "small_contact_warning": "Warning: very small nonbonded interaction distances." in log,
        "contact_check": check_contact(model, log) if case == "6QX0" else None,
    }


def run_case(directory, case, variant, model, mtz, labels, free, fmt, inventory):
    refine, ready, expected = profile(case, variant, inventory)
    directory.mkdir(exist_ok=False)
    version = check_installation(directory)
    files = {"model." + fmt: model, "data.mtz": mtz, "refine.eff": refine.encode(), "ready.eff": ready.encode()}
    for path, raw in files.items():
        (directory / path).write_bytes(raw)
    queries = ["all", "water", "element H or element D"]
    for key in (profiles.ADP_ANISO_SELECTION_PHIL_PATH, profiles.ADP_ISO_SELECTION_PHIL_PATH):
        if key in expected and expected[key] != "all":
            queries.append(expected[key])
    queries.extend(expected.get(profiles.TLS_SELECTION_PHIL_PATH, []))
    prepare = {profiles.READY_SET_HYDROGENS_PHIL_PATH: True, profiles.READY_SET_LIGANDS_PHIL_PATH: True}
    readback = expected_readback(case, expected)
    write_json(directory / "request.json", {"model": "model." + fmt, "parameters": list(readback),
                                            "ready_set": list(prepare), "queries": queries})
    initial = run_native(directory, "initial")
    require_equal(initial["parameters"], readback)
    require_equal(initial["ready_set"], prepare)
    selection = verify_selections(inventory, initial["atoms"], expected)
    args = dry_args(fmt, labels, free)
    write_json(directory / "invocation.json", args)
    run = toolchain.run_logged([toolchain.phenix("phenix.refine"), *args], directory / "refine.log",
                               cwd=directory, timeout=900)
    run.check_returncode()
    effective = run_native(directory, "effective")["parameters"]
    require_equal(effective, readback | guards(fmt, labels, free))
    log = (directory / "refine.log").read_text()
    if ("Write initial parameters into .eff file" not in log or "Job complete" not in log
            or "Exporting results" in log or any(directory.glob("profile*.pdb"))
            or any(directory.glob("profile*.cif"))):
        raise ValueError("Missing input-only completion or unexpected coordinate output")
    for path, raw in files.items():
        checked(directory / path, sha256(raw).hexdigest())
    publish = {
        "pdb_id": case, "tier": CASES[case][1], "d_min_angstrom": CASES[case][0], "variant": variant,
        "phenix": version, "gemmi": gemmi.__version__, "source_record_sha256": PINS[case],
        "command_arguments": args, "requested": expected, "initial_eff": effective,
        "ready_set_parsed_only": prepare, "selections": selection,
        "input_classes": dict(sorted(Counter(inventory.values()).items())),
        "diagnostics": diagnostics(case, variant, Counter(inventory.values()), model, log,
                                   (directory / "profile_001.geo").read_text()),
        "other_components": dict(sorted(Counter(k[3] for k, v in inventory.items() if v == "other").items())),
        "readiness": {"profile_frozen": False, "ready_set_run": False, "refinement_run": False,
                      "historical_free_membership_verified": False, "study_authorized": False},
        "artifacts": {p: digest(directory / p) for p in [
            *files, "request.json", "initial.json", "effective.json", "profile_001.eff", "profile_001.geo",
            "refine.log", "invocation.json", "version.json",
        ]},
    }
    write_json(directory / "receipt.json", publish)
    require_equal(json.loads((directory / "receipt.json").read_bytes()), publish)
    print("Verified", case, variant, len(inventory), len(selection), digest(directory / "receipt.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=CASES)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--variant", default="fixed")
    args = parser.parse_args()
    model, mtz, labels, free, fmt = inputs(args.case, args.cache)
    inventory = atoms(model, fmt)
    print(args.case, labels, free, len(mtz), Counter(inventory.values()),
          Counter(k[0] for k, v in inventory.items() if v == "protein"),
          Counter(k[3] for k, v in inventory.items() if v == "other"))
    profile(args.case, args.variant, inventory)
    if args.output:
        run_case(args.output.resolve(), args.case, args.variant, model, mtz, labels, free, fmt, inventory)


if __name__ == "__main__":
    main()
