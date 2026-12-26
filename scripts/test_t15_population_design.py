"""In-memory examples for the proposed #765 population. All coordinates and states are invented."""

from collections import Counter
from math import isfinite
from typing import NamedTuple
import unittest

from run_t15_failed_attempt_diagnostic import AMINO_ACIDS
from t15_ss_agreement import _BIOTITE_TO_HEC, _DSSP_TO_HEC


Key = tuple[int, str, int, str]  # selected model, chain, signed residue number, insertion code
BACKBONE = ("N", "CA", "C", "O")


class Atom(NamedTuple):
    name: str
    xyz: tuple[float, float, float] = (1.0, 2.0, 3.0)
    occupancy: float = 1.0
    altloc: str = ""


class Residue(NamedTuple):
    key: Key
    name: str = "ALA"
    record: str = "ATOM"
    atoms: tuple[Atom, ...] = tuple(Atom(name) for name in BACKBONE)
    ter_before: bool = False


class Call(NamedTuple):
    key: Key
    native: str
    source_rows: tuple[int, ...]  # candidate links to ordered input residues


class Comparison(NamedTuple):
    counts: tuple[int, int, int]  # matches, DSSP H+E, eligible residues
    exclusions: dict[Key, set[str]]
    streams: tuple[tuple[Call, ...], tuple[Call, ...]]


def valid_backbone_atom(atom: Atom) -> bool:
    if not isinstance(atom.xyz, tuple) or len(atom.xyz) != 3:
        return False
    fields = (*atom.xyz, atom.occupancy)
    return (
        all(type(value) is int or (type(value) is float and isfinite(value)) for value in fields)
        and atom.occupancy > 0
    )


def exclusions(residues):
    """Classify all coordinate residues before looking at either stream."""
    reasons = {}
    for residue in residues:
        if residue.record not in ("ATOM", "HETATM"):
            raise ValueError("unsupported coordinate record")
        if residue.key in reasons:
            raise ValueError("ambiguous input residue")
        identities = [(atom.name, atom.altloc) for atom in residue.atoms]
        if len(set(identities)) != len(identities):
            raise ValueError("ambiguous input atom")
        excluded = set()
        if residue.record == "HETATM":
            excluded.add("hetero")
        if residue.name not in AMINO_ACIDS:
            excluded.add("noncanonical")
        if any(atom.altloc for atom in residue.atoms):
            excluded.add("alternate conformer")
        backbone = [atom for atom in residue.atoms if atom.name in BACKBONE]
        if Counter(atom.name for atom in backbone) != Counter(BACKBONE):
            excluded.add("incomplete or multiple backbone")
        if not all(valid_backbone_atom(atom) for atom in backbone):
            excluded.add("invalid backbone")
        reasons[residue.key] = excluded
    return reasons


def fixture_bytes(residues):
    """Encode every ordered fixture field. This represents an already extracted model."""
    return repr(residues).encode("ascii")


def comparison(residues, tool_inputs, dssp, biotite):
    reasons = exclusions(residues)
    if len({key[0] for key in reasons}) > 1 or any(not key[1].strip() for key in reasons):
        raise ValueError("unsupported model or chain identity")
    if any("alternate conformer" in values for values in reasons.values()):
        raise ValueError("unsupported whole-model conformer context")
    if tool_inputs != (fixture_bytes(residues),) * 2:
        raise ValueError("prepared context mismatch")
    eligible = {key for key, excluded in reasons.items() if not excluded}
    if not eligible:
        raise ValueError("empty input denominator")
    source_rows = {residue.key: index for index, residue in enumerate(residues)}

    def eligible_states(calls, alphabet):
        states = {}
        seen = set()
        for key, native, links in calls:
            if (not isinstance(links, tuple) or len(links) != 1
                    or type(links[0]) is not int or links[0] != source_rows.get(key)):
                raise ValueError("assignment lacks a unique matching source link")
            if key in seen:
                raise ValueError("duplicate assignment")
            seen.add(key)
            if native not in alphabet:
                raise ValueError("invalid native state")
            if key in eligible:
                states[key] = alphabet[native]
        if states.keys() != eligible:
            raise ValueError("missing eligible assignment")
        return states

    left = eligible_states(dssp, _DSSP_TO_HEC)
    right = eligible_states(biotite, _BIOTITE_TO_HEC)
    counts = (sum(left[key] == right[key] for key in eligible),
              sum(left[key] in ("H", "E") for key in eligible), len(eligible))
    return Comparison(counts, reasons, (dssp, biotite))


