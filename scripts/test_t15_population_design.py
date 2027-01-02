"""In-memory examples for the proposed #765 population. All coordinates and states are invented."""

from collections import Counter
from math import isfinite
from typing import NamedTuple
import unittest

from run_t15_failed_attempt_diagnostic import AMINO_ACIDS
from t15_ss_agreement import _BIOTITE_TO_HEC, _DSSP_TO_HEC


Key = tuple[int, str, int, str]  # selected model, chain, signed residue number, insertion code
BACKBONE_ELEMENTS = {"N": "N", "CA": "C", "C": "C", "O": "O"}


class Atom(NamedTuple):
    name: str
    element: str
    xyz: tuple[float, float, float] = (1.0, 2.0, 3.0)
    occupancy: float = 1.0
    altloc: str = ""


class Residue(NamedTuple):
    key: Key
    name: str = "ALA"
    record: str = "ATOM"
    atoms: tuple[Atom, ...] = (Atom("N", "N"), Atom("CA", "C"), Atom("C", "C"), Atom("O", "O"))
    ter_before: bool = False


class Call(NamedTuple):
    key: Key
    native: str
    source_rows: tuple[int, ...]  # candidate links to ordered input residues


class Fixture(NamedTuple):
    """Invented input and linked native rows for one member of one study."""

    study: str
    member: str
    residues: tuple[Residue, ...]
    tool_inputs: tuple[bytes, bytes]
    dssp: tuple[Call, ...]
    biotite: tuple[Call, ...]


class Counts(NamedTuple):
    matches: int
    dssp_he: int
    eligible: int


class Comparison(NamedTuple):
    fixture: Fixture
    counts: Counts

    @property
    def exclusions(self) -> dict[Key, set[str]]:
        return exclusions(self.fixture.residues)


class Disposition(NamedTuple):
    study: str
    member: str
    status: str
    reason: str
    comparison: Comparison | None = None


class MissingAssignments(ValueError):
    def __init__(self, fixture: Fixture, missing_dssp: set[Key], missing_biotite: set[Key]):
        self.fixture = fixture
        self.missing_dssp = frozenset(missing_dssp)
        self.missing_biotite = frozenset(missing_biotite)
        super().__init__(f"missing eligible assignments for DSSP {sorted(missing_dssp)} "
                         f"and Biotite {sorted(missing_biotite)}")


def canonical_key(key: Key) -> Key:
    if not isinstance(key, tuple) or len(key) != 4:
        raise ValueError("invalid residue key")
    model, chain, number, insertion = key
    if type(model) is not int or type(number) is not int or type(chain) is not str or type(insertion) is not str:
        raise ValueError("invalid residue key")
    return model, chain, number, "" if insertion == " " else insertion


def valid_backbone_atom(atom: Atom) -> bool:
    if not isinstance(atom.xyz, tuple) or len(atom.xyz) != 3:
        return False
    fields = (*atom.xyz, atom.occupancy)
    return (
        all(type(value) is int or (type(value) is float and isfinite(value)) for value in fields)
        and atom.occupancy > 0
    )


def exclusions(residues: tuple[Residue, ...]) -> dict[Key, set[str]]:
    """Classify all coordinate residues before looking at either stream."""
    reasons = {}
    for residue in residues:
        key = canonical_key(residue.key)
        if residue.record not in ("ATOM", "HETATM"):
            raise ValueError("unsupported coordinate record")
        if key in reasons:
            raise ValueError("ambiguous input residue")
        if any(type(atom.name) is not str or not atom.name or atom.name != atom.name.strip() for atom in residue.atoms):
            raise ValueError("fixture requires a nonempty unpadded atom name")
        identities = [(atom.name, "" if atom.altloc == " " else atom.altloc) for atom in residue.atoms]
        if len(set(identities)) != len(identities):
            raise ValueError("ambiguous input atom")
        excluded = set()
        if residue.record == "HETATM":
            excluded.add("hetero")
        if residue.name not in AMINO_ACIDS:
            excluded.add("noncanonical")
        if any(altloc != "" for _, altloc in identities):
            excluded.add("alternate conformer")
        backbone = [atom for atom in residue.atoms if atom.name in BACKBONE_ELEMENTS]
        if Counter(atom.name for atom in backbone) != Counter(BACKBONE_ELEMENTS.keys()):
            excluded.add("incomplete or multiple backbone")
        if any(atom.element != BACKBONE_ELEMENTS[atom.name] for atom in backbone):
            excluded.add("invalid backbone element")
        if not all(valid_backbone_atom(atom) for atom in backbone):
            excluded.add("invalid backbone")
        reasons[key] = excluded
    return reasons


