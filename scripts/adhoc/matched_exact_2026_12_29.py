"""Select exact-sequence pairs for #2187, 2026-12-29.

Use the second PDBe snapshot and the same local PDB evidence as the initial
screen. Write ranked candidates, exclusions, full-sequence hashes and matches.
"""
import argparse
import math
from pathlib import Path
import re

import gemmi

from matched_panel_2026_12_29 import (
    Excluded, best_pair, field, flags, model, reflections, require,
)
from matched_sources_2026_12_29 import (
    ACCESSIONS, CONTROLS, EXACT_FILE, EXCLUDE, FAMILIES, digest, dump, files,
    response, source, xml,
)

ORIGINAL = {unp: ref for ref, unp, _ in FAMILIES}
NAMES = {unp: name for _, unp, name in FAMILIES}
AA = "ACDEFGHIKLMNPQRSTVWY"


def shortlist(docs, unp, depth=5):
    references = {}
    partners = []
    for item in docs:
        seq = item.get("molecule_sequence", "")
        if unp not in item.get("uniprot_accession", []) or not re.fullmatch(f"[{AA}]{{40,}}", seq):
            continue
        pid = item["pdb_id"].upper()
        if pid in EXCLUDE and pid != ORIGINAL.get(unp):
            continue
        res, free = item["resolution"], item["r_free"]
        if not .001 <= free <= .99:
            continue
        if .1 <= res <= 1:
            key = (pid != ORIGINAL.get(unp), res, free, pid)
            references[seq] = min(key, references.get(seq, key))
        elif 1.5 <= res <= 3.5:
            quality = item.get("model_quality")
            if quality is not None and math.isfinite(quality) and quality >= 0 and pid not in EXCLUDE:
                partners.append((quality, -free, pid, seq, item.get("molecule_name", [unp])[0]))
    seen = set()
    for quality, free, pid, seq, name in sorted(partners):
        if seq in references and pid not in seen and len(seen) < depth:
            seen.add(pid)
            yield dict(ref=references[seq][-1], id=pid, uniprot=unp, protein=NAMES.get(unp, name),
                       length=len(seq), sequence_sha256=digest(seq.encode()), quality=quality,
                       pdbe_free=-free)


def full_sequence(block, chain):
    table = block.find("_entity_poly.", ["entity_id", "pdbx_strand_id", "type",
                                         "pdbx_seq_one_letter_code_can"])
    entities = [(r.str(0), "".join(r.str(3).split())) for r in table
                if r.str(2) == "polypeptide(L)" and chain in r.str(1).replace(" ", "").split(",")]
    require(len(entities) == 1, "ambiguous polymer")
    entity, canonical = entities[0]
    seq = []
    for r in block.find("_entity_poly_seq.", ["entity_id", "num", "mon_id", "hetero"]):
        if r.str(0) == entity:
            aa = gemmi.find_tabulated_residue(r.str(2))
            require(r.str(3).lower() == "n" and int(r.str(1)) == len(seq) + 1
                    and aa.is_amino_acid() and aa.one_letter_code in AA, "nonstandard sequence")
            seq.append(aa.one_letter_code)
    require(seq and "".join(seq) == canonical, "inconsistent complete sequence")
    return canonical


def related(block):
    return {r.str(1).upper() for r in block.find("_pdbx_database_related.", ["db_name", "db_id"])
            if r.str(0).upper() == "PDB"}


def evaluate(cache, controls, item, row, acquire):
    ref, pid, unp = item["ref"], item["id"], item["uniprot"]
    hashes = row["sha256"] = {}

    def read(desc):
        data = source(cache, desc, acquire)
        hashes[desc[0]] = digest(data)
        return data

    desc, sf_desc, validation = files(pid)
    raw = read(desc)
    pb = gemmi.cif.read_string(raw).sole_block()
    require(field(pb, "_pdbx_database_status.status_code_sf") == "REL",
            "no released structure factors indicated in model")
    if ref in CONTROLS:
        pins = CONTROLS[ref]["input_hashes"]
        coord = (controls / (ref.lower() + ".cif")).read_bytes()
        report = (controls / (ref.lower() + "_validation.xml")).read_bytes()
        if digest(coord) != pins["cif"] or digest(report) != pins["validation_xml"]:
            raise ValueError("Reference hash mismatch")
    else:
        model_desc, _, report_desc = files(ref)
        coord, report = read(model_desc), read(report_desc)
    rb = gemmi.cif.read_string(coord).sole_block()
    require(pid not in related(rb) and ref not in related(pb), "linked PDB entries")
    left, a, _ = model(ref, unp, coord, xml(report), True)
    validation_tree = xml(read(validation))
    right, b, structure = model(pid, unp, raw, validation_tree)
    row.update(reference=left, partner=right)
    require(right["resolution"] >= 1.50 and right["resolution"] - left["resolution"] >= .5,
            "resolution separation")
    seqs = []
    for block, chains in ((rb, a), (pb, b)):
        for name in list(chains):
            try:
                sequence = full_sequence(block, name)
                require(len(sequence) == item["length"]
                        and digest(sequence.encode()) == item["sequence_sha256"], "sequence")
                seqs.append(sequence)
            except Excluded:
                del chains[name]
        require(chains, "no exact full construct on mapped chain")
    require(len(set(seqs)) == 1, "sequence disagreement")
    match = best_pair(a, b)
    row["match"] = match
    require(match["aligned"] == match["identical"], "observed alignment mismatch")
    chain = match["chains"][1]
    row["flags"] = flags(validation_tree, chain, b[chain])
    row["reflections"] = reflections(read(sf_desc), structure, right)


def run(cache, controls, pools, limit, acquire, initial=()):
    used = {i[k] for i in initial for k in ('ref', 'id')}
    count = sum(i["uniprot"] != "P00766" for i in initial)
    attempts = []
    for unp in ACCESSIONS:
        for item in pools[unp]:
            ids = {item["ref"], item["id"]}
            row = item.copy()
            try:
                require(len(ids) == 2 and not ids.intersection(used), "already paired")
                evaluate(cache, controls, item, row, acquire)
                row["status"] = "selected"
                used.update(ids)
                count += 1
            except Excluded as exc:
                row["status"] = str(exc)
            attempts.append(row)
            print(row["ref"], row["id"], row["status"], count, flush=True)
            if len(attempts) == limit or count == 10:
                return attempts
            if row["status"] == "selected":
                break
    return attempts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("controls", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, choices=range(1, 61), default=60)
    parser.add_argument("--reserve", action="store_true")
    parser.add_argument("--acquire", action="store_true")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    raw = source(args.cache, EXACT_FILE, False)
    docs = response(raw)["docs"]
    pools = {u: list(shortlist(docs, u)) for u in ACCESSIONS}
    initial = []
    if args.reserve:
        previous = run(args.cache, args.controls, pools, 60, False)
        initial = [i for i in previous if i["status"] == "selected"]
        skip = {"P00766"} | {i["uniprot"] for i in initial}
        pools = {u: [] if u in skip else list(shortlist(docs, u, 20))[5:] for u in ACCESSIONS}
    if args.plan:
        for u, items in pools.items():
            if items:
                print(u, " ".join(i["ref"] + "/" + i["id"] for i in items))
        return
    log = run(args.cache, args.controls, pools, args.limit, args.acquire, initial)
    dump(args.output, {"discovery": {"rows": len(docs), "url": EXACT_FILE[2],
                                    "sha256": digest(raw), "shortlists": pools},
                       "attempts": log})


if __name__ == "__main__":
    main()
