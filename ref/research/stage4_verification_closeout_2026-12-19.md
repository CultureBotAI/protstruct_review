# Stage 4 verification review, December 19, 2026

The original review of [PR #1843](https://github.com/CultureBotAI/protstruct_review/pull/1843) left thirteen local verification
issues open. The [merge](https://github.com/CultureBotAI/protstruct_review/commit/2b834d5859b78df4f309fb98f5b86972826e777d)
delivered the synthetic plotting and reporting package. The local checks below describe
specific historical fixtures. They establish neither a study freeze nor a refinement outcome.

A separate read-only review with GPT-6.3 Astra at ultra on `05cc0156` found ten issues
with sufficient historical evidence and three that needed further checks. The follow-ups
are [#2071](https://github.com/CultureBotAI/protstruct_review/issues/2071), [#2072](https://github.com/CultureBotAI/protstruct_review/issues/2072) and [#2073](https://github.com/CultureBotAI/protstruct_review/issues/2073). The
[current tests](../../scripts/test_phenix_stage4_plots.py) exercise the affected paths
without requiring the historical worktree.

## Instructions for future verification

**For the first T1 cell in the owned factorial fixture, require exactly
`T1__H_off__sol_off__T1_adp_tls_level_a_unresolved__wt_fixed`.**
This replaces the cell instruction in local reports 6500 line 76, 7020 line 76,
7091 line 36 and 7167 line 142, including references from the preview plan. Keep the
original reports and failed previews as history. The [Stage 2 builder](../../scripts/phenix_stage2_profiles.py)
joins the tier and four levels with double underscores. Check the first observation
against the literal before building either the contract or the rendering panel. Generating
the expectation from that observation would let the same mistake pass twice.

**For paired profiles**, derive model and dataset identity from both raw endpoints. Require
a positive integer model number. Python equality alone lets a Boolean or a floating-point
value compare equal to an integer. Check normalized endpoints, paired rows and tier rows
against the declarations. Test model and dataset substitutions separately.

**For the bound SVG**, observe the save of the Figure returned by the renderer. Compare
the complete published tree with the original export plus the expected provenance element.
The follow-up review of PR #2074 identified three ways to strengthen this check.
[#2075](https://github.com/CultureBotAI/protstruct_review/issues/2075) compares frozen point and label state before, during and after the save.
The fixture checks independently verify the returned coordinates. [#2076](https://github.com/CultureBotAI/protstruct_review/issues/2076) verifies the
entire provenance element, including its attributes, payload and any unexpected child or tail.
[#2077](https://github.com/CultureBotAI/protstruct_review/issues/2077) accepts affine identity matrices and rejects shifts and rescaling.
The negative controls restore the changed artists before returning. A test that inspects
only the returned Figure would miss those changes.
The final checks also preserve XML namespaces, reject unexpected document nodes
([#2079](https://github.com/CultureBotAI/protstruct_review/issues/2079)) and refuse temporary path
effects such as an offset stroke ([#2080](https://github.com/CultureBotAI/protstruct_review/issues/2080)).
Compare drawing order at save time and render the returned Figure again to catch
changes visible only in the original export ([#2081](https://github.com/CultureBotAI/protstruct_review/issues/2081)).
Both coordinates of each interaction label must match the expected tier and value
([#2082](https://github.com/CultureBotAI/protstruct_review/issues/2082)).

## Evidence by issue

Each link leads to the recorded correction. Numbers in the evidence column identify local
M5 helpers or receipts. The [checksum list](data/stage4_verification_closeout_2026-12-19.sha256)
identifies the archived inputs and results used here. The listed paths are relative to the
M5 repository root. The archive includes intermediate revisions that predate the final merge.

| Issue | Evidence and scope |
| --- | --- |
| [#1708](https://github.com/CultureBotAI/protstruct_review/issues/1708#issuecomment-7253366311) | 5483 records three explicit refusals under optimized Python. The coordination link stayed in place and the calls created no QC or preservation output. 5485 records the normal preservation check. |
| [#1709](https://github.com/CultureBotAI/protstruct_review/issues/1709#issuecomment-7253366644) | 5483 verifies interpreter selection. Final run 7683 records nonoptimized Python 3.12.11, four successful steps and unchanged inputs. |
| [#1814](https://github.com/CultureBotAI/protstruct_review/issues/1814#issuecomment-7268050000) | 7164 separates binary64 subtraction from six-decimal display. The corrected helper 7176 passed the four stress cases in 7183. |
| [#1815](https://github.com/CultureBotAI/protstruct_review/issues/1815#issuecomment-7268050395) | 7178 checks mismatched model and dataset values. The stricter [#2071](https://github.com/CultureBotAI/protstruct_review/issues/2071) comparison was applied to the four retained 7183 cases. |
| [#1818](https://github.com/CultureBotAI/protstruct_review/issues/1818#issuecomment-7268407566) | The two 7223 syntax tree records explain the interpreter mismatch. Helper 7225 used the Python 3.12 expectation. The corrected preview 7229 passed in 7230. |
| [#1819](https://github.com/CultureBotAI/protstruct_review/issues/1819#issuecomment-7272216859) | Preview 7229 fixed the literal. The comment landed in PR #1843. [#2072](https://github.com/CultureBotAI/protstruct_review/issues/2072) replaces the remaining plan references above and makes the literal executable in both test paths. |
| [#1821](https://github.com/CultureBotAI/protstruct_review/issues/1821#issuecomment-7268498918) | Helper 7240 converted the two containment decisions to built-in Booleans. 7241 contains a complete, readable artist report. |
| [#1823](https://github.com/CultureBotAI/protstruct_review/issues/1823#issuecomment-7268542444) | 7246 recomputed the source hashes affected by unit changes. 7252 records completion of the boundary observations, including renderer problems identified at that stage. |
| [#1826](https://github.com/CultureBotAI/protstruct_review/issues/1826#issuecomment-7269477851) | 7344 and 7351 check native titles and y labels against their actual gutters. 7376 repeats the checks on the later source with clipping and collision controls. |
| [#1828](https://github.com/CultureBotAI/protstruct_review/issues/1828#issuecomment-7269415985) | 7335 and 7348 bind the same Figure and saved SVG tree. [#2073](https://github.com/CultureBotAI/protstruct_review/issues/2073) adds coverage for temporary marker translation and annotation clipping during export. |
| [#1829](https://github.com/CultureBotAI/protstruct_review/issues/1829#issuecomment-7269416459) | 7348 allows internal Figure allocation. Both extreme cases ended without publishing an SVG. |
| [#1830](https://github.com/CultureBotAI/protstruct_review/issues/1830#issuecomment-7269415546) | 7348 records independent decimal display controls including signed zero and extreme magnitudes. Raw values retain their original precision. |
| [#1831](https://github.com/CultureBotAI/protstruct_review/issues/1831#issuecomment-7272218460) | 7358 selects pairs by identity in the dense fixture. 7400 records both expected admissions and expected rejections. |

The final PR checks in 7731 and the tree comparison in 7733 refer to the reviewed head
`a16953fe644623cc6b2743fde070827eb4acc670`. The post-merge accounting in 7748 left
all thirteen issues open. Historical scripts remain [archival material](../../scripts/adhoc/pr1843_review/README.md).

## Rechecking the retained files on M5

From the checkout containing the local archive, verify the checksums before reading
the four directories. The [identity checker](../../scripts/adhoc/stage4_closeout.py)
reads the JSON records without invoking the original helpers. It checks 43 pairs in
`dense_17`, 74 each in `dense_48` and `dense_48_reason1024`, and 27 in
`long_multiline`. These are fixture records across four runs, with repeated pairs.

```bash
shasum -a 256 -c ref/research/data/stage4_verification_closeout_2026-12-19.sha256 || exit 1
root=.orchestration/evidence/5177-merge1678-stage4/7183-p62-correction-stress-proof
for case_name in dense_17 dense_48 dense_48_reason1024 long_multiline
do
  uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/stage4_closeout.py "$root/$case_name" || exit 1
done
```

A clean checkout can run the public regression suite with rendering required.

```bash
PROTSTRUCT_STAGE4_RENDER_REQUIRED=1 uv run --locked --extra benchmark --extra slides -- python scripts/test_phenix_stage4_plots.py
```
