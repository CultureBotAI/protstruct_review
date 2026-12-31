"""Build the #2187 teaching panel on 2026-12-30.

Read three offline screens and the original coordinate/report evidence. Verify
the displayed sequences, including each processed chymotrypsin chain, and emit
a TSV for readers and a line-oriented audit trail for replay.
"""
import argparse
import csv
import io
import json
from pathlib import Path

import gemmi
import numpy as np

from matched_panel_2026_12_29 import fit, mapped, residues

from matched_exact_2026_12_29 import full_sequence, related
from matched_sources_2026_12_29 import CONTROLS, EXCLUDE, digest, files, response, save

TRACKS = ["screen", "exact", "reserve"]
FIELDS = ("set protein uniprot reference ref_chain ref_A partner partner_chain partner_A "
          "gap_A sequence_lengths aligned identical observed_ref observed_partner rmsd_A "
          "lowest_metric percentile residue flag value R_free work free header_free delta "
          "observation partner_model validation reflections").split()


def check(condition, label):
    if not condition:
        raise ValueError(label)


def selected(screens):
    for track in ("exact", "reserve", "screen"):
        for r in screens[track]["attempts"]:
            if r["status"] == "selected":
                if r["id"] in ("1CBW", "5HJE"):
                    yield "supplement", r
                elif track != "screen":
                    yield "primary", r


def common_fit(seq, a, b):
    """Independently fit the intersection of label_seq_id, without string alignment."""
    arrays = []
    for points in (a, b):
        ids = {}
        for _, letter, xyz, index in points.values():
            check(index and 1 <= index <= len(seq) and seq[index - 1] == letter
                  and index not in ids, "ambiguous or inconsistent observed sequence")
            ids[index] = xyz
        arrays.append(ids)
    shared = sorted(arrays[0].keys() & arrays[1].keys())
    check(len(shared) >= max(40, .8 * max(len(a), len(b))), "insufficient common positions")
    xyz = [np.array([coords[i] for i in shared]) for coords in arrays]
    return {"count": len(shared), "rmsd": round(fit(*xyz), 5),
            "positions_sha256": digest(",".join(map(str, shared)).encode())}


def chain_evidence(block, pid, unp, chain):
    mapped_ids = mapped(block, unp)
    check(chain in mapped_ids, "missing target mapping")
    chains = {i: full_sequence(block, i) for i in sorted(mapped_ids)}
    if pid in ("5R43", "1CBW"):
        # The identical 13-residue peptide carries a different cross-reference.
        groups = {"5R43": [("A",), ("B",), ("C",)],
                  "1CBW": [("A", "F"), ("B", "G"), ("C", "H")]}[pid]
        target = groups if pid == "5R43" else groups[1:]
        check(unp == "P00766" and mapped_ids == set().union(*target), "processed target mapping")
        if pid == "1CBW":
            check(mapped(block, "P00767") == set(groups[0]), "short peptide mapping")
        for copies in groups:
            check(len({full_sequence(block, c) for c in copies}) == 1,
                  "inconsistent processed copies")
    else:
        check(len(set(chains.values())) == 1, "mixed mapped constructs")
    structure = gemmi.make_structure_from_block(block)
    structure.merge_chain_parts()
    return residues(structure[0][chain])


def sequence_check(row, controls, cache):
    ref, pid = row["ref"], row["id"]
    blocks = []
    for code in (ref, pid):
        if code in CONTROLS:
            path, expected = controls / (code.lower() + ".cif"), CONTROLS[code]["input_hashes"]["cif"]
        else:
            path, expected = cache / (code + ".cif"), row["sha256"][code + ".cif"]
        data = path.read_bytes()
        check(digest(data) == expected, f"{code} coordinate digest")
        blocks.append(gemmi.cif.read_string(data).sole_block())
    a, b = blocks
    check(pid not in related(a) and ref not in related(b), "linked deposits")
    ca, cb = row["match"]["chains"]
    points = [chain_evidence(block, code, row["uniprot"], chain)
              for block, code, chain in ((a, ref, ca), (b, pid, cb))]
    # A and B are extra sequence checks only. C supplied the scored geometry.
    pairs = [("A", "A"), ("B", "B"), ("C", "C")] if pid == "1CBW" else [(ca, cb)]
    records = []
    for left, right in pairs:
        seq = full_sequence(a, left)
        check(seq == full_sequence(b, right), f"{ref}/{pid} sequence {left}/{right}")
        sha = digest(seq.encode())
        if (left, right) == (ca, cb) and "sequence_sha256" in row:
            check(sha == row["sequence_sha256"], "PDBe sequence mismatch")
        item = dict(chains=[left, right], length=len(seq), sha256=sha)
        if (left, right) == (ca, cb):
            item["common"] = common_fit(seq, *points)
        records.append(item)
    check([ca, cb] in [r["chains"] for r in records], "missing scored chain")
    return records


