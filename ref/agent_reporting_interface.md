# Read-only retained-job reporting over MCP

`scripts/assessment_mcp.py` exposes the repository's
`report_retained_job(descriptor_path: Path) -> dict` through one official MCP
SDK tool, `retained_job_report(job_id: str)`. The launcher supplies the exact
job-ID-to-descriptor mapping. A request selects one of those IDs; it cannot
choose a filesystem path or launch a structural-biology program.

This is an internal reporting interface for already retained evidence. The
descriptor format and report meanings belong to
[`retained_phenix_job.md`](retained_phenix_job.md). The transport returns the
complete core report, including unavailable coverage, historical failures,
source identities, reported claims, informational status, and scientific holds.
Transport success does not turn a job-reported value into an independent
observation or establish refinement improvement.

## Install and launch

Use the repository-selected Python 3.12 and locked dependencies:

```bash
uv sync --locked --extra benchmark --extra agent
```

The `agent` extra pins the plain official `mcp==2.3.0` SDK. The default `dev`
group has the same exact dependency so the mandatory benchmark gate and CI run
the real protocol test. No provider SDK or MCP CLI extra is required. A missing
SDK produces an explicit launch error; an incompatible version is refused, and
a broken installed import remains a failure.

Supply each permitted descriptor explicitly at launch. Replace the example
paths below with the actual descriptors you intend to disclose:

```bash
uv run --locked --extra benchmark --extra agent -- python -B scripts/assessment_mcp.py \
  --job control /path/to/owned-control-descriptor.json \
  --job start /path/to/retained-start-descriptor.json
```

The executable sets `sys.dont_write_bytecode=True` before every non-builtin
import, so application and SDK imports, including request-time lazy imports,
do not create or update Python bytecode caches. The documented `-B` also
suppresses interpreter-startup caches, which can occur before application
source runs. Include `-B` in an MCP host's Python argument list for that same
no-cache launch. An embedding host that imports `create_server` controls its
own interpreter's startup and bytecode policy.

Job IDs are case-sensitive, 1–64 letters/digits/dots/underscores/hyphens, starting
with a letter or digit. Empty allowlists, duplicate IDs, malformed IDs, missing
descriptors, and non-file descriptors are refused before serving. Launch paths
are resolved to regular files and copied into the service's allowlist; jobs are
never discovered by scanning a directory. The launcher controls which
descriptors and retained evidence are available to its client.

The process serves **stdio only**. Connect it using an MCP host's stdio command
configuration or the official SDK's `Client(StdioServerParameters(...))`.
Stdout carries the protocol; launch diagnostics go to stderr. There is no
HTTP/listening option, provider connection, execution tool, file-writing tool,
or general filesystem resource.

## Request and result

The tool description lists the launch-allowlisted IDs without descriptor paths.
The advertised tool accepts one argument:

```json
{"job_id": "control"}
```

The response's `structured_content` is the core report dictionary, without a
second transport-owned scientific summary. Unknown IDs, including path-like
strings, return a tool error. No request field is used to select a descriptor
path. The pinned SDK may ignore additional undeclared argument keys; those keys
have no lookup authority and cannot override the launch binding. Evidence
refusals from `JobEvidenceError` or an unavailable local file remain explicit tool errors rather than empty
successful reports. Unexpected implementation failures stay errors and are not
converted into an unavailable scientific result.

The tool advertises the SDK annotations `read_only_hint=True` and
`open_world_hint=False`. These are behavioral hints for clients, **not security
controls**. The actual boundary is the fixed launch allowlist and the core's
descriptor/source admission. The service is not an operating-system sandbox;
choose descriptors whose reports, including retained commands, paths and
provenance, are appropriate for the connected client. The handler reads retained
bytes and returns a dictionary; callers decide whether to persist the response.

## Three distinct PHENIX interface boundaries

| Interface | What this service establishes |
|---|---|
| Repository-owned descriptor/report | Implemented internal file contract, exposed through the official MCP SDK. Owned synthetic fixtures and retained local job evidence keep their source classifications. |
| Current documented `phenix.agent` / `phenix.mcp_server` proposal | A separate upstream interface. No current PHENIX MCP payload, client interoperability result, installed server, or runtime enforcement is established by this adapter. A future reader needs a retained payload, exact producer/source version, and field mapping. |
| Installed PHENIX 2.0-5936 planner witness | Historical `libtbx.langchain` source evidence, separate from the current interface. The source witness is not proof that the current MCP server exists in that installation or has been exercised. |

The separately documented `phenix.ai_agent` plan-driven pipeline also has its
own session/output conventions. Neither a profile nor a successful report
exchange proves mandatory runtime interception or agent superiority.

For the retained 1SAR START capture, the PHENIX branch represents validation and
preparation. Its prepared intermediate remains an intermediate, with no invented
refined final model or pair benefit. Scientific admission/causality limits,
missing R7 coordinates, the separate 1NAR question, and held REFMAC follow-up
remain unchanged.

## Protocol verification and source pins

`scripts/test_assessment_mcp.py` uses the installed official SDK client to launch
the real stdio server. It checks tool discovery, actual annotations/schema,
successful structured-report exchange against the core API, unknown/path-like
ID refusal, inability to override a descriptor with an argument, evidence-error
propagation, and unchanged fixture inputs. Its normal executable launch uses
neither `-B` nor a bytecode-suppression environment variable, so the test checks
the application's own protection. A fresh controlled cache prefix is compared
with a separate plain-interpreter startup inventory; any additional or changed
cache artifact fails. Existing caches are not deleted. The documented `-B`
launch additionally suppresses those pre-application startup writes. These are
protocol and read-only reporting checks; they perform no native scientific
execution or provider call.

```bash
uv run --locked --extra benchmark --extra agent -- python scripts/test_assessment_mcp.py
```

The normal required locked benchmark gate discovers this test; there is no
optional skip for a missing or broken SDK. Full gate and reviewed-head
Linux/macOS CI are separate acceptance requirements.

The implementation follows the official release-tag
[v2.3.0 README](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/README.md)
and [tool documentation](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/docs/servers/tools.md),
retained with acquisition provenance under
`.orchestration/evidence/8270-approved-roadmap-2026-12-08/mcp-v2.3.0-sources/`.
The installed 2.3.0 source supplies the exact `MCPServer.run`, tool registration,
`ToolAnnotations`, `Client`, and `StdioServerParameters` APIs. `uv.lock` pins the
installed distributions; this implementation does not infer APIs from SDK main
or from the separate PHENIX installation.
