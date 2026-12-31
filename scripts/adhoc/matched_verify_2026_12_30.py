"""Offline checks for #2187 on 2026-12-30. Read the public TSV and JSONL.

Optionally repeat the ten selections from 50 local source files. The private
search snapshots are unnecessary for checking individual pairs. Print checks.
"""
import argparse
import csv
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch
from tempfile import TemporaryDirectory

import gemmi
import numpy as np

import matched_exact_2026_12_29 as exact
import matched_panel_2026_12_29 as screen
from matched_report_2026_12_30 import check, common_fit, selected, sequence_check, table
import matched_sources_2026_12_29 as sources
from matched_sources_2026_12_29 import RESEARCH, digest, xml

DATA = RESEARCH / "data/matched_2026-12-30"


def verify(data, cache=None, controls=None):
    source = (data / "matched_evidence.jsonl").read_bytes()
    ledger = [json.loads(s) for s in source.splitlines()]
    sequences = {r["id"]: r for r in ledger if r["kind"] == "sequence"}
    screens = {name: {"attempts": []} for name in ("screen", "exact", "reserve")}
    for r in ledger:
        if r["kind"] == "attempt":
            screens[r["track"]]["attempts"].append(r)
    chosen = {r["id"]: r for _, r in selected(screens)}
    tsv, seqs = table(screens, None, None, published=sequences)
    check(tsv == (data / "matched_panel.tsv").read_bytes(), "published TSV drift")
    check(seqs == [r for r in ledger if r["kind"] == "sequence"], "sequence evidence drift")
    check(digest(source) == "19fdaf324aaa671f9383750f4aac39d0cc2afcbe7dee5e3a26ccd33421f2e6c4",
          "changed historical record")
    with (data / "matched_panel.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    check(len(rows) == len(chosen) == len(sequences) == 10, "panel size")
    check(len({r[k] for r in rows for k in ("reference", "partner")}) == 20, "distinct models")
    check(len({r["uniprot"] for r in rows}) == 10, "distinct proteins")
    for line in rows:
        pid = line["partner"]
        r = chosen[pid]
        seq = sequences[pid]
        if cache is None:
            continue
        check(sequence_check(r, controls, cache) == seq["chains"], "complete chain evidence")
        replay = {}
        if r["track"] == "screen":
            screen.evaluate(cache, controls, r["ref"], pid, r["uniprot"], False, replay)
        else:
            exact.evaluate(cache, controls, r, replay, False)
        for key in ("sha256", "match", "flags", "reference", "partner", "reflections"):
            check(r[key] == replay[key], f"{pid} changed {key}")
        print(r["ref"], pid, "verified")
    if cache is not None:
        check(table(screens, controls, cache)[0] == (data / "matched_panel.tsv").read_bytes(),
              "table changed")
    print(len(rows), "pairs checked", "with source files" if cache else "from published records")


class Invariants(unittest.TestCase):
    def test_adjacent_omissions(self):
        def observed(missing):
            return {i: (None, "G", [float(i), 0., 0.], i)
                    for i in range(1, 43) if i != missing}
        both = common_fit("G" * 42, observed(1), observed(2))
        self.assertEqual((both["count"], both["rmsd"]), (40, 0.))
        with self.assertRaises(ValueError):
            common_fit("A" * 42, observed(1), observed(2))

    def test_public_drift(self):
        original = (DATA / "matched_panel.tsv").read_bytes()
        evidence = (DATA / "matched_evidence.jsonl").read_bytes()
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            for field, old, new in (("tsv", b"-110", b"0"), ("tsv", b"1500", b"1390"),
                                    ("tsv", b"files.rcsb", b"other.rcsb"),
                                    ("jsonl", b'"chains":[{', b'"chains":[],"extra":[{')):
                (d / "matched_panel.tsv").write_bytes(
                    original.replace(old, new) if field == "tsv" else original)
                (d / "matched_evidence.jsonl").write_bytes(
                    evidence.replace(old, new) if field == "jsonl" else evidence)
                with self.assertRaises(ValueError):
                    verify(d)

    def test_bad_download_does_not_poison_cache(self):
        listing = MagicMock(stdout=b"{}", returncode=0)
        missing = MagicMock(stdout=b"", stderr=b"missing", returncode=1)
        response = MagicMock(status=200)
        response.read.return_value = b"data_1ABC\n_entry.id 1ABC\n"
        with TemporaryDirectory() as tmp, patch.object(sources, "catalog",
                side_effect=[listing, missing]), patch.object(sources, "urlopen") as url:
            url.return_value.__enter__.return_value = response
            path = Path(tmp)
            with self.assertRaises(ValueError):
                sources.source(path, next(sources.files("9XYZ")), True)
            self.assertFalse((path / "9XYZ.cif").exists())
            self.assertFalse((path / "9XYZ.cif.provenance.json").exists())

    def test_reserve_excludes_processed_winner(self):
        pools = {u: [] for u in exact.ACCESSIONS}
        pools["P00974"] = [dict(ref="1CBW", id="9XYZ")]
        used = [dict(ref="5R43", id="1CBW", uniprot="P00766")]
        with patch.object(exact, "evaluate") as evaluate:
            rows = exact.run(None, None, pools, 1, False, used)
        evaluate.assert_not_called()
        self.assertEqual(rows[0]["status"], "already paired")

    def test_sequence_includes_unmodeled_monomers(self):
        block = gemmi.cif.read_string("""data_X
_entity_poly.entity_id 1
_entity_poly.type 'polypeptide(L)'
_entity_poly.pdbx_strand_id A
_entity_poly.pdbx_seq_one_letter_code_can AG
loop_
_entity_poly_seq.entity_id
_entity_poly_seq.num
_entity_poly_seq.mon_id
_entity_poly_seq.hetero
1 1 ALA n
1 2 GLY n
""").sole_block()
        self.assertEqual(exact.full_sequence(block, "A"), "AG")
        for key, changed in [("num", "1"), ("mon_id", "UNK"), ("hetero", "y"), ("mon_id", "VAL")]:
            col = block.find_values("_entity_poly_seq." + key)
            old = col[1]
            col[1] = changed
            with self.assertRaises(screen.Excluded):
                exact.full_sequence(block, "A")
            col[1] = old

    def test_improper_rotations_are_not_allowed(self):
        x = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0., 0., 1.]])
        self.assertLess(screen.fit(x, x + 3), 1e-10)
        self.assertGreater(screen.fit(x, -x), .1)

    def test_global_flag_does_not_substitute_for_local_evidence(self):
        report = xml(b'<r><Entry relative-percentile-clashscore="1"/>'
                     b'<ModelledSubgroup resnum="4" chain="A" resname="GLY" rsrz="3"/></r>')
        points = {("4", ""): ((0., "", "GLY"), "G", [])}
        self.assertEqual(screen.flags(report, "A", points)["residue"], "GLY4")
        with self.assertRaises(screen.Excluded):
            screen.flags(report, "B", points)

    def test_missing_free_rows(self):
        structure = gemmi.Structure()
        structure.cell = gemmi.UnitCell(10, 10, 10, 90, 90, 90)
        structure.spacegroup_hm = "P 1"
        text = b"""data_r9xyzsf
_cell.length_a 10
_cell.length_b 10
_cell.length_c 10
_cell.angle_alpha 90
_cell.angle_beta 90
_cell.angle_gamma 90
_symmetry.space_group_name_H-M 'P 1'
loop_
_refln.index_h
_refln.index_k
_refln.index_l
_refln.status
_refln.F_meas_au
_refln.F_meas_sigma_au
0 1 2 o 20 2
0 1 3 f 30 3
"""
        header = {"id": "9XYZ", "header_free_count": 2}
        self.assertEqual(screen.reflections(text, structure, header)["delta"], -1)
        for change in (b"o 30 3", b"f 30 0", b"f ? 3"):
            with self.assertRaises(screen.Excluded):
                screen.reflections(text.replace(b"f 30 3", change), structure, header)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--controls", type=Path)
    args = parser.parse_args()
    if bool(args.cache) != bool(args.controls):
        parser.error("pass --controls with --cache")
    verify(args.data, args.cache, args.controls)
    unittest.main(argv=["matched_verify"])
