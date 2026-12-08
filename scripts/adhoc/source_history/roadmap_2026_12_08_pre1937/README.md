# Pre-#1937 operational recipes

These `.source` files preserve the exact recipe bytes used on 2026-12-08
before Task 8306 corrected their repository-root binding. They were copied
from the retained `recipes-before1937` evidence under
`.orchestration/evidence/8270-approved-roadmap-2026-12-08/`.

| Archive | SHA-256 |
|---|---|
| `snapshot_approved_roadmap_2026_12_08.sh.source` | `a7848ce423536a0ebd4d4866e0c7e1e508a407150744d19327adc3d790cd881b` |
| `validate_approved_roadmap_2026_12_08.sh.source` | `9e5d6b9cc76a91c15b51d3b5f6f44512b6371684afa9dd89cd3e7480b75f5731` |

The snapshot recipe produced the retained candidate snapshots for qualification
Task 8295, resource Task 8296, presentation Task 8301 and corrected resource
Task 8304. The validation recipe launched their corresponding locked gates.
Resource gate 8296 failed at the noncanonical scratch EVAL/QDS carriers filed
as #1936. PRIMARY stopped the other active gates before the #1937 edits; those
retained invocations are not completed acceptance results. Their source,
snapshots and logs remain separate evidence, without retroactive rewriting.

Issue #1937 found that branch/HEAD checks used the caller's directory without
enforcing the documented worktree-root invocation. A subdirectory could pass
those checks and produce a partial candidate inventory. The live recipes now
derive their physical owning root from `BASH_SOURCE[0]/../..` and reject a
different physical cwd before any evidence writes. Relative output arguments
retain their original root-relative meaning. These archives document the
earlier operational code; they add no scientific evidence or native result.
