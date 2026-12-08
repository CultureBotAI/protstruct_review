#!/usr/bin/env python3
"""Exercise the real official-SDK stdio protocol over owned retained-job fixtures."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

if importlib.util.find_spec("mcp") is None:
    raise RuntimeError("MCP protocol tests require the locked default dev dependency mcp==2.3.0")

from mcp import Client
from mcp.client.stdio import StdioServerParameters, get_default_environment

from adhoc.retained_phenix_job_example_2026_12_08 import build_example
import assessment_mcp
from retained_phenix_job import report_retained_job


ROOT = Path(__file__).resolve().parent.parent


def without_invocation_dates(value: Any) -> Any:
    """Separate fresh report-generation instants from all other returned content."""
    if isinstance(value, dict):
        return {key: without_invocation_dates(item) for key, item in value.items()
                if key != "generated_at"}
    if isinstance(value, list):
        return [without_invocation_dates(item) for item in value]
    return value


def file_inventory(root: Path) -> dict[str, str]:
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*") if path.is_file()}


class TestLaunchBindings(unittest.TestCase):
    def test_empty_duplicate_malformed_and_unavailable_bindings_refuse(self) -> None:
        temp_root = ROOT / ".temp"
        temp_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="mcp-bindings-", dir=temp_root) as temporary:
            root = Path(temporary)
            descriptor = root / "descriptor.json"
            descriptor.write_text("{}\n", encoding="utf-8")
            for entries, message in (
                ([], "At least one"),
                ([("job", descriptor), ("job", descriptor)], "Duplicate"),
                ([("../job", descriptor)], "Job IDs"),
                ([("job", root / "missing.json")], "unavailable"),
                ([("job", root)], "regular file"),
            ):
                with self.subTest(message=message), self.assertRaisesRegex(
                        assessment_mcp.AgentConfigurationError, message):
                    assessment_mcp.bind_jobs(entries)
            self.assertEqual(assessment_mcp.bind_jobs([("job", descriptor)]),
                             {"job": descriptor.resolve()})

    def test_missing_sdk_has_an_explicit_error(self) -> None:
        with patch.object(assessment_mcp.importlib.util, "find_spec", return_value=None):
            with self.assertRaisesRegex(assessment_mcp.AgentConfigurationError, "MCP SDK missing"):
                assessment_mcp.create_server({})

    def test_discoverable_sdk_missing_metadata_has_actionable_error_with_cause(self) -> None:
        missing_metadata = assessment_mcp.importlib.metadata.PackageNotFoundError("mcp")
        with (
            patch.object(assessment_mcp.importlib.util, "find_spec", return_value=object()) as discover,
            patch.object(assessment_mcp.importlib.metadata, "version",
                         side_effect=missing_metadata) as version,
        ):
            try:
                assessment_mcp.create_server({})
            except assessment_mcp.AgentConfigurationError as error:
                self.assertIs(error.__cause__, missing_metadata)
                self.assertIn("mcp", str(error).lower())
                self.assertIn("metadata", str(error).lower())
                self.assertIn("uv sync --locked --extra benchmark --extra agent", str(error))
            except Exception as error:
                self.fail(
                    "create_server must translate missing MCP distribution metadata into "
                    f"AgentConfigurationError with the original cause; got {type(error).__name__}: {error}"
                )
            else:
                self.fail("create_server accepted discoverable MCP without distribution metadata")
        discover.assert_called_once_with("mcp")
        version.assert_called_once_with("mcp")

    def test_cli_discoverable_sdk_missing_metadata_refuses_without_running_server(self) -> None:
        temp_root = ROOT / ".temp"
        temp_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="mcp-missing-metadata-", dir=temp_root) as temporary:
            descriptor = Path(temporary) / "descriptor.json"
            descriptor.write_text("{}\n", encoding="utf-8")
            before = descriptor.read_bytes()
            stdout, stderr = io.StringIO(), io.StringIO()
            missing_metadata = assessment_mcp.importlib.metadata.PackageNotFoundError("mcp")
            # Resolve the installed SDK run hook before replacing metadata lookup.
            # Keep the real main/create_server/binding path; serving is a tripwire.
            with (
                patch("mcp.server.MCPServer.run",
                      side_effect=AssertionError("Server must not run without MCP metadata")) as run,
                patch.object(assessment_mcp.importlib.util, "find_spec", return_value=object()) as discover,
                patch.object(assessment_mcp.importlib.metadata, "version",
                             side_effect=missing_metadata) as version,
                redirect_stdout(stdout), redirect_stderr(stderr),
            ):
                try:
                    status = assessment_mcp.main(["--job", "job", str(descriptor)])
                except Exception as error:
                    self.fail(
                        "main must handle missing MCP metadata through AgentConfigurationError, "
                        "write its stderr refusal and return 2; "
                        f"got {type(error).__name__}: {error}"
                    )
            self.assertEqual(status, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("MCP launch refused:", stderr.getvalue())
            self.assertIn("metadata", stderr.getvalue().lower())
            self.assertIn("uv sync --locked --extra benchmark --extra agent", stderr.getvalue())
            run.assert_not_called()
            discover.assert_called_once_with("mcp")
            version.assert_called_once_with("mcp")
            self.assertEqual(descriptor.read_bytes(), before)

    def test_wrong_sdk_version_still_refuses(self) -> None:
        with (
            patch.object(assessment_mcp.importlib.util, "find_spec", return_value=object()),
            patch.object(assessment_mcp.importlib.metadata, "version", return_value="0.0.0"),
            self.assertRaisesRegex(assessment_mcp.AgentConfigurationError, "requires mcp==2.3.0"),
        ):
            assessment_mcp.create_server({})

    def test_broken_installed_sdk_import_remains_an_import_failure(self) -> None:
        with (
            patch.object(assessment_mcp.importlib.util, "find_spec", return_value=object()),
            patch.object(assessment_mcp.importlib.metadata, "version",
                         return_value=assessment_mcp.SDK_VERSION),
            patch.dict(sys.modules, {"mcp.server": None}),
            self.assertRaisesRegex(ModuleNotFoundError, "mcp.server"),
        ):
            assessment_mcp.create_server({})


class TestStdioProtocol(unittest.IsolatedAsyncioTestCase):
    async def test_cold_launch_reports_only_allowlisted_jobs_without_application_cache_writes(self) -> None:
        temp_root = ROOT / ".temp"
        temp_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="mcp-protocol-", dir=temp_root) as temporary:
            root = Path(temporary)
            evidence = root / "evidence"
            evidence.mkdir()
            output = evidence / "examples"
            examples = build_example(output)
            success = output / examples["owned_success"]["descriptor"]
            failed = output / examples["owned_failed"]["descriptor"]
            unlisted = output / examples["native_start"]["descriptor"]
            broken = evidence / "rejected-descriptor.json"
            broken.write_text("{}\n", encoding="utf-8")
            expected = {"control": report_retained_job(success),
                        "failed": report_retained_job(failed)}
            before = file_inventory(evidence)
            startup_cache = root / "interpreter-startup-cache"
            application_cache = root / "cold-server-cache"
            startup_cache.mkdir()
            application_cache.mkdir()
            parameters = StdioServerParameters(
                command=sys.executable,
                args=[str(ROOT / "scripts/assessment_mcp.py"),
                      "--job", "control", str(success),
                      "--job", "failed", str(failed),
                      "--job", "broken", str(broken)],
                cwd=ROOT,
                env={"PATH": str(root / "unavailable-native-bin"),
                     "PYTHONPYCACHEPREFIX": str(application_cache), "PYTHONNOUSERSITE": "1",
                     "PROTSTRUCT_PHENIX_BIN": str(root / "unavailable-phenix-bin"),
                     "PROTSTRUCT_CCP4_SETUP": str(root / "unavailable-ccp4-setup.sh")},
            )
            # Neither launch suppresses bytecode externally. The SDK inherits only
            # its minimal environment, excluding the parent's Python cache flags.
            # A separate cold interpreter records startup writes (for example a
            # virtualenv .pth hook) before application source can control imports.
            startup_environment = get_default_environment() | parameters.env | {
                "PYTHONPYCACHEPREFIX": str(startup_cache),
            }
            subprocess.run([sys.executable, "-c", "pass"], cwd=ROOT,
                           env=startup_environment, check=True, capture_output=True,
                           text=True, timeout=30)
            startup_files = file_inventory(startup_cache)
            self.assertEqual(file_inventory(application_cache), {})
            async with Client(parameters, read_timeout_seconds=30) as client:
                listing = await client.list_tools()
                self.assertEqual([tool.name for tool in listing.tools], ["retained_job_report"])
                tool, = listing.tools
                self.assertTrue(tool.annotations.read_only_hint)
                self.assertFalse(tool.annotations.open_world_hint)
                self.assertEqual(set(tool.input_schema["properties"]), {"job_id"})
                self.assertEqual(tool.input_schema["required"], ["job_id"])
                self.assertIn("control", tool.description)
                self.assertNotIn(str(success), tool.description)
                self.assertEqual((await client.list_resources()).resources, [])
                self.assertEqual((await client.list_prompts()).prompts, [])

                for job_id in ("unlisted", str(unlisted), "../outside", "/etc/passwd"):
                    with self.subTest(job_id=job_id):
                        refused = await client.call_tool("retained_job_report", {"job_id": job_id})
                        self.assertTrue(refused.is_error)
                        self.assertIn("Unknown job_id", " ".join(
                            item.text for item in refused.content if item.type == "text"))
                refused = await client.call_tool("retained_job_report", {"job_id": "broken"})
                self.assertTrue(refused.is_error)
                self.assertIn("Retained evidence refused", " ".join(
                    item.text for item in refused.content if item.type == "text"))
                path_only = await client.call_tool("retained_job_report", {"descriptor_path": str(unlisted)})
                self.assertTrue(path_only.is_error)

                for job_id, report in expected.items():
                    result = await client.call_tool("retained_job_report", {"job_id": job_id})
                    self.assertFalse(result.is_error)
                    self.assertIsInstance(result.structured_content, dict)
                    self.assertEqual(without_invocation_dates(result.structured_content),
                                     without_invocation_dates(report))
                # The SDK ignores undeclared extra arguments; they cannot change the
                # descriptor binding, even when they name another valid descriptor.
                override = await client.call_tool("retained_job_report", {
                    "job_id": "control", "descriptor_path": str(failed),
                })
                self.assertFalse(override.is_error)
                self.assertEqual(without_invocation_dates(override.structured_content),
                                 without_invocation_dates(expected["control"]))
            self.assertEqual(file_inventory(evidence), before)
            unexpected_cache = sorted(
                path for path, digest in file_inventory(application_cache).items()
                if startup_files.get(path) != digest
            )
            self.assertFalse(
                unexpected_cache,
                f"MCP launch wrote {len(unexpected_cache)} non-startup cache artifacts; "
                f"examples: {unexpected_cache[:12]}",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
