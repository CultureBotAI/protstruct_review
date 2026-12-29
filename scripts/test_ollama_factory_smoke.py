"""Hermetic checks for the opt-in, constructor-only Ollama adapter."""

import errno
from hashlib import sha256
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adhoc import ollama_factory_smoke_2026_12_28 as smoke  # noqa: E402


class ChatOllama(SimpleNamespace):
    # Local stand-ins for the class names and public Pydantic settings in the receipt.
    __module__ = "langchain_ollama.chat_models"
    model_fields = dict.fromkeys((*smoke.CHAT_FIELDS, "reasoning", "keep_alive"))
    model_extra = None

    def __init__(self, **settings):
        super().__init__(**settings)
        self.model_fields_set = set(settings)


class OllamaEmbeddings(SimpleNamespace):
    __module__ = "langchain_ollama.embeddings"
    model_fields = dict.fromkeys(("model", "base_url"))


def synthetic_factory(*, reasoning=False, **kwargs):
    chat = ChatOllama(
        model=kwargs["llm_model_name"], temperature=kwargs["temperature"], num_ctx=kwargs["num_ctx"],
        seed=kwargs["seed"], base_url=kwargs["ollama_base_url"], num_predict=4096, reasoning=reasoning,
        keep_alive="7m",
    )
    embedding = OllamaEmbeddings(model=kwargs["embedding_model_name"], base_url=kwargs["ollama_base_url"])
    return chat, embedding


