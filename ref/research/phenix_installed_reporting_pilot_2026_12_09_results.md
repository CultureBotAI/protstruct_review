# 1SAR installed reporting pilot — attempt 01 (2026-12-09)

The registered one-cycle PHENIX run completed, and corrected offline replay and
installed Python, CLI and read-only MCP reporting passed. This establishes a
bounded reporting path for retained execution evidence. It does not establish
refinement benefit: the retained reflection check reports `not_preserved`.

## Run and original outcome

The [December 8 plan](phenix_installed_reporting_pilot_2026_12_08.md), SHA-256
`08098a8e0945f11ba9b41b5c9a0bdd66b836338eb897f0ae5655b97d073dd291`, was
unchanged. The result-free registration was
[commit 1ce28c6275379f7ac9f8ac9eeec8166a73887364](https://github.com/CultureBotAI/protstruct_review/commit/1ce28c6275379f7ac9f8ac9eeec8166a73887364).

The single native run used the retained original 1SAR model and MTZ, with the
separately measured PHENIX 2.0-5936 build. It ran on December 9 from 20:25:32 to
20:25:50 UTC: one macrocycle, individual-site refinement, no ordered solvent,
no N/Q/H flips and no weight optimization. No PHENIX agent host or controller
was executed.

The [raw attempt](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/attempt01/)
retains native and worker return codes of 0, seven nonempty outputs, and verified
absence of the owned process group after cleanup. The outer collector returned
2 with `Persisted report contradicts the replayed evidence`. Its original
manifest remains unchanged at SHA-256
`9b162742515fe2bebcd32021105d1d276eea6eb5cc129fa27f13a0e85be7ac1d`.

[Issue 1970](https://github.com/CultureBotAI/protstruct_review/issues/1970)
identified a tuple-versus-JSON representation mismatch in collector-owned
report handling. The corrected collector passed offline replay with return 0;
its JSON result equals the originally persisted report. No native retry was
performed. The canonical reflection-retention implementation remained unchanged.
The correction had 25 collector tests, 18 retained-reader tests, Ruff and a
separate read-only fix review. These checks do not replace the pending final
hermetic gate and exact-head CI.

The [derived replay](data/phenix_reporting_pilot_2026_12_09/corrected-offline-replay.json)
is separate from the original failed collector outcome. The
[execution-source archive](../../scripts/adhoc/source_history/phenix_reporting_attempt01_2026_12_09/README.md)
binds the original collector and saved invocation; later code is not credited
as the source of the native run.

## Reflection and claim limits

December 11 follow-up: the [per-reflection comparison](1sar_pilot_reflection_trace_2026-12-11.md)
traces the 11 invalidated observations and identifies which columns contain values on the
14 added rows. The historical all-NaN count below covers the selected observation and flag columns.

The retained check reports 11 invalidated reflection rows: eligible rows change
from 7,228 to 7,217. The free count remains 723. Fourteen added rows are reported
as all-NaN. The output is a combined exported MTZ, not evidence that the original
reflection domain was preserved. These observations do not support a successful
scientific comparison or a refinement-benefit claim.

The new output's producer-reported R-free is 0.3396. It belongs to this exact
one-cycle output, separately from historical iter1's 0.2364 and packaged R4's
0.2116. They are different jobs and are not presented as a causal trajectory or
independent measurements. The native PDB's unresolved PHENIX version text remains
raw; the separately measured 2.0-5936 build is distinct evidence. Artifact hashes
and process receipts do not attest the loaded runtime.

The [pair](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/pair.json)
and [job descriptor](../../data/coscientists/openscientist/phenix_reporting_pilot_2026_12_09/descriptor.json)
bind the exact model and ordered dataset identities. The
[installed actual report](data/phenix_reporting_pilot_2026_12_09/installed-actual-report.json)
keeps the report informational and the retention failure visible.

## Installed acceptance checkpoint

| Environment and route | Retained acceptance |
| --- | --- |
| Fresh Python 3.12.11, base wheel | [Wheel base receipt](data/phenix_reporting_pilot_2026_12_09/wheel-base-complete.json) |
| Wheel with local MCP SDK 2.3.0 | [Agent-extra receipt](data/phenix_reporting_pilot_2026_12_09/wheel-agent-complete.json) and [stdio exchange](data/phenix_reporting_pilot_2026_12_09/local-sdk-exchange.json) |
| Direct sdist installation, Python 3.12 | [Sdist receipt](data/phenix_reporting_pilot_2026_12_09/sdist-base-complete.json) |
| Base wheel, Python 3.11.11 | [Python 3.11 receipt](data/phenix_reporting_pilot_2026_12_09/py311-base-complete.json) |

The four report cases were the historical import, an owned complete synthetic
capture, an owned incomplete synthetic capture, and the actual pilot. Their
API, CLI and MCP evidence agreed. The local SDK exchange retained nine events:
one tool listing, four valid calls and four refused or unknown calls. Inputs,
installed source, resource, example and documentation files, and the acceptance
helper remained unchanged. These checks
invoked no native tools.

The first setup refused a checkout-local descriptor before producing a report;
that refusal remains retained. A fresh acceptance run used an external evidence
copy. This local MCP exchange proves the installed stdio interface only, not
interoperability with an installed PHENIX agent host.

Acceptance-checkpoint artifacts were:

- Wheel SHA-256:
  `de55bd9b1bed51bb267d09c3153c956681f8df9ae3266cbd8ffa3bdc4195c398`.
- Sdist SHA-256:
  `40d26461f2d15ef5d762f86bae8d6329fb240f175a693396af93cea66d94546c`.
- The wheel rebuilt from the sdist was byte-identical to the checked wheel.

These are tested checkpoint artifacts, not published final release assets.
The final documentation and evidence set still needs its required gate and
exact-head CI; final release artifacts must be built and rebound to their own
checksums. No merge or release completion is claimed here.

Provider selection remains null. Development, held-out enrollment, result-free
freeze, study execution and outcomes readiness flags remain false; outcomes and
pass-criterion bindings remain empty. The bounded pilot does not release the
wider study or the REFMAC F3/Attempt 05 hold.