def table(screens, controls, cache, published=None):
    out = io.StringIO()
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(FIELDS)
    evidence = []
    used, proteins = set(), set()
    for group, r in sorted(selected(screens), key=lambda x: x[0]):
        ref, pid, protein = r["ref"], r["id"], r["uniprot"]
        check(len({ref, pid}) == 2 and not used.intersection({ref, pid})
              and pid not in EXCLUDE and protein not in proteins, "reused or reserved")
        used.update([ref, pid])
        proteins.add(protein)
        seqs = (sequence_check(r, controls, cache) if published is None
                else published[pid]["chains"])
        evidence.append(dict(kind="sequence", ref=ref, id=pid, group=group, chains=seqs))
        m, f, sf = r["match"], r["flags"], r["reflections"]
        ca, cb = m["chains"]
        expected = [["A", "A"], ["B", "B"], ["C", "C"]] if pid == "1CBW" else [[ca, cb]]
        check([s["chains"] for s in seqs] == expected, "missing sequences")
        scored = next(s for s in seqs if s["chains"] == [ca, cb])
        if pid != "5HJE":
            check(scored["sha256"] == r["sequence_sha256"] and scored["length"] == r["length"],
                  "metadata sequence")
        common = scored["common"]
        check(common["count"] == m["aligned"] and common["rmsd"] == m["rmsd"],
              f"{pid} position fit and observed alignment differ: {common} vs {m}")
        high, low = r["reference"]["resolution"], r["partner"]["resolution"]
        metric = min(f["percentiles"], key=f["percentiles"].get)
        check(0 < high <= 1 and 1.1 <= low <= 3.5, "resolution")
        if group == "primary":
            check(low >= 1.5 and low - high >= .5, "primary separation")
        check(m["aligned"] == m["identical"] >= 40 and m["rmsd"] <= 3 and
              m["aligned"] >= .8 * max(m["lengths"]), "alignment")
        check(f["percentiles"][metric] <= 25 and f["residue"] and f["local"], "flags")
        check(sf["work"] > 0 and sf["free"] > 0, "observations")
        header = r["partner"]["header_free_count"]
        model, factors, report = files(pid)
        check(sf["delta"] == (None if header is None else sf["free"] - header),
              "free count discrepancy")
        writer.writerow([group, r["protein"], protein, ref, ca, high, pid, cb, low,
                         round(low - high, 4), "+".join(str(x["length"]) for x in seqs),
                         m["aligned"], m["identical"], *m["lengths"], m["rmsd"], metric,
                         f["percentiles"][metric], f["residue"], f["local"], f["value"],
                         r["partner"]["free"], sf["work"], sf["free"],
                         None if header is None else int(header), sf["delta"], sf["column"],
                         model[2], report[2], factors[2]])
    check(len(used) == 20 and len(proteins) == 10, "incomplete panel")
    return out.getvalue().encode(), evidence


def records(screens, cache, audit):
    for track, result in screens.items():
        query = result["discovery"]
        name = "discovery.json" if track == "screen" else "exact.json"
        raw = (cache / name).read_bytes()
        check(digest(raw) == query["sha256"] and response(raw)["numFound"] == query["rows"],
              "changed discovery")
        yield {"kind": "search", "track": track, "name": name,
               **{k: query[k] for k in ("url", "sha256", "rows")}}
        for key, pool in query["shortlists"].items():
            for rank, choice in enumerate(pool, 6 if track == "reserve" else 1):
                yield dict(kind="candidate", track=track, key=key, rank=rank, **choice)
        for n, row in enumerate(result["attempts"], 1):
            for filename, sha in row.get("sha256", {}).items():
                check(Path(filename).name == filename and digest((cache / filename).read_bytes()) == sha,
                      "source changed " + filename)
            yield dict(kind="attempt", track=track, order=n, **row)
    for item in audit:
        yield dict(kind="first_screen_sequence", **item)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("directory", "controls", "out"):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    cache = args.directory / "sources"
    screens = {k: json.loads((args.directory / (k + ".json")).read_bytes()) for k in TRACKS}
    audit = json.loads((args.directory / "audit.json").read_bytes())
    tsv, sequences = table(screens, args.controls, cache)
    evidence = list(records(screens, cache, audit)) + sequences
    for track, item in screens.items():
        print(track, len(item["attempts"]), sum(r["status"] == "selected" for r in item["attempts"]))
    print("Distinct screened IDs", len({r[k] for v in screens.values()
                                        for r in v["attempts"] for k in ("ref", "id")}))
    encoded = "".join(json.dumps(r, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n"
                      for r in evidence).encode()
    save(args.out / "matched_panel.tsv", tsv)
    save(args.out / "matched_evidence.jsonl", encoded)
    print("pairs", len(sequences), "records", len(evidence), digest(tsv), digest(encoded))


if __name__ == "__main__":
    main()
