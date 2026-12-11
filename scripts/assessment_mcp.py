#!/usr/bin/env python3
"""Expose launch-allowlisted retained-job reports through the official MCP stdio SDK."""

import sys

if __name__ == "__main__":
    # Apply before every non-builtin import, including lazily loaded report/SDK code.
    sys.dont_write_bytecode = True

import argparse
from collections.abc import Iterable, Mapping
import importlib.metadata
import importlib.util
from pathlib import Path
import re
from typing import Any

if __package__:
    from .retained_phenix_job import JobEvidenceError, report_retained_job
else:
    from retained_phenix_job import JobEvidenceError, report_retained_job


SDK_VERSION = "2.3.0"
JOB_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")


class AgentConfigurationError(ValueError):
    """The launch allowlist or required SDK is unavailable."""


def bind_jobs(entries: Iterable[tuple[str, str | Path]]) -> dict[str, Path]:
    """Bind explicit launch IDs to regular descriptor files; never scan for jobs."""
    jobs: dict[str, Path] = {}
    for job_id, descriptor in entries:
        if not isinstance(job_id, str) or JOB_ID.fullmatch(job_id) is None:
            raise AgentConfigurationError("Job IDs must be 1–64 letters, digits, dots, underscores, or hyphens, starting with a letter or digit")
        if job_id in jobs:
            raise AgentConfigurationError(f"Duplicate job ID: {job_id}")
        try:
            path = Path(descriptor).resolve(strict=True)
        except (OSError, RuntimeError) as error:
            raise AgentConfigurationError(f"Descriptor unavailable for job {job_id}") from error
        if not path.is_file():
            raise AgentConfigurationError(f"Descriptor must be a regular file for job {job_id}")
        jobs[job_id] = path
    if not jobs:
        raise AgentConfigurationError("At least one explicit job binding is required")
    return jobs


def create_server(job_descriptors: Mapping[str, str | Path]) -> Any:
    """Create one read-only tool over a copied launch allowlist, with no HTTP mode."""
    if importlib.util.find_spec("mcp") is None:
        raise AgentConfigurationError(
            "MCP SDK missing: install the exact beta artifact with its [agent] extra; in a checkout run uv sync --locked --extra benchmark --extra agent"
        )
    try:
        installed_version = importlib.metadata.version("mcp")
    except importlib.metadata.PackageNotFoundError as error:
        raise AgentConfigurationError(
            "MCP SDK metadata missing: install the exact beta artifact with its [agent] extra; in a checkout run uv sync --locked --extra benchmark --extra agent"
        ) from error
    if installed_version != SDK_VERSION:
        raise AgentConfigurationError(f"This interface requires mcp=={SDK_VERSION}")
    # Broken installed imports are failures, not an optional-dependency skip.
    from mcp.server import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError
    from mcp_types import ToolAnnotations

    jobs = bind_jobs(job_descriptors.items())
    server = MCPServer(
        "protstruct-retained-job-reports",
        instructions=("Read retained evidence for launch-allowlisted job IDs. Reports remain "
                      "informational; this service cannot run refinement or change scientific holds."),
    )

    @server.tool(description=("Return an informational retained-job report. Allowed job IDs: "
                              + ", ".join(sorted(jobs)) + "."),
                 annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
                 structured_output=True)
    def retained_job_report(job_id: str) -> dict[str, Any]:
        """Return an informational retained-job report for one launch-allowlisted job_id."""
        if job_id not in jobs:
            raise ToolError("Unknown job_id; only launch-allowlisted IDs are available")
        try:
            return report_retained_job(jobs[job_id])
        except (JobEvidenceError, OSError) as error:
            raise ToolError(f"Retained evidence refused: {error}") from error

    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--job", action="append", nargs=2, required=True,
                        metavar=("JOB_ID", "DESCRIPTOR"),
                        help="Bind one ID to an explicit descriptor file; repeat for each permitted job")
    args = parser.parse_args(argv)
    try:
        server = create_server(bind_jobs(args.job))
    except AgentConfigurationError as error:
        print(f"MCP launch refused: {error}", file=sys.stderr)
        return 2
    server.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