def fixture_bytes(residues: tuple[Residue, ...]) -> bytes:
    """Encode the ordered residue and atom inventory of an already extracted model."""
    return repr(residues).encode("ascii")


def comparison(fixture: Fixture) -> Comparison:
    reasons = exclusions(fixture.residues)
    if len({key[0] for key in reasons}) > 1 or any(not key[1].strip() for key in reasons):
        raise ValueError("unsupported model or chain identity")
    if any("alternate conformer" in values for values in reasons.values()):
        raise ValueError("unsupported whole-model conformer context")
    if fixture.tool_inputs != (fixture_bytes(fixture.residues),) * 2:
        raise ValueError("prepared context mismatch")
    eligible = {key for key, excluded in reasons.items() if not excluded}
    if not eligible:
        raise ValueError("empty input denominator")
    source_rows = {canonical_key(residue.key): index for index, residue in enumerate(fixture.residues)}

    def eligible_states(calls: tuple[Call, ...], *, biotite: bool) -> dict[Key, str]:
        alphabet = {**_BIOTITE_TO_HEC, "": None} if biotite else _DSSP_TO_HEC
        states = {}
        seen = set()
        previous_row = -1
        for raw_key, native, links in calls:
            key = canonical_key(raw_key)
            if (not isinstance(links, tuple) or len(links) != 1
                    or type(links[0]) is not int or links[0] != source_rows.get(key)):
                raise ValueError("assignment lacks a unique matching source link")
            if key in seen:
                raise ValueError("duplicate assignment")
            seen.add(key)
            if biotite and links[0] <= previous_row:
                raise ValueError("Biotite residue-start order disagrees with the source")
            previous_row = links[0]
            if not isinstance(native, str) or native not in alphabet:
                raise ValueError("invalid native state")
            state = alphabet[native]
            if key in eligible and state is not None:
                states[key] = state
        return states

    left = eligible_states(fixture.dssp, biotite=False)
    right = eligible_states(fixture.biotite, biotite=True)
    missing_dssp = eligible - left.keys()
    missing_biotite = eligible - right.keys()
    if missing_dssp or missing_biotite:
        raise MissingAssignments(fixture, missing_dssp, missing_biotite)
    counts = Counts(sum(left[key] == right[key] for key in eligible),
                    sum(left[key] in ("H", "E") for key in eligible), len(eligible))
    return Comparison(fixture, counts)


