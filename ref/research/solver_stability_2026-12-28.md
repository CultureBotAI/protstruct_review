# Agreement of the best work fits on four development inputs

On 1SAR, either of two starts led joint least squares to a reproducible but poorer solution. Profiling out the scale reached the better solution from all five starts. A single successful solver exit would have missed this difference. For this candidate, retain the multistart check before using the best fit.

The [protocol](solver_stability_plan_2026-12-28.md) at `2e38fa93f0ee9cc9463ee7c65ecf4380d41261ca` fixed the inputs, solver settings and decision rules before replay. We ran 1SAR first. Its report contained all 20 successful endpoints, matched the preflight digest and recorded no consensus failures. We then ran the other three cases in the registered order. The 40 within-process repeat pairs had zero prediction distance. All four cases met the prespecified agreement rule.

| Input and report | Near-best endpoints / 20 | Best normalized work SSE | Maximum distance among near-best predictions |
| --- | ---: | ---: | ---: |
| [1SAR](data/solver_stability_2026-12-28/1SAR.json) | 16 | 0.1435022191 | 1.27 × 10⁻⁸ |
| [6QX0](data/solver_stability_2026-12-28/6QX0.json) | 20 | 0.0394958330 | 2.39 × 10⁻⁸ |
| [9TEU](data/solver_stability_2026-12-28/9TEU.json) | 20 | 0.0416680860 | 1.07 × 10⁻⁸ |
| [6LE5](data/solver_stability_2026-12-28/6LE5.json) | 20 | 0.0932120161 | 1.81 × 10⁻⁷ |

Distances use the Euclidean norm of the work amplitude vector as denominator. The limit was 10⁻⁴. On 1SAR, joint fits starting at solvent pairs (0.6, 100) and (0.6, 5) gave 0.1522896618 in both repeats, about 6.12% above the best normalized SSE. The earlier [start sensitivity](fixed_validation_2026-12-27.md) therefore remains relevant. Both optimizers use the same forward model, SciPy installation and archived factors. The check establishes numerical agreement within this search box. Global optimality, mask accuracy, prediction on unseen inputs and scientific validity remain open.

U06 still requires identical eligible indices. This separate candidate used work observations only for fitting. No refinement, held-out enrollment, free-set tuning or change to study admission followed. See #2112, #2114, #1047 and #1048.

## Reproduction and evidence

**Path correction for #2165.** From the worktree in the protocol, inspect `../factors-evidence/stability28/plan.json` and `../factors-evidence/stability28/1SAR/report.json`. The original inspection line omitted the parent path. The executed output argument and all numerical rules match the protocol.

The [preflight](data/solver_stability_2026-12-28/plan.json) and case reports replace the machine-specific Python executable prefix with `<worktree>`. Each case retains the digest of the private preflight before substitution. The [exporter](../../scripts/adhoc/publish_solver_stability_2026_12_28.py) verifies the substitution and prints the original hashes. Run it after the protocol with a fresh destination.

```sh
.venv/bin/python scripts/adhoc/publish_solver_stability_2026_12_28.py \
    ../factors-evidence/stability28 ../factors-evidence/stability28-portable
```

| Original | SHA-256 |
| --- | --- |
| plan | `a2136ba34bfaf0a211972c2300f2edfa8683e7dabbf6fdd0b794984115c633f1` |
| 1SAR | `e089203a8315b178fe6c4decc6fb8879c97e67b56f8bc3d70d61b189d5fbcb2d` |
| 6QX0 | `7151baed5e7afb08c3d720d0ddebd88d815a4105be3e0178a7e503aa809f2fdb` |
| 9TEU | `93ad35b978a317c94275499db0c8ba374e21565c5d12e12a8ea521e4b7c22ccf` |
| 6LE5 | `13e57f80219082fb22cdd1cf4d5e20abaa10de4a156439e1750aefc7547b6d72` |

**Replay erratum (#2180–#2183).** For an exact historical replay, use commit `21c4154c5fb0c88966d6d127a0d24dedfe877b19`. The five receipts identify the solver at that commit by SHA-256 `d400ede0edc1254844339b5775f650532168e76a87bbe40fd5c456ff27cd1c44`. The current driver resolves symlinked source paths before hashing. The publisher now checks the plan identity, case inventory, launch environment and worktree paths before export.