def negative_factory(**kwargs):
    return synthetic_factory(**kwargs, reasoning=None)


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
        with patch.object(ChatOllama, "model_fields", {}):
            row, = smoke.construct_slots(altered, smoke.CANARY)
        self.assertIsNone(row["think_field"])
        self.assertIn("think", row["mismatched_fields"])

    def test_candidate_requires_all_three_pins_before_construction(self):
        witness = (smoke.manifest.REPO_ROOT / smoke.manifest.STATIC_LANGCHAIN_WITNESS_PATH).read_bytes()
        source, = (row for row in json.loads(witness)["files"]
                   if row["path"] == f"PHENIX_PREFIX/{smoke.FACTORY.as_posix()}")
        self.assertEqual(smoke.V1_PINS, {
            "static_witness_sha256": sha256(witness).hexdigest(), "factory_sha256": source["sha256"],
            "installed_sha256": sha256(smoke.PINS.read_bytes()).hexdigest(),
        })
        factory = Mock(side_effect=AssertionError("factory called after pin drift"))
        for key in smoke.V1_PINS:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "requires the witnessed"):
                smoke.construct_slots(factory, smoke.CANARY, adapter=smoke.EXPLICIT_REASONING_V1,
                                      pins={**smoke.V1_PINS, key: "different"})
        with self.assertRaisesRegex(ValueError, "requires the witnessed"):
            smoke.construct_slots(factory, smoke.CANARY, adapter=smoke.EXPLICIT_REASONING_V1)
        factory.assert_not_called()

    def test_candidate_refuses_original_drift_before_translation(self):
        mutations = (
            ("reasoning", False), ("reasoning", True), ("reasoning", 0), ("reasoning", "low"),
            ("think", 0), ("model", "other"), ("temperature", 0), ("num_ctx", 8192.0),
            ("num_predict", "4096"), ("seed", True), ("base_url", "other"),
            ("embedding_model", "other"), ("embedding_base_url", "other"),
            ("chat_class", None), ("embedding_class", None), ("missing_reasoning", None),
        )
        for field, value in mutations:
            def altered(**kwargs):
                chat, embedding = negative_factory(**kwargs)
                if field == "chat_class":
                    chat = SimpleNamespace(**vars(chat))
                elif field == "embedding_class":
                    embedding = SimpleNamespace(**vars(embedding))
                elif field.startswith("embedding_"):
                    setattr(embedding, field.removeprefix("embedding_"), value)
                elif field == "missing_reasoning":
                    del chat.reasoning
                else:
                    setattr(chat, field, value)
                return chat, embedding

            with self.subTest(field=field, value=value):
                row, = smoke.construct_slots(altered, smoke.CANARY,
                                             adapter=smoke.EXPLICIT_REASONING_V1, pins=smoke.V1_PINS)
                self.assertIsNotNone(row["factory_readback"])
                self.assertIsNone(row["adapted_readback"])
                self.assertIn("factory readback", row["adapter_error"])
        with patch.object(ChatOllama, "model_fields", {"think": None}):
            row, = smoke.construct_slots(negative_factory, smoke.CANARY,
                                         adapter=smoke.EXPLICIT_REASONING_V1, pins=smoke.V1_PINS)
            self.assertEqual(row["factory_readback"]["think_field"], "think")
            self.assertIsNone(row["adapted_readback"])
        for cls, field in ((ChatOllama, "num_ctx"), (OllamaEmbeddings, "base_url")):
            declared = cls.model_fields.copy()
            del declared[field]
            with self.subTest(undeclared=field), patch.object(cls, "model_fields", declared):
                row, = smoke.construct_slots(negative_factory, smoke.CANARY,
                                             adapter=smoke.EXPLICIT_REASONING_V1, pins=smoke.V1_PINS)
                self.assertIsNone(row["adapted_readback"])

    def test_candidate_constructs_from_returned_settings_and_verifies_actual_result(self):
        initialize = ChatOllama.__init__
        for field, value in (("reasoning", None), ("reasoning", 0), ("temperature", 0),
                             ("num_predict", 4), ("keep_alive", None)):
            adapted = []

            def cast(chat, **settings):
                initialize(chat, **settings)
                if settings["reasoning"] is False:
                    adapted.append(settings)
                    setattr(chat, field, value)

            with self.subTest(field=field, value=value), patch.object(ChatOllama, "__init__", cast):
                row, = smoke.construct_slots(negative_factory, smoke.CANARY,
                                             adapter=smoke.EXPLICIT_REASONING_V1, pins=smoke.V1_PINS)
                self.assertEqual(len(adapted), 1)
                self.assertEqual(adapted[0]["keep_alive"], "7m")
                self.assertIs(adapted[0]["reasoning"], False)
                self.assertEqual(row["factory_readback"]["mismatched_fields"], ["think"])
                self.assertIsNone(row["factory_readback"]["observed"]["think"])
                self.assertIsNotNone(row["adapter_error"])
                if field == "reasoning":
                    self.assertEqual(row["adapted_readback"]["mismatched_fields"], ["think"])
                else:
                    self.assertEqual(row["changed_other_chat_fields"], [field])

    def test_candidate_preserves_original_mutable_options_and_constructor_failures(self):
        initialize = ChatOllama.__init__

        def factory(**kwargs):
            chat, embedding = negative_factory(**kwargs)
            chat.model_extra = {"options": {"weights": [1]}}
            chat.options = chat.model_extra["options"]
            chat.model_fields_set.add("options")
            return chat, embedding

        for raises in (False, True):
            def adapt(chat, **settings):
                initialize(chat, **settings)
                if settings["reasoning"] is False:
                    if raises:
                        raise ValueError("fixture constructor failed")
                    chat.options["weights"][0] = True
                    chat.model_extra = {"options": chat.options}

            with self.subTest(raises=raises), patch.object(ChatOllama, "__init__", adapt):
                row, = smoke.construct_slots(factory, smoke.CANARY,
                                             adapter=smoke.EXPLICIT_REASONING_V1, pins=smoke.V1_PINS)
                self.assertIsNone(row["factory_readback"]["observed"]["think"])
                self.assertIsNotNone(row["adapter_error"])
                if raises:
                    self.assertIsNone(row["adapted_readback"])
                else:
                    self.assertEqual(row["changed_other_chat_fields"], ["options"])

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
            if adapter is None:
                self.assertNotIn("--adapter", argv)
            else:
                self.assertEqual(argv[argv.index("--adapter") + 1], adapter)
            self.assertEqual(env, {"HOME": str(cwd), "TMPDIR": str(cwd), "NO_PROXY": "*"})
            self.assertEqual(list(cwd.iterdir()), [])
            self.assertEqual(stdin, subprocess.DEVNULL)
            return subprocess.CompletedProcess(argv, 3)

        with patch("toolchain.PHENIX_BIN", self.root / "phenix_bin"), patch.object(
            smoke.subprocess, "run", side_effect=observe,
        ):
            for adapter in (None, smoke.EXPLICIT_REASONING_V1):
                self.assertEqual(smoke.launch(self.root, "canary", adapter), 3)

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

    def test_only_urllib3_import_probe_receives_a_catchable_refusal(self):
        run = self.run_fixture("urllib3-import")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("denied AF_INET6 creation", run.stderr)
        self.assertEqual(len(json.loads(run.stdout)["roles"]), 1)

        for scenario in ("other-module", "post-import", "other-host", "other-type", "other-family"):
            with self.subTest(scenario=scenario):
                run = self.run_fixture(scenario)
                self.assertEqual(run.returncode, 3, run.stderr)
                self.assertIn("Ollama smoke blocked socket.__new__ family=", run.stderr)
                self.assertEqual(run.stdout, "")

    def test_direct_socket_creation_aborts_for_every_tested_family(self):
        for family in ("AF_INET", "AF_INET6", "AF_UNIX"):
            with self.subTest(family=family):
                run = self.run_fixture(family)
                self.assertEqual(run.returncode, 3, run.stderr)
                self.assertIn(f"socket.__new__ family={int(getattr(socket, family))} ", run.stderr)
                self.assertEqual(run.stdout, "")

    def test_external_operations_abort_even_if_caught(self):
        for event in ("socket.getaddrinfo", "socket.gethostbyname", "socket.connect",
                      "socket.bind", "socket.sendto", "socket.sendmsg", "subprocess.Popen",
                      "os.exec", "os.posix_spawn", "os.system", "os.fork", "os.forkpty"):
            with self.subTest(event=event):
                run = self.run_fixture(event)
                self.assertEqual(run.returncode, 3, run.stderr)
                self.assertIn(f"Ollama smoke blocked {event}", run.stderr)
                self.assertNotIn("private-fixture-argument", run.stderr)
                self.assertIn("inspect", run.stderr)
                self.assertEqual(run.stdout, "")

    def test_worker_modes_report_observations_and_exit_on_mismatch(self):
        for mode, count, status in (("canary", 1, 0), ("negative-canary", 1, 1), ("all-six", 6, 1)):
            run = self.run_fixture(mode)
            self.assertEqual(run.returncode, status, run.stderr)
            report = json.loads(run.stdout)
            self.assertEqual(len(report["roles"]), count)
            self.assertIs(report["constructor_fields_match"], status == 0)
            self.assertIsNone(report["selected_identifier"])
            self.assertFalse(report["execution_authorized"])
            self.assertNotIn("adapter", report)
            if status:
                self.assertEqual([r["mismatched_fields"] for r in report["roles"]], [["think"]] * count)
                for row in report["roles"]:
                    self.assertIsNone(row["observed"]["think"])
                    self.assertEqual(row["think_field"], "reasoning")
                    self.assertNotIn("adapted_readback", row)

    def test_candidate_worker_requires_six_verified_role_pairs_for_all_six_proof(self):
        for scenario, slots, status, all_six in (
            ("v1-canary", smoke.CANARY, 0, False),
            ("v1-all-six", smoke.snapshot.CANONICAL_ARM_ROLE_SLOTS, 0, True),
            ("v1-sixth-drift", smoke.snapshot.CANONICAL_ARM_ROLE_SLOTS, 1, False),
        ):
            with self.subTest(scenario=scenario):
                run = self.run_fixture(scenario)
                self.assertEqual(run.returncode, status, run.stderr)
                report = json.loads(run.stdout)
                self.assertEqual(report["adapter"], smoke.EXPLICIT_REASONING_V1)
                self.assertIs(report["all_six_constructor_fields_match"], all_six)
                self.assertIs(report["constructor_fields_match"], status == 0)
                self.assertEqual(report["availability"], "not_assessed")
                self.assertEqual(report["runtime_binding"], "not_assessed")
                self.assertIsNone(report["selected_identifier"])
                self.assertIs(report["execution_authorized"], False)
                for key, pin in smoke.V1_PINS.items():
                    self.assertEqual(report[key], pin)
                for idx, (row, slot) in enumerate(zip(report["roles"], slots, strict=True)):
                    self.assertEqual((row["arm"], row["role"]), slot)
                    original, adapted = row["factory_readback"], row["adapted_readback"]
                    self.assertIsNone(original["observed"]["think"])
                    if scenario == "v1-sixth-drift" and idx == 5:
                        self.assertEqual(original["mismatched_fields"], ["seed", "think"])
                        self.assertIsNone(adapted)
                        self.assertIsNotNone(row["adapter_error"])
                        continue
                    self.assertEqual(original["mismatched_fields"], ["think"])
                    self.assertIsNone(row["adapter_error"])
                    self.assertEqual(row["changed_other_chat_fields"], [])
                    self.assertEqual(adapted["observed"], {**original["observed"], "think": False})
                    self.assertEqual(adapted["mismatched_fields"], [])
                    self.assertEqual(adapted["think_field"], "reasoning")
                    self.assertIs(adapted["observed"]["think"], False)

    def test_incomplete_or_duplicate_coverage_cannot_pass_all_six(self):
        for scenario in ("v1-incomplete", "v1-duplicate"):
            with self.subTest(scenario=scenario):
                run = self.run_fixture(scenario)
                self.assertEqual(run.returncode, 1, run.stderr)
                report = json.loads(run.stdout)
                self.assertTrue(all(row["adapter_error"] is None for row in report["roles"]))
                self.assertIs(report["constructor_fields_match"], False)
                self.assertIs(report["all_six_constructor_fields_match"], False)

    def run_fixture(self, scenario):
        return subprocess.run(
            [sys.executable, "-I", "-B", "-S", __file__, "--worker-fixture", str(self.root), scenario],
            cwd=self.root, env=smoke.clean_environment(self.root), capture_output=True, text=True,
        )