def cohort_counts(roster: tuple[str, ...], study: str, rows: tuple[Disposition, ...]) -> dict[str, int]:
    """Count one disposition per original member of this synthetic study."""
    statuses = dict.fromkeys(("unsupported", "rejected", "admitted", "unstarted"), 0)
    seen = set()
    if (not roster or any(type(value) is not str or not value.strip() for value in (study, *roster))
            or len({member.casefold() for member in roster}) != len(roster)):
        raise ValueError("invalid roster")
    for row in rows:
        if (not isinstance(row, Disposition) or row.study != study or row.member not in roster
                or row.member in seen or row.status not in statuses):
            raise ValueError("invalid cohort row")
        reason = row.reason.strip().casefold() if isinstance(row.reason, str) else ""
        if reason in ("", "tbd", "n/a") or reason in statuses:
            raise ValueError("disposition needs an explanatory reason")
        result = row.comparison
        if row.status == "admitted":
            if not isinstance(result, Comparison) or not isinstance(result.fixture, Fixture):
                raise ValueError("admission needs comparison evidence")
            if (result.fixture.study, result.fixture.member) != (study, row.member):
                raise ValueError("comparison belongs to a different study or member")
            if not isinstance(result.counts, Counts) or any(type(n) is not int for n in result.counts):
                raise ValueError("admission needs three integer counts")
            if result.counts != comparison(result.fixture).counts:
                raise ValueError("counts disagree with comparison evidence")
        elif result is not None:
            raise ValueError("only an admitted member carries a completed comparison")
        statuses[row.status] += 1
        seen.add(row.member)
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
        self.fixture = Fixture("new", "one", self.context, self.inputs, self.dssp, self.bio)

    def prepared(self, residues: tuple[Residue, ...]) -> Fixture:
        return self.fixture._replace(residues=residues, tool_inputs=(fixture_bytes(residues),) * 2)

    def test_asymmetric_excluded_call_does_not_change_either_numerator(self):
        extra = Call(self.incomplete.key, "E", (2,))
        self.assertEqual(exclusions(self.context)[extra.key], {"incomplete or multiple backbone"})
        for dssp, bio in ((self.dssp + (extra,), self.bio),
                          (self.dssp, self.bio + (extra._replace(native="c"),))):
            result = comparison(self.fixture._replace(dssp=dssp, biotite=bio))
            self.assertEqual(result.counts, (1, 1, 2))
            self.assertEqual((result.fixture.dssp, result.fixture.biotite), (dssp, bio))
            self.assertEqual(result.exclusions, {
                self.first.key: set(), self.inserted.key: set(), extra.key: {"incomplete or multiple backbone"},
            })

    def test_dssp_strand_contributes_to_content_on_disagreement(self):
        dssp = (self.dssp[0], self.dssp[1]._replace(native="B"))
        bio = (self.bio[0], self.bio[1]._replace(native="c"))
        self.assertEqual(comparison(self.fixture._replace(dssp=dssp, biotite=bio)).counts, (1, 2, 2))

    def test_unavailable_biotite_state_outside_e_is_retained(self):
        no_ca = self.incomplete._replace(atoms=tuple(a for a in self.first.atoms if a.name != "CA"))
        context = (self.first, self.inserted, no_ca)
        bio = (*self.bio, Call(no_ca.key, "", (2,)))
        result = comparison(self.prepared(context)._replace(biotite=bio))
        self.assertEqual(result.fixture.biotite, bio)
        self.assertEqual(result.exclusions[no_ca.key], {"incomplete or multiple backbone"})
        self.assertEqual(result.counts, (1, 1, 2))

    def test_biotite_residue_starts_follow_source_order_across_ter(self):
        # Same chain label after TER, with numbering restarted and an intervening exclusion.
        skipped = self.incomplete._replace(key=(1, "A", -1, ""), ter_before=False)
        restart = self.inserted._replace(key=(1, "A", -5, ""), ter_before=True)
        context = (self.first, skipped, restart)
        fixture = self.prepared(context)._replace(dssp=(self.dssp[0], Call(restart.key, " ", (2,))))
        first, last = self.bio[0], Call(restart.key, "b", (2,))
        middle = Call(skipped.key, "c", (1,))
        for bio in ((first, last), (first, middle, last)):
            self.assertEqual(comparison(fixture._replace(biotite=bio)).counts, (1, 1, 2))
        for bio in ((last, first), (first, last, middle)):
            with self.subTest(bio=bio), self.assertRaisesRegex(ValueError, "residue-start order"):
                comparison(fixture._replace(biotite=bio))
        with self.assertRaisesRegex(ValueError, "residue-start order"):
            comparison(self.fixture._replace(biotite=self.bio[::-1]))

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
                result = comparison(self.prepared(context))
                self.assertEqual(result.exclusions[self.first.key], {"invalid backbone"})
                self.assertEqual(result.counts, (0, 0, 1))

    def test_one_or_both_missing_even_with_equal_nonempty_output_domains(self):
        first, inserted = self.first.key, self.inserted.key
        for dssp, bio, missing_dssp, missing_biotite in (
            (self.dssp[:1], self.bio[:1], {inserted}, {inserted}),
            (self.dssp[:1], self.bio[1:], {inserted}, {first}),
            ((), self.bio[:1], {first, inserted}, {inserted}),
            (self.dssp, self.bio[:1], set(), {inserted}),
            (self.dssp[:1], self.bio, {inserted}, set()),
            ((), (), {first, inserted}, {first, inserted}),
            (self.dssp[1:], (self.bio[0]._replace(native=""), self.bio[1]), {first}, {first}),
        ):
            with self.subTest(dssp=dssp, bio=bio):
                fixture = self.fixture._replace(dssp=dssp, biotite=bio)
                with self.assertRaises(MissingAssignments) as caught:
                    comparison(fixture)
                self.assertIs(caught.exception.fixture, fixture)
                self.assertEqual(caught.exception.missing_dssp, missing_dssp)
                self.assertEqual(caught.exception.missing_biotite, missing_biotite)

    def test_context_must_match_input_even_if_both_tools_get_the_same_crop(self):
        cropped = fixture_bytes(self.context[:2])
        ca, *others = self.incomplete.atoms
        moved = self.incomplete._replace(atoms=(ca._replace(xyz=(9, 2, 3)), *others))
        changed = fixture_bytes((*self.context[:2], moved))
        lost_ter = fixture_bytes((*self.context[:2], self.incomplete._replace(ter_before=False)))
        for pair in ((cropped, cropped), (cropped, self.inputs[1]), (changed, changed), (lost_ter, lost_ter)):
            with self.subTest(pair=pair), self.assertRaisesRegex(ValueError, "prepared context"):
                comparison(self.fixture._replace(tool_inputs=pair))

    def test_altloc_on_excluded_side_chain_still_blocks_both_full_contexts(self):
        alt = self.incomplete._replace(atoms=(*self.incomplete.atoms, Atom("CB", "C", altloc="A")))
        context = (*self.context[:2], alt)
        self.assertEqual(exclusions(context)[alt.key], {"incomplete or multiple backbone", "alternate conformer"})
        with self.assertRaisesRegex(ValueError, "whole-model conformer"):
            comparison(self.prepared(context))

    def test_literal_pdb_blank_altloc_and_equivalent_duplicate(self):
        atom, *others = self.first.atoms
        literal = atom._replace(altloc=" ")
        context = (self.first._replace(atoms=(literal, *others)), *self.context[1:])
        with self.subTest(case="blank column"):
            self.assertEqual(comparison(self.prepared(context)).counts, (1, 1, 2))
        with self.subTest(case="same atom twice"), self.assertRaisesRegex(ValueError, "ambiguous input atom"):
            exclusions((self.first._replace(atoms=(*self.first.atoms, literal)),))

    def test_element_only_substitution_on_an_excluded_atom(self):
        ca, *others = self.incomplete.atoms
        self.assertEqual((ca.name, ca.element), ("CA", "C"))
        substituted = self.incomplete._replace(atoms=(ca._replace(element="CA"), *others))
        changed = fixture_bytes((*self.context[:2], substituted))
        with self.assertRaisesRegex(ValueError, "prepared context"):
            comparison(self.fixture._replace(tool_inputs=(changed, changed)))

    def test_ambiguous_input_identities(self):
        for reused in (self.first._replace(name="SER"), self.first._replace(ter_before=True)):
            with self.subTest(residue=reused), self.assertRaisesRegex(ValueError, "ambiguous input residue"):
                exclusions((self.first, reused))
        with self.assertRaisesRegex(ValueError, "ambiguous input atom"):
            exclusions((self.first._replace(atoms=(*self.first.atoms, Atom("CA", "C"))),))

    def test_mixed_models_and_blank_chains_are_unsupported_even_outside_e(self):
        for key in ((2, "B", 3, ""), (1, " ", 3, "")):
            context = (*self.context[:2], self.incomplete._replace(key=key))
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "model or chain"):
                comparison(self.prepared(context))

    def test_links_must_resolve_once_to_the_correct_input_occurrence(self):
        row = self.dssp[0]
        for bad in (row._replace(source_rows=()), row._replace(source_rows=(0, 1)),
                    row._replace(source_rows=(1,)), row._replace(key=(2, "A", -2, ""))):
            with self.subTest(row=bad), self.assertRaisesRegex(ValueError, "source link"):
                comparison(self.fixture._replace(dssp=(bad, self.dssp[1])))

    def test_source_row_rejects_equal_valued_bool_and_float_indices(self):
        for index, invalid in ((0, False), (1, True), (0, 0.0), (1, 1.0)):
            calls = list(self.dssp)
            calls[index] = calls[index]._replace(source_rows=(invalid,))
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "source link"):
                comparison(self.fixture._replace(dssp=tuple(calls)))

    def test_integer_aliases_on_source_and_assignment_keys(self):
        for key in ((True, "A", -2, ""), (1, "A", -2.0, "")):
            context = (self.first._replace(key=key), *self.context[1:])
            with self.subTest(key=key, side="input"), self.assertRaisesRegex(ValueError, "residue key"):
                comparison(self.prepared(context))
            for field, calls in (("dssp", self.dssp), ("biotite", self.bio)):
                with self.subTest(key=key, stream=field), self.assertRaisesRegex(ValueError, "residue key"):
                    comparison(self.fixture._replace(**{field: (calls[0]._replace(key=key), calls[1])}))

    def test_blank_insertion_code_on_either_side_of_a_link(self):
        key = self.first.key
        blank = (1, "A", -2, " ")
        for source, dssp, bio in ((blank, key, key), (key, blank, key), (key, key, blank)):
            fixture = self.prepared((self.first._replace(key=source), *self.context[1:]))._replace(
                dssp=(self.dssp[0]._replace(key=dssp), self.dssp[1]),
                biotite=(self.bio[0]._replace(key=bio), self.bio[1]),
            )
            with self.subTest(source=source, dssp=dssp, bio=bio):
                self.assertEqual(comparison(fixture).counts, Counts(1, 1, 2))
                with self.assertRaises(MissingAssignments) as caught:
                    comparison(fixture._replace(dssp=self.dssp[1:], biotite=self.bio[1:]))
                self.assertEqual(caught.exception.missing_dssp, {key})
                self.assertEqual(caught.exception.missing_biotite, {key})

    def test_blank_insertion_aliases_cannot_repeat_a_source_or_assignment(self):
        blank = (1, "A", -2, " ")
        for ter in (False, True):
            alias = self.first._replace(key=blank, ter_before=ter)
            fixture = self.prepared((self.first, alias))._replace(
                dssp=(self.dssp[0], self.dssp[1]._replace(key=blank)),
                biotite=(self.bio[0], self.bio[1]._replace(key=blank)),
            )
            with self.subTest(ter=ter), self.assertRaisesRegex(ValueError, "ambiguous input residue"):
                comparison(fixture)
        for field, calls in (("dssp", self.dssp), ("biotite", self.bio)):
            duplicate = (calls[0], calls[0]._replace(key=blank), calls[1])
            with self.subTest(stream=field), self.assertRaisesRegex(ValueError, "duplicate assignment"):
                comparison(self.fixture._replace(**{field: duplicate}))

    def test_fixture_requires_unpadded_atom_names(self):
        n, ca, c, o = self.first.atoms
        padded = ca._replace(name=" CA ")
        for atoms in ((n, padded, c, o), (n, ca, c, o, padded)):
            context = (self.first._replace(atoms=atoms), *self.context[1:])
            with self.subTest(atoms=atoms), self.assertRaisesRegex(ValueError, "unpadded atom name"):
                comparison(self.prepared(context))

    def test_wrong_backbone_element_excludes_the_source_residue(self):
        for index, element in enumerate(("C", "CA", "O", "N")):
            atoms = list(self.first.atoms)
            atoms[index] = atoms[index]._replace(element=element)
            context = (self.first._replace(atoms=tuple(atoms)), *self.context[1:])
            with self.subTest(atom=atoms[index]):
                result = comparison(self.prepared(context))
                self.assertEqual(result.exclusions[self.first.key], {"invalid backbone element"})
                self.assertEqual(result.counts, Counts(0, 0, 1))

    def test_empty_and_unknown_states_and_duplicate_rows(self):
        for field, calls in (("dssp", self.dssp), ("biotite", self.bio)):
            empty_error = "missing eligible" if field == "biotite" else "invalid native state"
            for bad, error in ((calls[0]._replace(native=""), empty_error),
                               (calls[0]._replace(native="?"), "invalid native state"),
                               (calls[0], "duplicate assignment"),
                               (calls[0]._replace(native=calls[1].native), "duplicate assignment")):
                rows = (bad, *calls) if error == "duplicate assignment" else (bad, calls[1])
                with self.subTest(stream=field, bad=bad), self.assertRaisesRegex(ValueError, error):
                    comparison(self.fixture._replace(**{field: rows}))

    def test_excluded_rows_still_require_valid_states_and_links(self):
        extra = Call(self.incomplete.key, "", (2,))
        for field, calls, added, error in (
            ("dssp", self.dssp, (extra,), "invalid native state"),
            ("dssp", self.dssp, (extra._replace(native="?"),), "invalid native state"),
            ("biotite", self.bio, (extra._replace(native="?"),), "invalid native state"),
            ("biotite", self.bio, (extra._replace(source_rows=()),), "source link"),
            ("biotite", self.bio, (extra, extra), "duplicate assignment"),
        ):
            with self.subTest(stream=field, added=added), self.assertRaisesRegex(ValueError, error):
                comparison(self.fixture._replace(**{field: calls + added}))

    def test_empty_eligible_set_even_when_both_assigners_call_an_excluded_residue(self):
        context = (self.incomplete,)
        key = self.incomplete.key
        with self.assertRaisesRegex(ValueError, "empty input denominator"):
            comparison(self.prepared(context)._replace(dssp=(Call(key, "H", (0,)),), biotite=(Call(key, "a", (0,)),)))

    def test_complete_single_study_accounting(self):
        roster = ("one", "two", "three", "four")
        rows = (
            Disposition("new", "one", "admitted", "Both streams cover E", comparison(self.fixture)),
            Disposition("new", "two", "unsupported", "Ambiguous atom identity"),
            Disposition("new", "three", "rejected", "Missing eligible DSSP assignment"),
            Disposition("new", "four", "unstarted", "Study stopped at member three"),
        )
        self.assertEqual(cohort_counts(roster, "new", rows), {"admitted": 1, "unsupported": 1,
                                                             "rejected": 1, "unstarted": 1})
        for bad in (rows[:1], rows[:-1], rows + rows[:1], (rows[0]._replace(study="old"), *rows[1:]),
                    (*rows[:-1], rows[-1]._replace(member="substitute")),
                    (*rows[:-1], rows[-1]._replace(status="skipped")),
                    (*rows[:-1], rows[-1]._replace(comparison=rows[0].comparison))):
            with self.subTest(rows=bad), self.assertRaises(ValueError):
                cohort_counts(roster, "new", bad)
        with self.assertRaisesRegex(ValueError, "invalid roster"):
            cohort_counts((*roster, roster[0]), "new", rows)
        for index, row in enumerate(rows):
            for reason in (None, "  ", "TBD", "N/A", row.status):
                bad = (*rows[:index], row._replace(reason=reason), *rows[index + 1:])
                with self.subTest(row=row, reason=reason), self.assertRaisesRegex(ValueError, "reason"):
                    cohort_counts(roster, "new", bad)

    def test_bare_disposition_cannot_admit_a_member(self):
        with self.assertRaisesRegex(ValueError, "cohort row"):
            cohort_counts(("one",), "new", (("new", "one", "admitted"),))

    def test_roster_rejects_case_aliases_before_counting_dispositions(self):
        roster = ("1UBQ", "1ubq")
        rows = tuple(Disposition("new", member, "admitted", "Both streams cover E",
                                 comparison(self.fixture._replace(member=member))) for member in roster)
        for member, row in zip(roster, rows):
            with self.subTest(member=member):
                self.assertEqual(cohort_counts((member,), "new", (row,))["admitted"], 1)
        with self.assertRaisesRegex(ValueError, "invalid roster"):
            cohort_counts(roster, "new", rows)
        with self.assertRaisesRegex(ValueError, "invalid cohort row"):
            cohort_counts(roster[:1], "new", rows[1:])
        with self.assertRaisesRegex(ValueError, "study or member"):
            cohort_counts(roster[:1], "new", (rows[0]._replace(comparison=rows[1].comparison),))

    def test_admission_requires_the_members_own_complete_comparison(self):
        result = comparison(self.fixture)
        row = Disposition("new", "one", "admitted", "Both streams cover E", result)
        both_match = self.fixture._replace(biotite=(self.bio[0], self.bio[1]._replace(native="c")))
        for evidence, error in (
            (None, "comparison evidence"),
            (result._replace(fixture=None), "comparison evidence"),
            (comparison(self.fixture._replace(study="old")), "study or member"),
            (comparison(self.fixture._replace(member="two")), "study or member"),
            (result._replace(fixture=self.fixture._replace(biotite=self.bio[:1])), "missing eligible"),
            (result._replace(fixture=both_match), "counts disagree"),
        ):
            with self.subTest(evidence=evidence), self.assertRaisesRegex(ValueError, error):
                cohort_counts(("one",), "new", (row._replace(comparison=evidence),))

    def test_admission_recounts_both_numerators_and_the_denominator(self):
        result = comparison(self.fixture)
        for counts in (
            None, Counts(True, 1, 2), Counts(1, 1.0, 2), Counts(1, 1, 2.0),
            Counts(0, 1, 2), Counts(1, 0, 2), Counts(1, 1, 3),
            Counts(-1, 1, 2), Counts(1, 3, 2), Counts(0, 0, 0),
        ):
            row = Disposition("new", "one", "admitted", "Both streams cover E", result._replace(counts=counts))
            with self.subTest(counts=counts), self.assertRaisesRegex(ValueError, "counts"):
                cohort_counts(("one",), "new", (row,))


if __name__ == "__main__":
    unittest.main()
