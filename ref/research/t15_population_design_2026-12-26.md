# T15 comparison over input-defined coordinate residues (#765)

**Design proposal, 2026-12-26.** Keep #765 open. The September registration required
equal full DSSP and Biotite output domains across its fixed cohort. Its stop decision
stands. The missing backbone N at 1BNI chain C residue 3 motivates an input-defined
population. Its causal role is unresolved. A different population requires its own
evidence for any calibration or provisional expectation. [Issue disposition](https://github.com/CultureBotAI/protstruct_review/issues/765#issuecomment-5875812783)
· [Original registration, lines 59–99](t13_t15_canaries_preregistration_2026-09-27.md#L59-L99)
· [C3 observation, lines 58–65](t15_failed_attempt_diagnostic_execution_2026-09-28.md#L58-L65)
· [Stop decision, lines 140–150](t15_failed_attempt_diagnostic_execution_2026-09-28.md#L140-L150)

## Define the denominator before assignment

1. Inventory every ATOM and HETATM residue in the first model in file order.
   An implicit single model counts as the first. Bind its ordinal and deposited
   model ID, chain, signed residue number and insertion code to the pinned input.
   A single space and the empty string represent the same blank insertion code
   in source and assignment keys.
   Retain residue name, record type, ordered atoms with identity, element, altloc,
   coordinates and occupancy, and chain and TER boundaries. Keep every applicable
   exclusion reason. Unmodeled sequence positions fall outside this population.
2. Form **E** from canonical-20 ATOM residues with unambiguous identity, all atom
   altlocs blank, and exactly one N (nitrogen), CA (carbon), C (carbon) and O
   (oxygen), each with finite coordinates and finite positive occupancy. A wrong
   backbone element excludes the residue. The fixture requires nonempty, unpadded
   atom names before checking identity or eligibility. Classify incomplete, modified,
   hetero and alternate residues explicitly. Preserve their names and atoms.
   Duplicate identities, including a reused key across TER or conflicting names
   at one key, make the context unsupported. [Coordinate identity precedent, lines 319–354](../../scripts/run_t15_failed_attempt_diagnostic.py#L319-L354)
3. Use E only for scoring. Give both assigners the same audited, complete selected
   model. Compare the prepared bytes and digest supplied to each against the pinned
   preparation and reconcile the ordered atom inventory and boundaries to the source.
   Cropping, repair, renumbering and substitution of a canonical parent invalidate
   the comparison. For this conservative candidate, any nonblank altloc anywhere,
   including on an excluded side chain or ligand, makes the entry unsupported.
   This avoids an implicit choice of conformer by either reader.

The current wrapper gives DSSP normalized bytes and Biotite the original file.
Biotite reads model 1, filters amino acids and groups by chain ID. In the locked
Biotite 1.7.1 source, `structure/io/pdb/convert.py:63–69,91–100` defaults to
the first altloc per residue. `structure/sse.py:108–123` uses
`structure/integrity.py:62–83` to detect breaks from residue numbers.
Common input bytes alone cannot establish equivalent model, conformer or chain
interpretation. Retain each reader's residue-to-source and segment mapping.
Treat ambiguous modified-residue interpretation, a blank chain, or an unresolved
TER, insertion or numbering gap as unsupported. Never join segments by chain
label alone. [Current inputs, lines 899–919](../../scripts/t15_ss_agreement.py#L899-L919)
· [Biotite selection, lines 372–405](../../scripts/t15_ss_agreement.py#L372-L405)

## Admit both quantities together

Retain both complete native streams, including rows outside E, and their links to
the prepared input. Require each emitted residue row to resolve to one source
occurrence. Check raw DSSP residue identity and CA at its printed precision and
Biotite residue-start identity and order. In the invented stream, segments follow
source file order. The linked source positions must increase strictly across
successive Biotite rows, including excluded rows and rows across chain or TER
boundaries. Excluded positions may be skipped. Reject orphan, ambiguous or duplicate links
and invalid native states. [DSSP link evidence, lines 74–94](t15_failed_attempt_diagnostic_preregistration_2026-09-27.md#L74-L94)
· [Native state maps, lines 64–68](../../scripts/t15_ss_agreement.py#L64-L68)

Both assigners must supply one valid state on **every** E key and `|E| > 0`.
A single space in a valid DSSP state field maps to coil. A zero-length DSSP code
is invalid anywhere. Biotite 1.7.1 documents `""` for a non-amino acid or a
residue lacking CA in `structure/sse.py:55–62`. Retain a linked empty Biotite
row as unavailable. Outside E it contributes to neither count. Inside E it
leaves the same deficit as an absent row. Unknown codes invalidate the comparison
anywhere. On admission, retain both integer numerators and their shared denominator
for the two informational fractions below.

| Quantity | Numerator on E | Denominator |
|---|---|---|
| Three-state concordance | Residues with equal collapsed H/E/C states | Number of eligible residues |
| DSSP H+E content | Residues whose DSSP state collapses to H or E | Number of eligible residues |

After validating both streams, record E minus the keys with valid states separately
for DSSP and Biotite. Preserve any common omissions in both sets. A nonempty
deficit withholds both quantities. Valid calls on excluded residues may
differ in membership across streams and contribute to neither count. The public
wrapper continues to require equality of its full output domains. [Current agreement and content, lines 408–449](../../scripts/t15_ss_agreement.py#L408-L449)

## Account for the whole cohort

Bind one disposition and reason to every member of the prospective ordered roster
under one study identity. Check roster IDs for duplicates ignoring case. Each
disposition and its comparison must use the spelling frozen in the roster.
**Unsupported** covers input or context outside the reviewed scope, including
empty E. **Rejected** covers failed attempts, broken
source links or insufficient output coverage. **Admitted** requires both quantities
from a comparison bound to the same study and roster member. Recount both
numerators and the positive denominator from that comparison's input and streams.
**Unstarted** records a member still pending at a stop.
Reconcile all four counts to the roster, with each ID exactly once. A partial
cohort supports a disposition report only. Earlier successful prefixes belong to
their original studies. [Original accounting and retention rules, lines 61–86](t13_t15_canaries_preregistration_2026-09-27.md#L61-L86)

Before implementation registration, review and freeze first-model extraction,
whole-context conformer and modified-residue handling, and chain/TER/gap mapping
in both readers. Pin the roster, exact source inputs, preparation, executable
and package identities. Specify failure retention for every stage (including raw
bytes, logs, partial streams and explicitly unavailable artifacts), stop conditions
and unstarted-member accounting. Any canary requires a separate result-free
protocol, fresh destination and authorization. No execution is queued.

The companion tests use invented coordinate rows, context bytes, candidate source
links and native states. They exercise the proposed accounting and refusal rules.
Real extraction, link derivation, reader behavior and scientific calibration remain
open. [Synthetic examples](../../scripts/test_t15_population_design.py)

## PR #2119 fixture audit

The original 14 tests passed at `4c0833e`. After the first review (#2127–#2133),
23 passed at `3b6107e`. All five tests added for the second review (#2144–#2147)
exposed defects at that head. All 28 focused tests now pass on synthetic fixtures.
These checks provide neither study authorization nor calibration.

| Finding | Regression case and required outcome |
|---|---|
| #2127 | The old check rejected an empty Biotite call on an excluded residue lacking CA. With that row retained, both numerators remain one on two eligible residues. |
| #2128 | The old check accepted reversed rows with valid individual links. In the TER example, source positions 0 and 2 are valid with position 1 excluded. Emitting 2 before 0, or appending 1 after 2, fails. |
| #2129 | The old refusal lost the missing sets. Tests inspect each set for common, one-sided and distinct omissions and retain both input streams on refusal. |
| #2130 | A bare admission previously counted. Each disposition now needs an explanation. Admission rejects absent or borrowed evidence, incomplete streams and any count that fails exact integer validation or disagrees with the recount. |
| #2131 | Model `True` and residue number `-2.0` previously matched integer keys. Coordinate rows and both call streams now require exact integer fields before lookup. |
| #2132 | A literal space previously blocked the model and escaped duplicate-atom detection. It now shares the empty altloc's identity and eligibility. A nonblank side-chain altloc still blocks the entry. |
| #2133 | The old atom had no element field. Changing only a CA atom's element from carbon to calcium on an excluded residue now changes the fixture bytes and fails the context check. |
| #2144 | The old fixture counted two blank insertion spellings as separate source residues and broke links when spellings differed. Either spelling now resolves to the same key in both streams and missing sets. Duplicate source rows fail within a segment and across TER. Duplicate calls fail in either stream. |
| #2145 | A padded CA previously escaped the backbone check and could coexist with its unpadded duplicate. The fixture now refuses a padded atom name both alone and alongside its alias. |
| #2146 | The old fixture admitted a source CA with element `CA`. Substituting a wrong element at any one of N, CA, C or O now records an exclusion. Both fractions in this example become 0/1. |
| #2147 | The old fixture counted two admissions for `1UBQ` and `1ubq`. Either spelling alone can bind its own synthetic comparison. The pair makes the roster invalid, and a differently spelled disposition or comparison fails its binding. |
