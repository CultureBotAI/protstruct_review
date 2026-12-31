"""Audit #2187 chain mapping and deposited sequence equality, 2026-12-29.

Accept individual local mmCIFs or an initial screen JSON with --controls
and --cache. Print chain-part counts or write sequence evidence for every
positive in that screen. Determine identity without relying on modeled residues.
"""
import argparse
import json
from pathlib import Path

import gemmi

from matched_exact_2026_12_29 import full_sequence, related
from matched_panel_2026_12_29 import Excluded, mapped, residues
from matched_sources_2026_12_29 import ACCESSIONS, CONTROLS, digest, dump


def audit(row, controls, cache):
    ref, pid = row["ref"], row["id"]
    raw = (controls / (ref.lower() + ".cif")).read_bytes()
    partner = (cache / (pid + ".cif")).read_bytes()
    if (digest(raw) != CONTROLS[ref]["input_hashes"]["cif"]
            or digest(partner) != row["sha256"][pid + ".cif"]):
        raise ValueError("Changed coordinate model")
    a, b = [gemmi.cif.read_string(x).sole_block() for x in (raw, partner)]
    result = dict(ref=ref, id=pid, linked=(pid in related(a) or ref in related(b)))
    try:
        seqs = [full_sequence(block, chain)
                for block, chain in zip((a, b), row["match"]["chains"])]
        result.update(lengths=list(map(len, seqs)), equal=seqs[0] == seqs[1],
                      sequence_sha256=[digest(s.encode()) for s in seqs])
    except Excluded as exc:
        result.update(equal=False, reason=str(exc))
    return result


def describe(name):
    block = gemmi.cif.read(str(name)).sole_block()
    mapping = {unp: sorted(mapped(block, unp)) for unp in ACCESSIONS}
    print(block.name, {k: v for k, v in mapping.items() if v},
          [(chain.name, len(residues(chain)), len(chain), str(chain[0].entity_type))
           for chain in gemmi.make_structure_from_block(block)[0]][:8])
    for chain in sorted(set().union(*mapping.values())):
        try:
            seq = full_sequence(block, chain)
            print(chain, len(seq), digest(seq.encode())[:16])
        except Excluded as exc:
            print(chain, str(exc))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*")
    for arg in ("controls", "cache", "screen", "output"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args()
    for file in args.files:
        describe(file)
    if args.screen:
        dump(args.output, [audit(r, args.controls, args.cache)
                           for r in json.loads(args.screen.read_bytes())["attempts"]
                           if r["status"] == "selected"])
