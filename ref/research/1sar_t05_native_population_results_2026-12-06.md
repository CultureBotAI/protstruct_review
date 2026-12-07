# 1SAR START T05 native population diagnostic

The retained START diagnostic now records actual preparation, Probe contact and
count calls, and source/target population observations for the two configured
pipelines. This is one-subject diagnostic evidence for #1006, not a refinement
trajectory, independent-oracle result, calibration, or study outcome. No R4,
R5, R6, multi-subject batch, or REFMAC run is reported here.

The authoritative retained roots are:

- START: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_attempt04`
- Owned three-oxygen control: `data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_phantom_control01`

START `original.pdb` has SHA-256
`6b34c5d0dec6647df20eae9021ff7d511d6dedc03b4349c0b634d8e5b1f869e4`.
The START manifest binds 106 artifacts plus itself. The control manifest binds
147 artifacts plus itself, including the complete portable START parent. Its
`parent-start/manifest.json` is byte-identical to the START manifest, SHA-256
`ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979`.
These counts and identity come from the respective `manifest.json` artifact
inventories and retained parent bytes, verified by offline replay.

## Observed START populations

All entries below come from START `populations.json`, under `standalone` and
`phenix`. List counts refer to the complete retained lists, not contact endpoints.
Scores are displayed to six decimal places; exact values remain in `clashscore`.

| Quantity and source field | Standalone Reduce/Probe | PHENIX CLI-equivalent |
|---|---:|---:|
| Prepared atoms, `prepared_atoms` | 2884 | 2884 |
| Prepared H/D keys, `prepared_hydrogen_keys` | 1386 | 1386 |
| Selected prepared source keys, `prepared_source_keys` | 2882 | 2884 |
| Selected prepared target keys, `prepared_target_keys` | 2882 | 2884 |
| Generated target nodes, `generated_target_nodes` | 0 | 0 |
| Scoring denominator, `denominator_count` | 2884 | 2884 |
| Serious label-pair count, `clash_pair_count` | 93 | 94 |
| Clashscore, `clashscore` | 32.246879 | 32.593620 |

The equal denominator counts do not establish equal denominator rules.
`denominator_semantics` preserves the standalone legacy unfiltered atom count
and the PHENIX native count separately. Standalone `count_role` is
`supplemental_membership_check`; PHENIX `count_role` is `score_denominator`.
START `standalone/stock-count/stdout` reports 2882 selected atoms, independently
retained with the observer count trace. This supplemental native count does not
replace the legacy scoring denominator of 2884.

The source/target key difference is CYS B72 SG and its preparation-added HG,
both with occupancy 0.30. They are original prepared-input nodes for Probe,
not generated phantom nodes. The retained invocation vectors preserve the
standalone `ogt33` and PHENIX `ogt1` masks. The native population lists, prepared
atom fields, and actual argv establish this selection difference; they do not
attribute the entire score difference to it.

START `comparison.json::equal_dimensions` reports equal denominator keys and
prepared H/D keys, but unequal prepared inputs, contact definitions, and
selected source/target keys. `hydrogen_coordinates_equal` is false.
`causal_decomposition_established` and `scientific_comparison_admitted` are
both false. Equal H/D key sets do not isolate hydrogen-placement or counting
effects when the coordinates and other pipeline dimensions differ.

## Generated-node control

The owned control starts with three oxygen atoms and no preparation step. Its
`control-predictions.json` records two distinct generated target nodes, IDs 4
and 5, from parent water node 3. Both share a native label; retained hydrogen-bond
rows bind that label to the observed group `[4, 5]`, without inventing a unique
row-to-node assignment. The source/count population is two; the count trace
visits all three original nodes. All ten explicitly listed implementation
checks are true, including target-only generated flags and the observed
generated-target hydrogen bond.

`native_label_to_unique_node_mapping_inferred` is false and
`scientific_score_prediction` is null. These are synthetic implementation
checks, not a predicted or observed scientific trajectory result. The control's
complete parent START bundle is replayed as its prerequisite.

## Provenance and limits

The observer is a separately built, repository-owned instrumented Probe source
snapshot. Acceptance requires successful calls, complete sidecars, exact
input/argv binding, and byte equality of the stock and observer contact/count
outputs for the same input and flags. It is not an attestation of installed
binary internals or an independent scientific oracle. Both population records
retain `independent_oracle: false`, `installed_binary_internals_attested: false`,
and `scientific_comparison_admitted: false`. The PHENIX and standalone binaries
remain separately identified; their shared source lineage is not independence.

The raw preparation chain, primary PHENIX contact output, printable contact
output, count output, observer phases, and exact executable/dictionary/source
identities remain separate artifacts. In particular, the printable PHENIX
output is not substituted for the primary contact calculation. See the
[capture plan](1sar_t05_native_capture_plan_2026-12-06.md),
[trim completion amendment](1sar_t05_trim_completion_amendment_2026-12-06.md),
[observer build instructions](../../scripts/adhoc/onesar_probe_observer_v1.md),
and [source-closure provenance](data/probe_835c2c63_source/PROVENANCE.md).

Attempts 01–03 remain failed and immutable, including their raw artifacts and
exact archived helper sources. Attempt01 encountered the Probe filename-buffer
overflow addressed by #1910. Attempt02 retained native trim status 255 under
the prior adapter contract; #1911 introduced a prospective, source-bound caller
completion while retaining native status 255. Attempt03 completed the five
captured PHENIX native calls and then failed in the optional modified-hierarchy
path; #1914 restores the actual CLI's False default. The wider reviewed
#1885–#1914 corrections concern documentation, observer/source receipts,
native population parsing, preparation/call joins, replay integrity, and
bounded transport behavior. Their individual review records remain distinct;
the successful attempt does not erase earlier failures.

Offline verification uses the existing product CLI, with no `--execute`:

```bash
UV_OFFLINE=1 uv run --locked --extra benchmark --extra slides -- python scripts/onesar_t05_diagnostic.py --replay data/coscientists/openscientist/retained_1sar_t05_population_2026_12_06_phantom_control01
```

The hermetic regression refuses calls to the native capture/version transport,
replays the complete control and parent, and checks the manifest identity and
generated-node control receipt. Both manifests retain null provider selection,
false development/enrollment/freeze/execution/outcome flags, empty actual
outcomes and criterion bindings, and held REFMAC follow-up. These diagnostic
results resolve neither the broader calibration-independence audit nor the
development-tier, cohort, or prospective-study requirements.
