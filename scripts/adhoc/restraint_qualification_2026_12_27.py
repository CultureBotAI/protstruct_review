"""Check saved r3 input interpretation for DQ01–03. Reads files and writes only to stdout."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import gemmi

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adhoc import development_evidence_2026_12_26 as evidence  # noqa: E402
from adhoc import development_profile_choices_2026_12_27 as choices  # noqa: E402
from adhoc import native_profiles_2026_12_23 as profiles  # noqa: E402

COMPONENTS = "ALA ARG ASN ASP CYS GLN GLU GLY HIS HOH ILE LEU LYS MET MSE PHE PRO SER SO4 THR TRP TYR VAL"
LIBRARY_PIN = "ccb4563a4982fe8b8c53bce9307ba4abd1d25f2a683dfc49388fff424e7656c1"
MON_LIB_LIST_PIN = "5134799fbb476209e8770da20885c568f2e15a966e0fdca457a20686cb26857b"
BACKBONE_CB = {"N", "CA", "C", "O", "CB"}
LOOPS = {"bonds": ("bond", 2), "angles": ("angle", 3), "dihedrals": ("tor", 4),
         "chiralities": ("chir", 3), "planarities": ("plane_atom", 1)}


def load_library(root):
    paths = {name: f"geostd/{name[0].lower()}/data_{name}.cif" for name in COMPONENTS.split()}
    paths["CL"] = "mon_lib/c/CL.cif"
    manifest = []
    blocks = {}
    for name, path in sorted(paths.items(), key=lambda pair: pair[1]):
        raw = (root / path).read_bytes()
        manifest.append(f"{sha256(raw).hexdigest()}  {path}\n")
        blocks[name] = gemmi.cif.read_string(raw)["comp_" + name]
    evidence.check_equal(sha256("".join(manifest).encode()).hexdigest(), LIBRARY_PIN, "Dictionary set")
    for entries in choices.CIFS.values():
        for path, digest in entries:
            if f"{digest}  {path}\n" not in manifest:
                raise ValueError(f"Candidate CIF differs from inspected dictionary: {path}")
    mod_list = profiles.checked(root / "mon_lib/list/mon_lib_list.cif", MON_LIB_LIST_PIN)
    blocks["mod_COO"] = gemmi.cif.read_string(mod_list)["mod_COO"]
    return blocks


def monomer_terms(block):
    """Heavy monomer rows. Native planarity warnings count missing plane members individually."""
    elements = dict(block.find("_chem_comp_atom.", ["atom_id", "type_symbol"]))
    heavy = {name for name, element in elements.items() if element.upper() not in {"H", "D"}}
    terms = {}
    for kind, (category, size) in LOOPS.items():
        fields = [f"atom_id_{n}" for n in range(1, size + 1)]
        if kind == "chiralities":
            fields.insert(0, "atom_id_centre")
        elif kind == "planarities":
            fields = ["atom_id"]
        terms[kind] = [tuple(row) for row in block.find("_chem_comp_" + category + ".", fields)
                       if heavy.issuperset(row)]
    return heavy, terms


def peptide_sites(inventory):
    sites = defaultdict(lambda: defaultdict(set))
    for (chain, num, ins, res, atom, alt, _), kind in inventory.items():
        if kind == "protein":
            sites[chain, num, ins, res][alt].add(atom)
    return sites


def missing_terms(sites, blocks, library, bonds):
    """Project each peptide conformer independently. Blank-alt atoms occur in every conformer."""
    templates = {res: monomer_terms(library[res]) for *_, res in sites}
    chain_alts = defaultdict(set)
    for site, alts in sites.items():
        chain_alts[site[0]].update(alts)
    contexts = ((chain, alt) for chain, alts in chain_alts.items() for alt in (alts - {""} or {""}))
    totals = {}
    expected_warnings = {}
    details = []
    skipped = []
    realized = set()
    for chain, alt in sorted(contexts):
        modeled = 0
        counts = Counter()
        for (ch, num, ins, res), alts in sorted(sites.items()):
            if ch != chain:
                continue
            atoms = alts.get("", set()) | alts.get(alt, set())
            if not atoms:
                skipped.append([ch, num, ins, res, alt])
                continue
            modeled += 1
            heavy, terms = templates[res]
            for pair in terms["bonds"]:
                if atoms.issuperset(pair):
                    keys = tuple((ch, num, ins, res, atom, alt if atom in alts.get(alt, ()) else "")
                                 for atom in pair)
                    realized.add(min(keys, keys[::-1]))
            missing = heavy - atoms
            if missing:
                lost = {kind: [row for row in rows if missing.intersection(row)] for kind, rows in terms.items()}
                counts.update({kind: len(rows) for kind, rows in lost.items() if rows})
                details.append({"site": [ch, num, ins, res, alt], "missing": sorted(missing), "terms": lost})
        totals[chain + "/" + alt] = dict(counts)
        if counts:
            expected_warnings[chain, alt] = modeled, counts
    for block in blocks:
        scope = block["chain"], block["conformer"]
        if scope not in expected_warnings:
            raise ValueError(f"Unexpected peptide warning context {scope}")
        modeled, counts = expected_warnings.pop(scope)
        evidence.check_equal(modeled, block["peptide_residues"], f"{scope} residue population")
        evidence.check_equal(counts, block["reported_counts"], f"{scope} non-H monomer terms")
    if expected_warnings:
        raise ValueError(f"Missing peptide warning context {min(expected_warnings)}")
    if realized - bonds.keys():
        raise ValueError(f"Missing covalent proxy for modeled atoms: {min(realized - bonds.keys())}")
    same_residue = {key for key in bonds if key[0][:4] == key[1][:4] and key[0][:4] in sites}
    additional = [{"atoms": key, "ideal_angstrom": bonds[key][0], "sigma_angstrom": bonds[key][1]}
                  for key in sorted(same_residue - realized)]
    return details, {"non_H_terms_with_missing_atoms": totals, "unmodified_template_bonds_in_geo": len(realized),
                     "same_residue_bonds_in_geo": len(same_residue), "additional_same_residue_bonds": additional,
                     "residues_absent_in_conformer": skipped}


def check_terminal_coo(additional, modification):
    fields = "mod_id function atom_id_1 atom_id_2 new_value_dist new_value_dist_esd".split()
    expected = []
    for mod, action, a, b, ideal, sigma in modification.find("_chem_mod_bond.", fields):
        if (mod, action) == ("COO", "add") and {a, b} == {"C", "OXT"}:
            atoms = tuple(("A", 132, "", "ARG", name, "") for name in sorted((a, b)))
            expected.append({"atoms": atoms, "ideal_angstrom": float(ideal), "sigma_angstrom": float(sigma)})
    evidence.check_equal(len(expected), 1, "COO C–OXT bond addition in modification dictionary")
    evidence.check_equal(additional, expected, "Additional 9TEU same-residue bond at Arg A132")


def check_truncations(raw, sites, details):
    block = gemmi.cif.read_string(raw).sole_block()
    columns = ["auth_asym_id", "auth_seq_id", "PDB_ins_code", "auth_comp_id", "auth_atom_id", "label_alt_id",
               "PDB_model_num", "polymer_flag", "occupancy_flag"]
    deposited = []
    for ch, num, ins, res, atom, alt, model, polymer, flag in block.find("_pdbx_unobs_or_zero_occ_atoms.", columns):
        if (ins, alt, model, polymer, flag) != ("?", "?", "1", "Y", "1"):
            raise ValueError("Unexpected atom annotation context")
        deposited.append((ch, int(num), "", res, "", atom))
    inferred = []
    for row in details:
        if sites[tuple(row["site"][:4])] != {"": BACKBONE_CB}:
            raise ValueError("Incomplete residue differs from truncation pattern")
        inferred.extend((*row["site"], atom) for atom in row["missing"])
    evidence.check_equal(sorted(inferred), sorted(deposited), "Exact deposited missing atom identities")


def geo_proxies(geo, kind, size):
    """Read all covalent entries of this kind, including positive controls outside the cited sites."""
    label = {"bond": "Bond", "angle": "Bond angle"}[kind] + " | covalent geometry | restraints: "
    _, section = geo.split(label)
    heading, body = section.split("\n", 1)
    lines = body.partition("\n\n")[0].splitlines()
    count = int(heading)
    stride = size + 2
    if lines[0] != "Sorted by residual:" or len(lines) != 1 + count * stride:
        raise ValueError("Incomplete covalent geometry table")
    proxies = {}
    for start in range(1, len(lines), stride):
        atoms = []
        for index, line in enumerate(lines[start:start + size]):
            prefix = kind + " " if index == 0 else ""
            match = re.fullmatch(r'\s*' + prefix + r'pdb="(.{15})"(?: segid="[^"]*")?', line)
            if not match:
                raise ValueError(f"Unexpected {kind} atom label {line!r}")
            name = match[1]
            atoms.append((name[9], int(name[10:14]), name[14].strip(), name[5:8].strip(),
                          name[:4].strip(), name[4].strip()))
        key = min(tuple(atoms), tuple(reversed(atoms)))
        if key in proxies or lines[start + size].split()[:4] != ["ideal", "model", "delta", "sigma"]:
            raise ValueError("Duplicate covalent proxy or unknown columns")
        values = lines[start + size + 1].split()
        proxies[key] = (float(values[0]), float(values[3]))
    return proxies


def sulfate(geo, library):
    for kind, size, value in (("bond", 2, "value_dist"), ("angle", 3, "value_angle")):
        fields = [f"atom_id_{n}" for n in range(1, size + 1)] + [value, value + "_esd"]
        expected = {}
        for *names, ideal, sigma in library["SO4"].find(f"_chem_comp_{kind}.", fields):
            for ch in "AB":
                keys = tuple((ch, 97, "", "SO4", name, "") for name in names)
                expected[min(keys, keys[::-1])] = float(ideal), float(sigma)
        observed = {k: v for k, v in geo_proxies(geo, kind, size).items() if any(a[3] == "SO4" for a in k)}
        if len(expected) != {"bond": 8, "angle": 12}[kind] or observed != expected:
            raise ValueError(f"Sulfate {kind} keys, ideal or sigma differ")


def check_water(geo, log, model):
    block = gemmi.cif.read_string(model).sole_block()
    fields = "auth_asym_id auth_seq_id auth_comp_id auth_atom_id label_alt_id occupancy".split()
    sites = [tuple(row) for row in block.find("_atom_site.", fields)
             if row[0] == "A" and row[1] in {"395", "408"}]
    evidence.check_equal(sorted(sites), [("A", n, "HOH", "O", ".", "0.50") for n in ("395", "408")],
                         "Input water oxygen identities and occupancies")
    pair = ('nonbonded pdb=" O   HOH A 395 "\n' + r'\s+pdb=" O   HOH A 408 "\n'
            + r'\s+model\s+vdw sym\.op\.\n\s+(\S+)\s+(\S+)\s+(\S+)')
    for source in (geo, log):
        evidence.check_equal(re.findall(pair, source), [("0.391", "3.040", "y+1/2,-x-1/2,z+1/4")],
                             "Water pair and symmetry operator")


def initial_weights(eff, variant):
    weights, = re.findall(r'^  target_weights \{\n(.*?)^  \}', eff, re.M | re.S)
    optimize = variant == "fixed" or variant.endswith("-on")
    expected = {"optimize_xyz_weight": optimize, "optimize_adp_weight": optimize,
                "force_optimize_weights": variant.endswith("-on")}
    defaults = {"fix_wxc": "None", "fix_wxu": "None", "wxc_scale": "0.5", "wxu_scale": "1", "r_free_only": "False"}
    for key, value in (expected | defaults).items():
        evidence.check_equal(re.findall(rf'^    {key} = (\S+)$', weights, re.M), [str(value)], key)
    return expected


def peptide_links(bonds):
    links = []
    for a, b in bonds:
        if (a[:4], b[:4]) in [(("A", 111, "", "GLU"), ("A", 112, "", "LYS")),
                              (("A", 112, "", "LYS"), ("A", 113, "", "TYR"))]:
            links.append([a[1], a[4], a[5], b[1], b[4], b[5]])
    expected = [[111, "C", "A", 112, "N", "A"], [112, "C", "A", 113, "N", ""],
                [112, "C", "C", 113, "N", ""]]
    evidence.check_equal(sorted(links), expected, "Dry-run peptide bonds across A112")
    return sorted(links)


def replay(case, root, library, verbose):
    tier = profiles.CASES[case][1].lower()
    model = "model.pdb" if case in ("9TEU", "1SAR") else "model.cif"
    result = {}
    shared = None
    for variant in profiles.variants(case):
        name = f"{case}-{variant}.json"
        run = tier + ("-" + variant if case == "6LE5" else "") + "-r3"
        row, files = evidence.checked_run(root, run, "receipt.json",
            profiles.DATA / "native_profiles_2026-12-23" / name, evidence.PROFILE_PINS[name],
            [model, "initial.json", "effective.json", "refine.log", "profile_001.geo", "profile_001.eff",
             "refine.eff", "ready.eff"])
        inventory = profiles.atoms(files[model], model[-3:])
        selections = profiles.verify_selections(inventory, json.loads(files["initial.json"])["atoms"], row["requested"])
        evidence.check_equal(selections, row["selections"], "Native atom membership")
        effective = json.loads(files["effective.json"])["parameters"]
        evidence.check_equal(effective, row["initial_eff"], "Native initial readback")
        eff = files["profile_001.eff"].decode()
        data_manager, = re.findall(r'^data_manager \{\n(.*?)^\}', eff, re.M | re.S)
        evidence.check_equal(re.findall(r'^  restraint_files = (.+)$', data_manager, re.M), ["None"],
                             "Explicit native restraint files")
        result[variant] = {"profile_sha256": evidence.PROFILE_PINS[name], "weight_flags": initial_weights(eff, variant)}
        if verbose:
            result[variant].update(refine=choices.assignments(files["refine.eff"].decode()),
                                   ready_set=choices.assignments(files["ready.eff"].decode()),
                                   initial_atom_selections=selections)
        log = files["refine.log"].decode()
        blocks = evidence.warning_contexts(log, row["diagnostics"]["unresolved_non_hydrogen_messages"])
        binding = [row["artifacts"][k]["sha256"] for k in (model, "data.mtz", "profile_001.geo")]
        if shared is not None:
            evidence.check_equal([binding, blocks], shared, "Common model, data, geometry and warning blocks")
            continue
        shared = [binding, blocks]
        geo = files["profile_001.geo"].decode()
        result.update(model_sha256=binding[0], mtz_sha256=binding[1], geo_sha256=binding[2])
        sites = peptide_sites(inventory)
        bonds = geo_proxies(geo, "bond", 2)
        details, summary = missing_terms(sites, blocks, library, bonds)
        result.update(summary)
        if verbose:
            result["dictionary_rows_with_absent_atoms"] = details
        if case == "6LE5":
            check_truncations(files[model], sites, details)
            result["truncated_residues"] = len(details)
            result["truncated_MSE"] = [row["site"] for row in details if row["site"][3] == "MSE"]
        if case == "9TEU":
            check_terminal_coo(summary["additional_same_residue_bonds"], library["mod_COO"])
            result["peptide_bonds_at_112"] = peptide_links(bonds)
        if case == "1SAR":
            sulfate(geo, library)
            result["SO4_dictionary_matched"] = {"bonds": 8, "angles": 12}
        if case == "6QX0":
            check_water(geo, log, files[model])
            result["water_pair"] = row["diagnostics"]["contact_check"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles", type=Path, required=True, help="Saved December 23 r3 run directories")
    parser.add_argument("--chem-data", type=Path, required=True, help="Installed 2.0-5936 chem_data directory")
    parser.add_argument("--case", required=True, choices=profiles.CASES)
    parser.add_argument("--details", action="store_true", help="Include fixed PHIL, atom memberships and missing terms")
    args = parser.parse_args()
    print(json.dumps(replay(args.case, args.profiles, load_library(args.chem_data), args.details),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
