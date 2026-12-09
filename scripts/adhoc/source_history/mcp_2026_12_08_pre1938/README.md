# Pre-#1938 MCP source — 2026-12-08

Exact source copies retained for Task8316's test-first correction of the
application bytecode side effect identified by independent review8312 and
filed issue #1938. These files are archival provenance, not runnable entry
points or current installation instructions. They preserve Task8302's server,
test, and guide before the regression or correction was edited.

| Archive | Original worktree-relative path | SHA-256 |
|---|---|---|
| `assessment_mcp.py.source` | `scripts/assessment_mcp.py` | `973403ac2e86874db4d2288075090731affb2022965de6a00e0db1d9fab02c72` |
| `test_assessment_mcp.py.source` | `scripts/test_assessment_mcp.py` | `e8d9c17dd4ece929ed8806ce0688dbb6f6e24fdd73e154956baf8fec8dd1e929` |
| `agent_reporting_interface.md.source` | `ref/agent_reporting_interface.md` | `b2f7166e746eacdb51ca17dd1b87b2cee87d0ccf1611c4a6c012daf9efc3c670` |

The original protocol fixture suppressed bytecode through both `-B` and
`PYTHONDONTWRITEBYTECODE=1`, while the documented executable launch lacked
that suppression. The source-only test-first phase replaces that hidden test
condition with an owned cold cache location and observes actual subprocess
imports. PRIMARY owns the old-source failure, corrected-source execution,
and retained results. The canonical handoff is
`.orchestration/reports/8316-mcp-no-bytecode-fix.md`.

No scientific inputs, reports, dependency versions, or core APIs are changed
by this archival copy or the launch correction.
