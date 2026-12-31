"""Screen matched X-ray examples for #2187, 2026-12-29.

Read pinned Round 2 reference models and reports plus private PDBe and PDB
snapshots. Emit selection evidence and a Markdown table. No refinement.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

from Bio.Align import PairwiseAligner
import gemmi
import numpy as np

from matched_sources_2026_12_29 import (
    CONTROLS, FAMILIES, digest, discover, dump, files, source, xml,
)


class Excluded(Exception):
    """An explicit scientific exclusion. Input failures stop the run."""


def require(test, reason):
    if not test:
        raise Excluded(reason)


def number(text):
    if text in (None, "", ".", "?", "NotAvailable"):
        return None
    x = gemmi.cif.as_number(str(text))
    return x if math.isfinite(x) else None


def field(block, name):
    return gemmi.cif.as_string(block.find_value(name) or "?")


def mapped(block, unp):
    refs = {r.str(0) for r in block.find("_struct_ref.", ["id", "db_name", "pdbx_db_accession"])
            if r.str(1) == "UNP" and r.str(2) == unp}
    return {chain.strip() for r in block.find("_struct_ref_seq.", ["ref_id", "pdbx_strand_id"])
            if r.str(0) in refs for chain in r.str(1).split(",")}


def residues(chain):
    points = {}
    for residue in chain:
        aa = gemmi.find_tabulated_residue(residue.name)
        if not aa.is_amino_acid() or residue.entity_type != gemmi.EntityType.Polymer:
            continue
        for atom in residue:
            if atom.name != "CA" or atom.element.name != "C" or atom.occ <= 0:
                continue
            pos = (str(residue.seqid.num), residue.seqid.icode.strip())
            choice = (-atom.occ, atom.altloc, residue.name)
            if pos not in points or choice < points[pos][0]:
                points[pos] = (choice, aa.one_letter_code.upper(), list(atom.pos),
                               residue.label_seq)
    return points


def model(pid, unp, raw, report, ref=False):
    block = gemmi.cif.read_string(raw).sole_block()
    if field(block, "_entry.id").upper() != pid:
        raise ValueError("Coordinate identity")
    entry = report.find("Entry")
    if entry.get("pdbid", "").upper() != pid:
        raise ValueError("Report identity")
    require(field(block, "_exptl.method").upper() == "X-RAY DIFFRACTION", "method")
    res = number(field(block, "_refine.ls_d_res_high"))
    reported = number(entry.get("PDB-resolution"))
    require(res and reported and abs(res - reported) <= .011, "resolution mismatch")
    require(0 < res <= 1 if ref else 1.1 <= res <= 3.5, "resolution limit")
    free = number(field(block, "_refine.ls_R_factor_R_free"))
    if not ref:
        require(free and 0 < free < 1, "missing free R")
    structure = gemmi.make_structure_from_block(block)
    require(len(structure) == 1, "multiple models")
    structure.merge_chain_parts()
    ids = mapped(block, unp)
    chains = {c.name: residues(c) for c in structure[0] if c.name in ids}
    require(any(chains.values()), "no modeled UniProt chain")
    context = {"id": pid, "resolution": res, "free": free,
               "space_group": structure.spacegroup_hm,
               "nonpolymer": sorted({r.name for c in structure[0] for r in c
                                      if r.entity_type == gemmi.EntityType.NonPolymer}),
               "header_free_count": number(field(block, "_refine.ls_number_reflns_R_free")),
               "mutations": sorted({gemmi.cif.as_string(v)
                                    for v in block.find_values("_entity.pdbx_mutation")
                                    if gemmi.cif.as_string(v)})}
    return context, chains, structure


def fit(a, b):
    a = a - a.mean(axis=0)
    b = b - b.mean(axis=0)
    u, _, vt = np.linalg.svd(a.T @ b)
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    return float(np.sqrt(np.mean(np.sum((a @ u @ vt - b)**2, axis=1))))


def best_pair(left, right):
    aligner = PairwiseAligner(mode="global", match_score=2, mismatch_score=-1,
                              open_gap_score=-5, extend_gap_score=-.5)
    eligible = []
    for ca, a in left.items():
        for cb, b in right.items():
            if min(len(a), len(b)) < 40:
                continue
            sa, sb = ("".join(x[1] for x in c.values()) for c in (a, b))
            i, j = aligner.align(sa, sb)[0].indices
            keep = (i >= 0) & (j >= 0)
            i, j = i[keep], j[keep]
            n = len(i)
            if n < 40 or n / max(len(a), len(b)) < .8:
                continue
            same = sum(sa[x] == sb[y] and sa[x] in "ACDEFGHIKLMNPQRSTVWY"
                       for x, y in zip(i, j))
            if same / n < .9:
                continue
            x, y = (np.array([v[2] for v in c.values()]) for c in (a, b))
            rmsd = fit(x[i], y[j])
            if not rmsd <= 3:
                continue
            eligible.append(((-n, -same, rmsd, ca, cb),
                             dict(chains=[ca, cb], aligned=n, identical=same,
                                  lengths=[len(a), len(b)], rmsd=round(rmsd, 5))))
    require(eligible, "alignment or RMSD")
    return min(eligible, key=lambda x: x[0])[1]


def flags(report, chain, points):
    entry = report.find("Entry")
    metrics = ("clashscore", "percent-rama-outliers", "percent-rota-outliers",
               "percent-RSRZ-outliers", "DCC_Rfree")
    percentiles = {k: x for k in metrics
                   if (x := number(entry.get("relative-percentile-" + k))) is not None
                   and 0 <= x <= 100}
    require(any(x <= 25 for x in percentiles.values()), "no low relative percentile")
    sites = []
    for r in report.iter("ModelledSubgroup"):
        pos = (r.get("resnum"), r.get("icode", "").strip())
        if (r.get("chain") != chain or r.get("model", "1") != "1" or pos not in points
                or points[pos][0][2] != r.get("resname")):
            continue
        name = r.get("resname") + "".join(pos) + r.get("altcode", "").strip()
        rsrz = number(r.get("rsrz"))
        if rsrz is not None and rsrz > 2:
            sites.append((0, -rsrz, name, "RSRZ"))
        if r.get("rama") == "OUTLIER":
            sites.append((1, 0, name, "Ramachandran outlier"))
        for c in r.findall("clash"):
            mag = number(c.get("clashmag"))
            if mag is not None and mag >= .4:
                sites.append((2, -mag, name, "clash Å"))
    require(sites, "no local flag on selected chain")
    _, negative, name, kind = min(sites)
    return dict(percentiles=percentiles, residue=name, local=kind,
                value=-negative if negative else None)


def reflections(raw, structure, header):
    doc = gemmi.cif.read_string(raw)
    require(len(doc) == 1, "ambiguous reflection blocks")
    block = doc[0]
    if block.name.upper().split("_")[0] not in {header["id"], "R" + header["id"] + "SF"}:
        raise ValueError("Reflection identity")
    cell = gemmi.UnitCell(*(number(field(block, "_cell." + k))
                            for k in ("length_a", "length_b", "length_c",
                                      "angle_alpha", "angle_beta", "angle_gamma")))
    group = gemmi.find_spacegroup_by_name(field(block, "_symmetry.space_group_name_H-M")
                                         or field(block, "_space_group.name_H-M_alt"))
    require(group and group == structure.find_spacegroup() and
            cell.is_similar(structure.cell, .001, .1), "cell or space group")
    for obs, sigma in (("F_meas_au", "F_meas_sigma_au"), ("intensity_meas", "intensity_sigma")):
        rows = block.find("_refln.", ["index_h", "index_k", "index_l", "status", obs, sigma])
        if not rows:
            continue
        counts = Counter()
        seen = set()
        for row in rows:
            status = row.str(3)
            val, sd = number(row[4]), number(row[5])
            if status not in ("o", "f") or val is None or sd is None or sd <= 0:
                continue
            key = tuple(int(row[i]) for i in range(3))
            require(key not in seen and key != (0, 0, 0), "duplicate or zero index")
            seen.add(key)
            counts[status] += 1
        if counts["f"] and counts["o"]:
            total = header["header_free_count"]
            return dict(column=obs, rows=len(rows), work=counts["o"], free=counts["f"],
                        delta=None if total is None else int(counts["f"] - total))
    raise Excluded("no usable observed work and free rows")


def evaluate(cache, controls, ref, pid, unp, acquire, row):
    reference = ref.lower()
    model_bytes = (controls / (reference + ".cif")).read_bytes()
    report_bytes = (controls / (reference + "_validation.xml")).read_bytes()
    pins = CONTROLS[ref]["input_hashes"]
    if digest(model_bytes) != pins["cif"] or digest(report_bytes) != pins["validation_xml"]:
        raise ValueError("Changed reference evidence")
    left, a, _ = model(ref, unp, model_bytes, xml(report_bytes), True)
    descriptors = list(files(pid))
    raw = source(cache, descriptors[0], acquire)
    row["sha256"] = {descriptors[0][0]: digest(raw)}
    block = gemmi.cif.read_string(raw).sole_block()
    require(field(block, "_pdbx_database_status.status_code_sf") == "REL",
            "no released structure factors indicated in model")
    sf, gz = [source(cache, d, acquire) for d in descriptors[1:]]
    row["sha256"].update({d[0]: digest(data) for d, data in zip(descriptors[1:], (sf, gz))})
    report = xml(gz)
    right, b, structure = model(pid, unp, raw, report)
    row.update(reference=left, partner=right)
    match = best_pair(a, b)
    row["match"] = match
    chain = match["chains"][1]
    row["flags"] = flags(report, chain, b[chain])
    row["reflections"] = reflections(sf, structure, right)


def run(cache, controls, query, acquire, limit):
    log = []
    selected = set()
    for ref, unp, protein in FAMILIES:
        for candidate in query["shortlists"][ref]:
            pid = candidate["id"]
            row = dict(ref=ref, id=pid, uniprot=unp, protein=protein)
            try:
                require(pid not in selected, "already paired")
                evaluate(cache, controls, ref, pid, unp, acquire, row)
                row["status"] = "selected"
                selected.add(pid)
            except Excluded as exc:
                row["status"] = str(exc)
            log.append(row)
            print(ref, pid, row["status"], len(selected), flush=True)
            if limit == len(log) or len(selected) == 10:
                return log
            if pid in selected and row["status"] == "selected":
                break
    return log


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("controls", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, choices=range(1, 71))
    parser.add_argument("--acquire", action="store_true")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    query = discover(args.cache, False)
    if args.plan:
        print(json.dumps(query["shortlists"], indent=1))
        return
    log = run(args.cache, args.controls, query, args.acquire, args.limit)
    dump(args.output, {"discovery": query, "attempts": log})


if __name__ == "__main__":
    main()