def cohort_counts(roster, study, rows):
    """Count one disposition per original member of this synthetic study."""
    statuses = dict.fromkeys(("unsupported", "rejected", "admitted", "unstarted"), 0)
    seen = set()
    if not roster or len(set(roster)) != len(roster):
        raise ValueError("invalid roster")
    for origin, member, status in rows:
        if origin != study or member not in roster or member in seen or status not in statuses:
            raise ValueError("invalid cohort row")
        statuses[status] += 1
        seen.add(member)
    if seen != set(roster):
        raise ValueError("incomplete cohort")
    return statuses


class InputPopulationTests(unittest.TestCase):
    def setUp(self):
        self.first = Residue((1, "A", -2, ""))
        self.incomplete = Residue((1, "B", 3, ""), atoms=self.first.atoms[1:], ter_before=True)
        self.inserted = Residue((1, "A", -2, "A"))
        self.context = (self.first, self.inserted, self.incomplete)
        self.inputs = (fixture_bytes(self.context),) * 2
        self.dssp = (Call(self.first.key, "G", (0,)), Call(self.inserted.key, " ", (1,)))
        self.bio = (Call(self.first.key, "a", (0,)), Call(self.inserted.key, "b", (1,)))

    def test_asymmetric_excluded_call_does_not_change_either_numerator(self):
        extra = Call(self.incomplete.key, "E", (2,))
        self.assertEqual(exclusions(self.context)[extra.key], {"incomplete or multiple backbone"})
        for dssp, bio in ((self.dssp + (extra,), self.bio),
                          (self.dssp, self.bio + (extra._replace(native="c"),))):
            result = comparison(self.context, self.inputs, dssp, bio)
            self.assertEqual(result.counts, (1, 1, 2))
            self.assertEqual(result.streams, (dssp, bio))
            self.assertEqual(result.exclusions, {
                self.first.key: set(), self.inserted.key: set(), extra.key: {"incomplete or multiple backbone"},
            })

    def test_dssp_strand_contributes_to_content_on_disagreement(self):
        dssp = (self.dssp[0], self.dssp[1]._replace(native="B"))
        bio = (self.bio[0], self.bio[1]._replace(native="c"))
        self.assertEqual(comparison(self.context, self.inputs, dssp, bio).counts, (1, 2, 2))

    def test_input_categories_are_explicit(self):
        for residue, reasons in (
            (self.first._replace(name="MSE"), {"noncanonical"}),
            (self.first._replace(record="HETATM"), {"hetero"}),
            (self.incomplete._replace(record="HETATM", name="MSE"),
             {"hetero", "noncanonical", "incomplete or multiple backbone"}),
        ):
            self.assertEqual(exclusions((residue,)), {residue.key: reasons})
        for changes in (dict(xyz=(1, float("nan"), 3)), dict(xyz=(float("inf"), 2, 3)),
                        dict(occupancy=0), dict(occupancy=-1), dict(occupancy=float("nan"))):
            with self.subTest(changes=changes):
                atoms = (self.first.atoms[0]._replace(**changes), *self.first.atoms[1:])
                residue = self.first._replace(atoms=atoms)
                self.assertEqual(exclusions((residue,)), {residue.key: {"invalid backbone"}})
        with self.assertRaisesRegex(ValueError, "unsupported coordinate record"):
            exclusions((self.first._replace(record="unknown"),))

    def test_malformed_backbone_fields_exclude_the_residue_from_both_counts(self):
        for changes in (
            dict(xyz=()), dict(xyz=(1, 2)), dict(xyz=(1, 2, 3, 4)),
            dict(xyz=None), dict(xyz=b"123"), dict(xyz=(1, "2", 3)),
            dict(xyz=(1, False, 3)), dict(xyz=(1, 2, True)),
            dict(occupancy=True), dict(occupancy="1"),
        ):
            with self.subTest(changes=changes):
                atoms = (self.first.atoms[0]._replace(**changes), *self.first.atoms[1:])
                context = (self.first._replace(atoms=atoms), *self.context[1:])
                result = comparison(context, (fixture_bytes(context),) * 2, self.dssp, self.bio)
                self.assertEqual(result.exclusions[self.first.key], {"invalid backbone"})
                self.assertEqual(result.counts, (0, 0, 1))

    def test_one_or_both_missing_even_with_equal_nonempty_output_domains(self):
        for dssp, bio in ((self.dssp[:1], self.bio[:1]), (self.dssp, self.bio[:1]),
                          (self.dssp[:1], self.bio), ((), ())):
            with self.subTest(dssp=dssp, bio=bio), self.assertRaisesRegex(ValueError, "missing eligible"):
                comparison(self.context, self.inputs, dssp, bio)

    def test_context_must_match_input_even_if_both_tools_get_the_same_crop(self):
        cropped = fixture_bytes(self.context[:2])
        moved = self.incomplete._replace(atoms=(Atom("CA", (9, 2, 3)), *self.incomplete.atoms[1:]))
        changed = fixture_bytes((*self.context[:2], moved))
        lost_ter = fixture_bytes((*self.context[:2], self.incomplete._replace(ter_before=False)))
        for pair in ((cropped, cropped), (cropped, self.inputs[1]), (changed, changed), (lost_ter, lost_ter)):
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, "prepared context"):
                comparison(self.context, pair, self.dssp, self.bio)

    def test_altloc_on_excluded_side_chain_still_blocks_both_full_contexts(self):
        alt = self.incomplete._replace(atoms=(*self.incomplete.atoms, Atom("CB", altloc="A")))
        context = (*self.context[:2], alt)
        self.assertEqual(exclusions(context)[alt.key], {"incomplete or multiple backbone", "alternate conformer"})
        with self.assertRaisesRegex(ValueError, "whole-model conformer"):
            comparison(context, (fixture_bytes(context),) * 2, self.dssp, self.bio)

    def test_ambiguous_input_identities(self):
        for reused in (self.first._replace(name="SER"), self.first._replace(ter_before=True)):
            with self.subTest(residue=reused), self.assertRaisesRegex(ValueError, "ambiguous input residue"):
                exclusions((self.first, reused))
        with self.assertRaisesRegex(ValueError, "ambiguous input atom"):
            exclusions((self.first._replace(atoms=(*self.first.atoms, Atom("CA"))),))

    def test_mixed_models_and_blank_chains_are_unsupported_even_outside_e(self):
        for key in ((2, "B", 3, ""), (1, " ", 3, "")):
            context = (*self.context[:2], self.incomplete._replace(key=key))
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "model or chain"):
                comparison(context, (fixture_bytes(context),) * 2, self.dssp, self.bio)

    def test_links_must_resolve_once_to_the_correct_input_occurrence(self):
        row = self.dssp[0]
        for bad in (row._replace(source_rows=()), row._replace(source_rows=(0, 1)),
                    row._replace(source_rows=(1,)), row._replace(key=(2, "A", -2, ""))):
            with self.subTest(row=bad), self.assertRaisesRegex(ValueError, "source link"):
                comparison(self.context, self.inputs, (bad, self.dssp[1]), self.bio)

    def test_source_row_rejects_equal_valued_bool_and_float_indices(self):
        for index, invalid in ((0, False), (1, True), (0, 0.0), (1, 1.0)):
            calls = list(self.dssp)
            calls[index] = calls[index]._replace(source_rows=(invalid,))
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "source link"):
                comparison(self.context, self.inputs, tuple(calls), self.bio)

    def test_empty_and_unknown_states_and_duplicate_rows(self):
        for index, calls in enumerate((self.dssp, self.bio)):
            for bad, error in ((calls[0]._replace(native=""), "invalid native state"),
                               (calls[0]._replace(native="?"), "invalid native state"),
                               (calls[0], "duplicate assignment"),
                               (calls[0]._replace(native=calls[1].native), "duplicate assignment")):
                streams = [self.dssp, self.bio]
                streams[index] = (bad, *calls) if error == "duplicate assignment" else (bad, calls[1])
                with self.subTest(index=index, bad=bad), self.assertRaisesRegex(ValueError, error):
                    comparison(self.context, self.inputs, *streams)

    def test_empty_eligible_set_even_when_both_assigners_call_an_excluded_residue(self):
        context = (self.incomplete,)
        key = self.incomplete.key
        with self.assertRaisesRegex(ValueError, "empty input denominator"):
            comparison(context, (fixture_bytes(context),) * 2, (Call(key, "H", (0,)),), (Call(key, "a", (0,)),))

    def test_complete_single_study_accounting(self):
        roster = ("one", "two", "three", "four")
        statuses = ("admitted", "unsupported", "rejected", "unstarted")
        rows = tuple(("new", member, status) for member, status in zip(roster, statuses, strict=True))
        self.assertEqual(cohort_counts(roster, "new", rows), dict.fromkeys(statuses, 1))
        for bad in (rows[:1], rows[:-1], rows + rows[:1], (("old", *rows[0][1:]), *rows[1:]),
                    (*rows[:-1], ("new", "substitute", "admitted")),
                    (*rows[:-1], ("new", "four", "skipped"))):
            with self.subTest(rows=bad), self.assertRaises(ValueError):
                cohort_counts(roster, "new", bad)
        with self.assertRaisesRegex(ValueError, "invalid roster"):
            cohort_counts((*roster, roster[0]), "new", rows)


if __name__ == "__main__":
    unittest.main()
