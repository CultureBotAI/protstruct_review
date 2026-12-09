#!/usr/bin/env python3
"""Exercise the retained artifact step with the host's system Bash."""

from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "package-beta.yml"
STEP_NAME = "Inspect artifact closure and calculate release checksums"


class ArtifactClosureArgumentsTests(unittest.TestCase):
    def step_body(self):
        workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        matches = [
            step
            for step in workflow["jobs"]["installed"]["steps"]
            if step.get("name") == STEP_NAME
        ]
        self.assertEqual(len(matches), 1, "artifact inspection step must be unique")
        body = matches[0].get("run")
        self.assertIsInstance(body, str)
        self.assertTrue(body.strip(), "artifact inspection command must be present")
        return body

    def assert_arguments(self, *, rebuilt):
        with tempfile.TemporaryDirectory(prefix="protstruct beta workflow ") as temporary:
            root = Path(temporary).resolve()
            beta = root / "beta artifacts with spaces"
            executable = beta / "base" / "bin" / "python"
            executable.parent.mkdir(parents=True)
            captured = root / "captured arguments.bin"
            executable.write_text(
                "#!/bin/sh\n"
                "printf '%s\\0' \"$@\" > \"$CAPTURED_ARGUMENTS\"\n",
                encoding="ascii",
            )
            executable.chmod(0o700)
            (beta / "dist").mkdir()
            expected = [
                "-I",
                "scripts/adhoc/package_artifacts_2026_12_08.py",
                "--dist",
                str(beta / "dist"),
                "--output-dir",
                str(beta / "artifact-receipts"),
            ]
            if rebuilt:
                wheel = beta / "rebuilt" / "owned rebuilt wheel.whl"
                wheel.parent.mkdir()
                wheel.write_bytes(b"owned argument fixture; not a wheel\n")
                expected.extend(["--rebuilt-wheel", str(wheel)])
            step = root / "artifact step with spaces.sh"
            step.write_text(self.step_body(), encoding="utf-8")
            completed = subprocess.run(
                ["/bin/bash", str(step)],
                cwd=root,
                env={
                    "BETA_WORK": str(beta),
                    "CAPTURED_ARGUMENTS": str(captured),
                    "LC_ALL": "C",
                    "PATH": "/usr/bin:/bin",
                },
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(
                completed.returncode,
                0,
                f"actual workflow step failed: {completed.stderr}",
            )
            self.assertEqual(completed.stdout, "")
            self.assertEqual(completed.stderr, "")
            self.assertTrue(captured.is_file(), "argument recorder was not invoked")
            raw = captured.read_bytes()
            self.assertTrue(raw.endswith(b"\0"), "argument capture is incomplete")
            actual = [part.decode("utf-8") for part in raw[:-1].split(b"\0")]
            self.assertEqual(actual, expected)

    def test_no_rebuilt_directory_preserves_exact_arguments(self):
        self.assert_arguments(rebuilt=False)

    def test_rebuilt_wheel_and_space_paths_preserve_exact_arguments(self):
        self.assert_arguments(rebuilt=True)


if __name__ == "__main__":
    unittest.main()
