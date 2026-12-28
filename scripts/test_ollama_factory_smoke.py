"""Hermetic checks for the opt-in, constructor-only Ollama adapter."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adhoc import ollama_factory_smoke_2026_12_28 as smoke  # noqa: E402


class SyntheticChat(SimpleNamespace):
    model_fields = {"reasoning": object()}


def synthetic_factory(**kwargs):
    chat = SyntheticChat(
        model=kwargs["llm_model_name"], temperature=kwargs["temperature"], num_ctx=kwargs["num_ctx"],
        seed=kwargs["seed"], base_url=kwargs["ollama_base_url"], num_predict=4096, reasoning=False,
    )
    embedding = SimpleNamespace(model=kwargs["embedding_model_name"], base_url=kwargs["ollama_base_url"])
    return chat, embedding


class OllamaFactorySmokeTests(unittest.TestCase):
    def setUp(self):
        scratch = smoke.manifest.REPO_ROOT / ".temp"
        scratch.mkdir(exist_ok=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="ollama-fixture-", dir=scratch)))

    def test_sentinels_require_a_real_dated_selection(self):
        self.assertNotEqual(smoke.CHAT, smoke.EMBED)
        for model in (smoke.CHAT, smoke.EMBED):
            self.assertTrue(model.startswith("synthetic-constructor-only-"))
            with self.assertRaisesRegex(ValueError, "requires an explicit valid calendar date"):
                smoke.snapshot._validate_dated_snapshot_id(model, field_name="snapshot_id")

    def test_canary_and_all_six_construct_each_slot(self):
        for slots, count in ((smoke.CANARY, 1), (smoke.snapshot.CANONICAL_ARM_ROLE_SLOTS, 6)):
            factory = Mock(side_effect=synthetic_factory)
            rows = smoke.construct_slots(factory, slots)
            self.assertEqual([(row["arm"], row["role"]) for row in rows], list(slots))
            self.assertEqual(factory.call_count, count)
            for call, row in zip(factory.call_args_list, rows, strict=True):
                self.assertEqual(call.kwargs, {
                    "provider": "ollama", "llm_model_name": smoke.CHAT, "embedding_model_name": smoke.EMBED,
                    "temperature": 0.0, "ollama_base_url": "http://localhost:11434",
                    "num_ctx": 8192, "seed": 42, "json_mode": False,
                })
                self.assertEqual(row["mismatched_fields"], [])
                self.assertIs(row["observed"]["think"], False)
        self.assertEqual(smoke.CANARY, (("1b", "llm"),))

    def test_reads_both_objects_and_refuses_ignored_or_coerced_fields(self):
        def altered(**kwargs):
            chat, embedding = synthetic_factory(**kwargs)
            chat.model, chat.temperature, chat.num_ctx, chat.num_predict, chat.seed = "", False, 1, 2, 3
            chat.base_url, embedding.model, embedding.base_url = "wrong", "wrong", "wrong"
            chat.think, chat.reasoning = False, None
            return chat, embedding

        row, = smoke.construct_slots(altered, smoke.CANARY)
        self.assertEqual(set(row["mismatched_fields"]), {
            "model", "temperature", "num_ctx", "num_predict", "seed", "think", "base_url",
            "embedding_model", "embedding_base_url",
        })
        with patch.object(SyntheticChat, "model_fields", {}):
            row, = smoke.construct_slots(altered, smoke.CANARY)
        self.assertIsNone(row["think_field"])
        self.assertIn("think", row["mismatched_fields"])

    def test_only_matching_factory_bytes_execute(self):
        path = self.root / smoke.FACTORY
        path.parent.mkdir(parents=True)
        path.write_text("def get_llm_and_embeddings():\n    return 'synthetic factory'\n")
        (path.parent / "__init__.py").write_text("raise AssertionError('package imported')\n")
        pin = sha256(path.read_bytes()).hexdigest()
        witness = self.root / smoke.manifest.STATIC_LANGCHAIN_WITNESS_PATH
        witness.parent.mkdir(parents=True)
        witness.write_text(json.dumps({"files": [{"path": f"PHENIX_PREFIX/{smoke.FACTORY}", "sha256": pin}]}))
        with patch.multiple(smoke.manifest, REPO_ROOT=self.root,
                            STATIC_LANGCHAIN_WITNESS_SHA256=sha256(witness.read_bytes()).hexdigest()):
            factory, observed_pin = smoke.load_factory(self.root)
            self.assertEqual((factory(), observed_pin), ("synthetic factory", pin))
            path.write_text("raise AssertionError('changed source executed')\n")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                smoke.load_factory(self.root)
            witness.write_text("{}")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                smoke.load_factory(self.root)

    def test_installed_manifest_and_live_metadata_must_agree_with_pins(self):
        installed = self.root / "installed.txt"
        installed.write_bytes(smoke.PINS.read_bytes())
        site = self.root / "site"
        for line in installed.read_text().splitlines():
            name, version = line.split("==")
            info = site / f"{name.replace('-', '_')}-{version}.dist-info"
            info.mkdir(parents=True)
            (info / "METADATA").write_text(f"Name: {name}\nVersion: {version}\n")
        self.assertEqual(smoke.check_distributions(installed, site), sha256(installed.read_bytes()).hexdigest())
        meta = site / "langchain_core-1.9.7.dist-info/METADATA"
        meta.write_text("Name: langchain_core\nVersion: 0\n")
        with self.assertRaisesRegex(ValueError, "versions differ for langchain-core"):
            smoke.check_distributions(installed, site)
        installed.write_text("langchain-core==0\n")
        with self.assertRaisesRegex(ValueError, "installed.txt differs"):
            smoke.check_distributions(installed, site)

    def test_launcher_uses_designated_python_empty_home_and_allowlisted_env(self):
        venv = self.root / ".venv"
        venv.mkdir()
        (venv / "pyvenv.cfg").touch()

        def observe(argv, *, cwd, env, stdin, check):
            self.assertEqual(argv[:4], [str(venv / "bin/python"), "-I", "-B", "-S"])
            self.assertEqual(argv[argv.index("--mode") + 1], "canary")
            self.assertEqual(env, {"HOME": str(cwd), "TMPDIR": str(cwd), "NO_PROXY": "*"})
            self.assertEqual(list(cwd.iterdir()), [])
            self.assertEqual(stdin, subprocess.DEVNULL)
            return subprocess.CompletedProcess(argv, 3)

        with patch("toolchain.PHENIX_BIN", self.root / "phenix_bin"), patch.object(
            smoke.subprocess, "run", side_effect=observe,
        ):
            self.assertEqual(smoke.launch(self.root, "canary"), 3)

        # Exercise the public CLI and real isolated interpreter startup. A deliberately
        # wrong manifest stops the fixture before any factory or provider can load.
        (venv / "bin").mkdir()
        (venv / "bin/python").symlink_to(Path(sys.executable).resolve())
        (self.root / "installed.txt").write_text("synthetic==0\n")
        run = subprocess.run([
            sys.executable, "-I", "-B", "-S", smoke.__file__, "--env-root", str(self.root), "--mode", "canary",
        ], env=smoke.clean_environment(self.root) | {"PROTSTRUCT_PHENIX_BIN": str(self.root / "phenix_bin")},
            capture_output=True, text=True)
        self.assertEqual(run.returncode, 1, run.stderr)
        expected = "installed.txt differs" if sys.version_info[:2] == (3, 12) else "Python 3.12"
        self.assertIn(expected, run.stderr)

    def test_eager_socket_and_resolution_abort_even_if_caught(self):
        for event in ("socket.__new__", "socket.getaddrinfo", "socket.connect", "subprocess.Popen"):
            with self.subTest(event=event):
                run = self.run_fixture(event)
                self.assertEqual(run.returncode, 3, run.stderr)
                self.assertIn(f"Ollama smoke blocked {event}", run.stderr)
                self.assertEqual(run.stdout, "")

    def test_worker_modes_report_observations_and_exit_on_mismatch(self):
        for mode, count, status in (("canary", 1, 0), ("all-six", 6, 1)):
            run = self.run_fixture(mode)
            self.assertEqual(run.returncode, status, run.stderr)
            report = json.loads(run.stdout)
            self.assertEqual(len(report["roles"]), count)
            self.assertIs(report["constructor_fields_match"], status == 0)
            self.assertIsNone(report["selected_identifier"])
            self.assertFalse(report["execution_authorized"])
            if status:
                self.assertEqual([r["mismatched_fields"] for r in report["roles"]], [["think"]] * count)

    def run_fixture(self, scenario):
        return subprocess.run(
            [sys.executable, "-I", "-B", "-S", __file__, "--worker-fixture", str(self.root), scenario],
            cwd=self.root, env=smoke.clean_environment(self.root), capture_output=True, text=True,
        )


def worker_fixture(root, scenario):
    def inspect(*args):
        if scenario in ("canary", "all-six"):
            return "synthetic pins"
        try:
            if scenario == "socket.__new__":
                import socket
                socket.socket().close()
            else:
                # Exercise resolution, connect and spawn events without calling an endpoint or executable.
                sys.audit(scenario)
        except Exception:
            pass
        raise AssertionError("external operation survived")

    def construct(**kwargs):
        chat, embedding = synthetic_factory(**kwargs)
        if scenario == "all-six":
            chat.reasoning = None
        return chat, embedding

    with patch.object(smoke, "check_distributions", side_effect=inspect), patch.object(
        smoke, "load_factory", return_value=(construct, "synthetic source"),
    ), patch.object(
        sys, "executable", str(root / ".venv/bin/python"),
    ), patch.object(sys, "version_info", (3, 12)):
        return smoke.worker(root, root, scenario)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker-fixture":
        sys.exit(worker_fixture(Path(sys.argv[2]), sys.argv[3]))
    else:
        unittest.main()