def worker_fixture(root, scenario):
    adapter = smoke.EXPLICIT_REASONING_V1 if scenario.startswith("v1-") else None
    all_six = scenario in ("all-six", "v1-all-six", "v1-sixth-drift", "v1-incomplete", "v1-duplicate")
    slots = smoke.snapshot.CANONICAL_ARM_ROLE_SLOTS
    if scenario == "v1-incomplete":
        slots = slots[:-1]
    if scenario == "v1-duplicate":
        slots = (*slots[:-1], slots[0])

    def inspect(*args):
        if adapter:
            return smoke.V1_PINS["installed_sha256"]
        if scenario in ("canary", "negative-canary", "all-six"):
            return "synthetic pins"
        try:
            if scenario.startswith("AF_"):
                socket.socket(getattr(socket, scenario)).close()
            elif scenario in ("urllib3-import", "other-module", "post-import",
                              "other-host", "other-type", "other-family"):
                # The fake module exercises the same import and exception boundary as urllib3.
                name = "other.connection" if scenario == "other-module" else "urllib3.util.connection"
                module = ModuleType(name)
                sys.modules[name] = module
                module.socket = socket
                module.family = socket.AF_INET if scenario == "other-family" else socket.AF_INET6
                module.kind = socket.SOCK_DGRAM if scenario == "other-type" else socket.SOCK_STREAM
                module.host = "other" if scenario == "other-host" else "::1"
                exec(
                    "def _has_ipv6(host):\n"
                    "    try:\n"
                    "        socket.socket(family, kind).close()\n"
                    "    except OSError as exc:\n"
                    "        return exc.errno\n"
                    "result = _has_ipv6(host)\n",
                    vars(module),
                )
                if scenario == "post-import":
                    module._has_ipv6("::1")
                if scenario == "urllib3-import" and module.result == errno.EAFNOSUPPORT:
                    return "synthetic pins"
            else:
                # Dispatch the actual audit event without an address, payload or executable.
                sys.audit(scenario, "private-fixture-argument")
        except Exception:
            pass
        raise AssertionError("external operation survived")

    calls = 0

    def construct(**kwargs):
        nonlocal calls
        calls += 1
        reasoning = None if adapter or scenario in ("negative-canary", "all-six") else False
        chat, embedding = synthetic_factory(**kwargs, reasoning=reasoning)
        if scenario == "v1-sixth-drift" and calls == 6:
            chat.seed = 42.0
        return chat, embedding

    with patch.object(smoke, "check_distributions", side_effect=inspect), patch.object(
        smoke, "load_factory", return_value=(construct, smoke.V1_PINS["factory_sha256"]),
    ), patch.object(
        sys, "executable", str(root / ".venv/bin/python"),
    ), patch.object(sys, "version_info", (3, 12)), patch.object(smoke.snapshot, "CANONICAL_ARM_ROLE_SLOTS", slots):
        return smoke.worker(root, root, "all-six" if all_six else "canary", adapter)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker-fixture":
        sys.exit(worker_fixture(Path(sys.argv[2]), sys.argv[3]))
    else:
        unittest.main()
