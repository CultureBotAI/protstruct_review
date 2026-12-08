# Approved roadmap: review and correction record

This dated record accounts for the four implementation slices approved on
2026-12-08, based on main
`638682d7ce0ffba622a2ebf2bf8f7639fa9d2178`. It distinguishes local source/output
acceptance from delivery to `main`. At this checkpoint the presentation,
resource and qualification full gates are running; integration's MCP correction
is locally accepted following independent review. Full-gate success, exact-head
Linux/macOS CI, merges and issue closures are not established by this record.

The four implementation issues and ten findings below are open in the saved
GitHub GET evidence. The original 37-issue scientific dispositions remain
unchanged. This review accounts for the new work without reopening completed
custody/native-evidence leaves or treating engineering delivery as resolution
of [#1047](https://github.com/CultureBotAI/protstruct_review/issues/1047) or
[#1048](https://github.com/CultureBotAI/protstruct_review/issues/1048).

## Four delivery slices

Product links identify the intended paths across the four candidates; some
depend on another slice landing. Local review numbers are supplemental retained
evidence, not publicly accessible review documents. The linked public issues
describe the scope and findings.

| Slice and implementation issue | Concrete product | Local evidence and remaining acceptance |
|---|---|---|
| Current presentation — [#1925](https://github.com/CultureBotAI/protstruct_review/issues/1925), `docs/current-presentation-2026-12-08` | [Dated deck, claims and local export](../../data/coscientists/openscientist/slides_2026-12-08/README.md); [backlog](../../NEXT_TASKS.md) | Claim review 8276 and correction review 8281; renderer/provenance review 8282; individual-slide review 8283 and PRIMARY inspection 8290; derivative review 8291. Latest local export has 38/38 slides, 14 focused checks pass, and PRIMARY records acceptance of corrected S05/S06/S09 plus the previously inspected slides. Full gate and reviewed-head CI remain pending. |
| First-use resource — [#1926](https://github.com/CultureBotAI/protstruct_review/issues/1926), `feat/assessment-first-use-2026-12-08` | [First-use guide](../first_use.md), [pair API](../../scripts/assess_pair.py), [current EVAL/QDS example](../../data/examples/assessment_2026-12-08/) | Source findings 8275 were corrected and independently reviewed in 8278; bootstrap correction reviewed in 8287; archival-carrier correction reviewed in 8303. The latest 12 focused checks pass. A fresh Python 3.12 checkout with an inventoried precommit overlay reproduced the three offline routes with native tools unavailable; it was not represented as a committed checkout. Full gate and reviewed-head CI remain pending. |
| Development availability and qualification packet — [#1931](https://github.com/CultureBotAI/protstruct_review/issues/1931), `docs/development-qualification-2026-12-08` | [Qualification packet](phenix_development_qualification_2026-12-08.md) and [bounded inventory](data/phenix_development_inventory_2026-12-08/README.md) | Source review 8280 and actual inventory review 8288 found no actionable discrepancy; six focused checks pass. The result has 22 control rows, 88 missing documented cache paths and six exact retained 1SAR subject matches. This completes the bounded availability observation, not full input/tool/scientific qualification. Full gate and reviewed-head CI remain pending. |
| Retained-job and agent reporting — [#1927](https://github.com/CultureBotAI/protstruct_review/issues/1927), `feat/retained-job-agent-interface-2026-12-08` | [Job guide](../retained_phenix_job.md), [core API](../../scripts/retained_phenix_job.py), [four retained examples](../../data/examples/retained_job_2026-12-08/), [MCP interface](../agent_reporting_interface.md) | Core review 8311 and actual 18-file example/guide review 8317 found no actionable defect; 17 core tests and the first-use canary pass. Review 8312 found #1938; after its failing cold-cache regression, the corrected three-test SDK suite passes. Independent fix review 8319 accepted the bounded correction with no concrete findings. Resource integration, full gate and reviewed-head CI remain pending. |

The presentation concerns retained **1SAR**, including named 2VXN/control
comparisons. The separate 1NAR request remains unresolved. The resource's
1D3Z example reports ensemble precision, while its synthetic pair exercises
coordinate arithmetic. Neither is a new X-ray refinement result.

## Findings, bounded corrections and evidence

“Locally accepted” below means the named correction and its scoped evidence
were reviewed. It does not mean merged, issue closed, or scientifically admitted.
Failed generation, bootstrap, export and validation evidence is retained.

| Issue | Concrete finding and scoped correction | Meaningful evidence and disposition |
|---|---|---|
| [#1928](https://github.com/CultureBotAI/protstruct_review/issues/1928) | The NMR example's ensemble selector lacked its typed source owner. Add the matching `NmrEnsembleQuality` under the same run with exact model subject, count and measurement context; keep schema and emitter admission unchanged. | Actual generation refused before correction. The complete EVAL/QDS retains the informational 0.316 Å value and exact 1D3Z subject; owner-removal and wrong-context checks refuse. The incomplete unissued bundle remains retained. Independent fix review 8278 accepted the correction. |
| [#1929](https://github.com/CultureBotAI/protstruct_review/issues/1929) | The actual slide canary measured a 47.4-pixel title against a 45-pixel region. Correct fixed layout and shorten four titles while retaining readable fonts and overflow checks. | The real export path failed before correction. The corrected canary and complete 38-slide export ran; source review 8281 preserved title meanings, renderer review 8282 checked measured bounds, and visual inspection covered the rendered slides. Locally accepted; no historical scientific figure was rewritten for this fix. |
| [#1930](https://github.com/CultureBotAI/protstruct_review/issues/1930) | The ordinary suite unconditionally required optional Biotite 1.7.1, conflicting with supported Python 3.11/no-extra environments. Gate only the exact numerical replay on the retained producer version. | Explicit cases cover absent, mismatched and matching versions plus propagation of a broken installed import. Pair and source-owned QDS checks remain active; the required Python 3.12 benchmark path performs the numerical canary. Review 8278 accepted this boundary without weakening numerical equality. |
| [#1932](https://github.com/CultureBotAI/protstruct_review/issues/1932) | Current geometry caveats cited superseded interpretive prose. Pin the corrected interpretation to `638682d7` while retaining historical figure/data inputs at `f3cfad3`. | Review 8276 identified the exact revision mismatch; review 8281 checked the corrected citations, claim table and notes, and unchanged original Figure 5 bytes. Locally accepted; no new matched-library measurement was asserted. |
| [#1933](https://github.com/CultureBotAI/protstruct_review/issues/1933) | S06 described three displayed panels as two. Correct the takeaway and matching S05 reading cue/notes. | Independent visual review 8283 identified the mismatch. Source review 8291 accepted the three-panel wording, and PRIMARY inspected corrected S05/S06. Scientific values remain unchanged. |
| [#1934](https://github.com/CultureBotAI/protstruct_review/issues/1934) | S09's stored stratum labels ran together at presentation size. Produce a clearly labelled dated derivative that wraps only those labels. | The real rendering regression checks labels and adjacent spacing while requiring unchanged scientific records, selections, counts, units and original input pins. Review 8291 accepted the source/provenance delta; PRIMARY inspected corrected S09. The historical source and original PNG remain separate from the derivative. |
| [#1935](https://github.com/CultureBotAI/protstruct_review/issues/1935) | The isolated fresh-environment bootstrap selected Python 3.11.5 despite requiring 3.12. Add explicit `uv sync --python 3.12`, retaining interpreter/prefix postchecks. | The original run refused before its canary and remains retained. Independent review 8287 accepted the one-line correction; the subsequent fresh Python 3.12.11/Biotite 1.7.1 run reproduced all three offline routes. This is setup/canary evidence, not full-gate success. |
| [#1936](https://github.com/CultureBotAI/protstruct_review/issues/1936) | First-use scratch `.yaml` EVAL/QDS artifacts violated the canonical-carrier guard. Retain non-issued comparisons and rejected mutations as `.yaml.source` archives with receipt path/hash joins. | The required gate exposed the defect before correction. The actual persisted canary output is now checked by the unchanged carrier guard; the wrong-context mutation must produce its specific refusal. Issued examples remain unchanged. Independent review 8303 and subsequent focused/canary checks accepted the local correction. |
| [#1937](https://github.com/CultureBotAI/protstruct_review/issues/1937) | Shared roadmap snapshot/validation recipes trusted caller cwd. A subtree invocation could produce a completed partial inventory. Derive the physical root from `BASH_SOURCE` and refuse any other physical cwd before output. | Initial review 8299 missed this root-policy gap; review 8305 identified it. Before product correction, the old snapshot actually exited 0 with only 390 subtree files and `complete.txt`. Corrected wrong-cwd/wrong-root refusals and normal complete-root snapshots were exercised; independent review 8307 accepted the five-line guards and archived originals. This correction applies across the presentation, resource and qualification recipes. |
| [#1938](https://github.com/CultureBotAI/protstruct_review/issues/1938) | The MCP production launch could write bytecode caches, while the initial passing protocol test suppressed them. The corrected executable disables bytecode before non-builtin imports; the documented `-B` additionally covers interpreter startup. | **Locally accepted.** The new cold-cache regression failed on the unchanged old server at the intended assertion, with 621 non-startup cache artifacts. The corrected three-test real SDK suite and Ruff pass. Independent review 8319 found no concrete findings and verified all seven live/archive pins unchanged. This accepts the bounded import-cache correction, not a universal no-write guarantee or main-branch delivery. |

The recipes in #1937 are
[`snapshot_approved_roadmap_2026_12_08.sh`](../../scripts/adhoc/snapshot_approved_roadmap_2026_12_08.sh)
and
[`validate_approved_roadmap_2026_12_08.sh`](../../scripts/adhoc/validate_approved_roadmap_2026_12_08.sh).
Owned validation runs were cleanly interrupted before editing their frozen
inputs. Their successful prefixes, interruption receipts and exact executed
recipes remain retained; the correctly rooted old snapshots were not declared
false retrospectively. New full gates use fresh evidence directories. Neither
an interruption nor the earlier #1936 gate failure is recorded as a pass.

## Scientific and delivery boundaries

The availability inventory searches only the documented exact cache paths.
Its 88 missing-path observations do not establish machine-wide absence. Six
matching retained 1SAR subjects do not establish reflection-column semantics,
free-value/domain encoding, a shared ligand-restraint dictionary, installed-tool
compatibility or scientific qualification. The 23 accession exclusions remain
22 controls plus one 1SAR accession; its six subject roles are not six additional
exclusions. Gate A and staged Gate B requirements remain distinct.

The retained-job reader preserves attempt04's prepared model as a validation
intermediate. Attempt01's parent diagnostic failed before PHENIX launched, so
PHENIX remains `not_started`. Job-reported values and synthetic claims stay
separate from coordinate observations and unavailable independent agreement.
The official SDK transport does not establish runtime compatibility with a
current PHENIX agent/MCP payload. New plots, replays and reporting interfaces
provide no agent-superiority or refinement-benefit conclusion.

Preservation of historical/native/failed/source-history bytes, issued records,
and false/null/empty scientific holds remains an acceptance requirement.
Source review alone does not prove that preservation across final generation,
validation, integration or publication. No new native campaign, provider use,
held-out enrollment, real freeze, outcome, criterion or REFMAC release is
authorized by this audit.

Final PR descriptions must state the exact reviewed heads and actual local/
Linux/macOS results after candidate freeze. This dated audit need not be edited
merely to repeat CI status; genuinely pending finding dispositions must be
updated from their new evidence before final acceptance. Each PR merge remains
a separate approval decision.

## 2026-12-08 follow-up — missing MCP distribution metadata

After publication of [PR #1942](https://github.com/CultureBotAI/protstruct_review/pull/1942)
at [11296ca3bf542cc651b374e9e26be2e5aee3ab20](https://github.com/CultureBotAI/protstruct_review/commit/11296ca3bf542cc651b374e9e26be2e5aee3ab20),
[#1945](https://github.com/CultureBotAI/protstruct_review/issues/1945) records a conditional
startup defect: discoverable `mcp` with missing distribution metadata leaked
`PackageNotFoundError` instead of the controlled configuration refusal. The correction
catches only that exception around version lookup and raises actionable
`AgentConfigurationError` from the original cause. This changes error classification,
not admission: exact-version checking, broken installed-import failures, launch bindings
and serving behavior remain intact. The repeated-binding observation was examined and
is not a demonstrated defect; duplicate-ID and direct public API validation contracts
are retained.

Before the source correction, PRIMARY ran the seven-method regression suite: exactly
two intended missing-metadata API/CLI assertion failures, five preservation/protocol
passes, exit 1 in 4.369 seconds. The initial uv-cache sandbox denial never started tests
and is retained separately. After correction, PRIMARY reran all seven tests successfully
in 4.193 seconds, exit 0. Independent fix review, the new required local gate and exact-head
Ubuntu/macOS CI are separate PR acceptance requirements; their actual results belong in
the PR acceptance records. Any CI result for the old published head cannot qualify the
later correction. Earlier accepted review records and scientific holds remain unchanged;
this correction alone does not close issue #1945.
