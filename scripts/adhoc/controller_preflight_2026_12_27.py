"""Inspect U12 source files and proposed controller settings offline. Print JSON only."""

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import phenix_stage2_flags as flags  # noqa: E402
import phenix_stage2_manifest as manifest  # noqa: E402
import phenix_stage2_runtime as runtime  # noqa: E402
import phenix_stage2_selector as selector  # noqa: E402
import phenix_stage2_snapshot as snapshot  # noqa: E402
import toolchain  # noqa: E402

NATIVE = Path(manifest.SITE_PACKAGES_REL_PATH) / "libtbx/langchain"
FACTORY = "core/llm.py"
PLANNER = "agent/planner.py"
VALIDATOR = "validation/core_validator.py"
# Each entry identifies literal templates reached from the pinned generate_next_move.
NATIVE_PROMPTS = (
    ("llm", "knowledge/prompts.py", "get_strategic_planning_prompt", 1),
    ("cheap_llm", "agent/memory.py", "learn_from_history", 2),
    ("command_llm", "knowledge/prompts.py", "get_command_writer_prompt", 1),
)
EXTERNAL_PROPOSALS = {
    "llm": "Propose the next permitted move using the supplied work-only controller view.",
    "cheap_llm": "Summarize the supplied redacted move history for the planner.",
    "command_llm": "Render the proposed move as an argument vector using the allowed inputs and settings.",
}
digest = snapshot.canonical_json_sha256


def vendor_sources(prefix, files):
    """Compare the installation with the complete Python path set in the saved witness."""
    native = manifest._resolve_within_prefix(prefix / NATIVE, prefix)
    portable_root = Path(manifest.PORTABLE_PHENIX_PREFIX) / NATIVE
    expected = {Path(row["path"]).relative_to(portable_root).as_posix(): row["sha256"] for row in files}
    actual = set()
    for path in native.rglob("*"):
        # rglob skips directory links. Refuse an uninspected subtree in the witnessed package.
        if path.is_symlink() and manifest._resolve_within_prefix(path, prefix).is_dir():
            raise ValueError(f"Cannot bind a linked source directory at {path.relative_to(native)}")
        if path.suffix == ".py":
            actual.add(path.relative_to(native).as_posix())
    if actual != expected.keys():
        raise ValueError(f"Native Python inventory differs. Missing {sorted(expected.keys() - actual)}. "
                         f"Extra {sorted(actual - expected.keys())}.")
    sources = {}
    for name, pin in expected.items():
        real = manifest._resolve_within_prefix(native / name, prefix)
        sources[name] = manifest._read_verified_repo_bytes(prefix, str(real.relative_to(prefix)), pin)
    return sources


def literal_templates(sources, filename, function, count):
    module = ast.parse(sources[filename], filename)
    scope, = (node for node in module.body if getattr(node, "name", None) == function)
    assignments = sorted(
        (node for node in ast.walk(scope) if isinstance(node, ast.Assign)
         and any(isinstance(t, ast.Name) and t.id == "template" for t in node.targets)),
        key=lambda node: node.lineno,
    )
    if len(assignments) != count:
        raise ValueError(f"Expected {count} prompt templates in {filename} {function}")
    templates = []
    for node in assignments:
        if not isinstance(node.value, ast.Constant) or not isinstance(node.value.value, str):
            raise ValueError(f"Expected literal template in {filename} at line {node.lineno}")
        templates.append({
            "path": str(NATIVE / filename), "function": function, "line": node.lineno,
            "source_sha256": sha256(sources[filename]).hexdigest(),
            "template_utf8_sha256": sha256(node.value.value.encode()).hexdigest(),
        })
    return templates


def witnessed_line(sources, filename, statement):
    lines = sources[filename].decode().splitlines()
    line, = (i for i, s in enumerate(lines, 1) if s.strip() == statement)
    return {"path": str(NATIVE / filename), "line": line, "statement": statement,
            "source_sha256": sha256(sources[filename]).hexdigest()}


def syntax_repair(sources):
    template, = literal_templates(sources, VALIDATOR, "fix_command_syntax", 1)
    if {"model_setup.py", "model_setup/__init__.py"}.intersection(sources):
        raise ValueError("The syntax repair factory source differs from the witnessed absence")
    return {
        "template": template, "injected_role": None,
        "factory_import": witnessed_line(sources, VALIDATOR, "from libtbx.langchain.model_setup import get_model"),
        "factory_call": witnessed_line(sources, VALIDATOR, "llm = get_model(expensive=False)"),
        "repair_call": witnessed_line(sources, VALIDATOR, "response = llm.invoke(fix_prompt)"),
        "binding_status": "factory_module_absent_from_witness", "on_exception": "return_original_command",
    }


def budget_limits():
    return {
        "max_outer_moves": runtime.MAX_OUTER_MOVES, "max_macro_cycles": runtime.MAX_MACRO_CYCLES,
        "move_1_macro_cycles": runtime.MOVE_1_REQUIRED_MACRO_CYCLES,
        "max_total_tokens": runtime.MAX_TOTAL_TOKENS, "max_elapsed_seconds": runtime.MAX_ELAPSED_SECONDS,
        "configured_cpu_threads": runtime.REQUIRED_CONFIGURED_CPU_THREADS,
    }


def role_proposals(sources, metadata):
    native = {role: literal_templates(sources, filename, function, count)
              for role, filename, function, count in NATIVE_PROMPTS}
    native["llm"].append({
        "purpose": "documentation_lookup",
        "planner_call": witnessed_line(sources, PLANNER, "fixed_command = fix_command_syntax(command, error, llm)"),
        "lookup_call": witnessed_line(sources, VALIDATOR,
                                      'docs_result = rag_chain.invoke(f"{program_name} command line syntax parameters")'),
    })
    proposals = []
    for arm, role in snapshot.CANONICAL_ARM_ROLE_SLOTS:
        if arm == "1a":
            prompt = EXTERNAL_PROPOSALS[role]
            inventory = [{"proposed_text": prompt, "template_utf8_sha256": sha256(prompt.encode()).hexdigest()}]
        else:
            inventory = native[role]
        settings = {
            "arm": arm, "role": role, "explicit_role_injection": True,
            "controller": "external_tool_calling" if arm == "1a" else "libtbx.langchain.agent.planner",
            # Isolated Ollama preparation was chosen. The shared dated model remains open.
            "provider": "ollama", "endpoint": "http://localhost:11434", "snapshot_id": None,
            "temperature": snapshot.REQUIRED_TEMPERATURE, "embedding_model_name": None,
            "num_ctx": 8192, "num_predict": 4096, "seed": 42, "think": False, "json_mode": False,
            "selector_view": "U10 holdout-redacted",
            "prompt_source_inventory_sha256": digest({"sources": inventory}),
            "u12_budget_limits": budget_limits(),
        }
        if arm == "1b":
            settings["factory_source_sha256"] = sha256(sources[FACTORY]).hexdigest()
            settings["planner_source_sha256"] = sha256(sources[PLANNER]).hexdigest()
            settings["installed_provider_inspection_sha256"] = metadata["witness_sha256"]
        proposals.append({
            "proposed_settings": settings, "proposed_settings_sha256": digest(settings),
            "prompt_source_inventory": inventory,
            "effective_role_binding": dict.fromkeys(snapshot.ARTIFACT_HASH_KEYS),
        })
    return proposals


def snapshot_refusal(proposals, witness):
    roles = []
    for proposal in proposals:
        settings = proposal["proposed_settings"]
        shared = {key: settings[key] for key in ("arm", "role", "provider", "endpoint", "snapshot_id", "temperature")}
        roles.append(shared | proposal["effective_role_binding"])
    try:
        snapshot.bind_shared_snapshot_config(role_configs=roles, snapshot_witness=witness,
                                             snapshot_source_sha256=digest(witness))
    except ValueError as exc:
        if "snapshot_id" not in str(exc):
            raise
        return str(exc)
    raise ValueError("The shared snapshot binder accepted an unselected model")


def first_move_check(arm, usage, sources, parameter_files=None):
    """Exercise existing guards for a proposed first move without admitting a launch."""
    budget = runtime.admit_controller_move(arm=arm, ledger=(), requested_usage=usage)
    guard = flags.verify_flag_generation_guard(arm=arm, sources=sources, parameter_files=parameter_files)
    selector._verify_dispatched_budget_content_bindings(
        non_generation_assignments=guard["non_generation_assignments"], ledger_move=budget,
        move_prefix="first_move", ledger_prefix="proposed_usage",
    )
    return {
        "budget_control_request": usage, "budget_control_receipt_sha256": digest(budget),
        "command_guard_status": guard["status"], "layer_states": guard["layer_states"],
        "source_digests": guard["source_digests"], "guard_ok": guard["guard_ok"],
    }


def launch_boundary(sources):
    # These are the inclusive first-move budget boundaries, not observed usage or allocations.
    usage = {
        "move_kind": "refinement", "planned_macro_cycles": runtime.MOVE_1_REQUIRED_MACRO_CYCLES,
        "configured_cpu_threads": runtime.REQUIRED_CONFIGURED_CPU_THREADS,
        "requested_tokens": runtime.MAX_TOTAL_TOKENS, "requested_elapsed_seconds": runtime.MAX_ELAPSED_SECONDS,
    }
    unavailable = {layer: {"source_id": layer, "state": "unavailable", "reason": "No move supplied"}
                   for layer in flags.CANONICAL_SOURCE_LAYERS}
    checks = {arm: first_move_check(arm, usage, unavailable) for arm in snapshot.CONTROLLER_ARM_IDS}
    controls = []
    for layer, name, fragment in (
        ("mechanical_backup", PLANNER, 'command = f"phenix.refine {model_file} {data_file} '),
        ("actual_command", "validation/mtz_utils.py", 'command += " '),
    ):
        matches = [(i, line.strip().removeprefix(fragment).removesuffix('"'))
                   for i, line in enumerate(sources[name].decode().splitlines(), 1)
                   if line.strip().startswith(fragment) and "r_free_flags.generate=True" in line]
        if len(matches) != 1:
            raise ValueError(f"Expected one witnessed flag-generation token in {name}")
        line, token = matches[0]
        probe = {"source_id": layer, "state": "supplied", "argv": ["phenix.refine", token]}
        try:
            flags.verify_flag_generation_guard(arm="1b", sources=unavailable | {layer: probe})
        except ValueError as exc:
            if "Forbidden R-free flag generation request" not in str(exc) or f"layer={layer!r}" not in str(exc):
                raise
        else:
            raise ValueError(f"The guard accepted the witnessed {layer} generation token")
        controls.append({"path": str(NATIVE / name), "line": line, "token": token,
                         "fixture_layer": layer, "guard_refused": True})
    return {"first_move_controls": checks, "source_derived_negative_controls": controls}


def inspect(prefix, *, repo_root=manifest.REPO_ROOT):
    prefix = prefix.resolve(strict=True)
    witness = json.loads(manifest._read_verified_repo_bytes(
        repo_root, manifest.STATIC_LANGCHAIN_WITNESS_PATH, manifest.STATIC_LANGCHAIN_WITNESS_SHA256,
    ))
    setup_path = manifest._resolve_within_prefix(prefix / "phenix_env.sh", prefix)
    if not setup_path.is_file():
        raise ValueError("Expected a regular phenix_env.sh file")
    setup = setup_path.read_bytes()
    versions = re.findall(rb"^export PHENIX_VERSION=([^\r\n]+)$", setup, re.MULTILINE)
    if versions != [toolchain.PHENIX_VERSION.encode()] or witness["product_version_label"] != f"PHENIX {toolchain.PHENIX_VERSION}":
        raise ValueError("The literal vendor setup version differs from the registered U12 target")
    sources = vendor_sources(prefix, witness["files"])
    metadata = manifest.inspect_provider_metadata(prefix, repo_root=repo_root)
    proposals = role_proposals(sources, metadata)
    report = {
        "schema": "controller_preflight_v2", "registration_status": snapshot.REGISTRATION_STATUS,
        "owner_preparation_choice": "isolated_ollama",
        "selected_identifier": witness["shared_dated_snapshot"]["selected_identifier"],
        "availability": snapshot.AVAILABILITY_STATUS, "runtime_binding": snapshot.RUNTIME_BINDING_STATUS,
        "execution_authorized": False, "executed": False, "development_frozen": False,
        "helper_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "contract_source_sha256": {m.__name__: sha256(Path(m.__file__).read_bytes()).hexdigest()
                                   for m in (flags, manifest, runtime, selector, snapshot, toolchain)},
        "installation": {"product_label": witness["product_version_label"], "setup_sha256": sha256(setup).hexdigest(),
                         "witness": metadata["static_source_witness"], "matched_python_files": len(sources)},
        "provider_metadata": metadata, "proposed_roles": proposals,
        "arm_1b_conditional_syntax_repair": syntax_repair(sources),
        "snapshot_binding_refusal": snapshot_refusal(proposals, witness["shared_dated_snapshot"]),
        "launch_boundary": launch_boundary(sources),
        "missing_evidence": [
            "Select a shared dated model and confirm the endpoint. Pin the embedding identity where used.",
            "Bind the isolated Ollama distributions, adapter bytes and transitive lock to each arm's environment.",
            "Supply the external adapter and reviewed prompts. Bind rendered inputs and observed effective role settings.",
            "Bind all six evidenced roles and the selected model witness with bind_shared_snapshot_config.",
            "Document runtime compatibility and endpoint availability separately under later authorization.",
            "Join primary, backup, dispatched argv, referenced parameters and native effective PHIL per move.",
            "Retain actual role tokens, cycles, elapsed time and thread settings for verify_controller_budget.",
            "Bind holdout-redacted controller views, flag membership and packet hashes to each move.",
        ],
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="print the full evidence and proposals")
    parser.add_argument("--expect-sha256", help="require an exact replay of the canonical report")
    args = parser.parse_args()
    try:
        report = inspect(toolchain.PHENIX_BIN.parent)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Offline controller preflight failed. {exc}\n")
    fingerprint = digest(report)
    if args.expect_sha256 is not None and args.expect_sha256 != fingerprint:
        parser.exit(1, f"Controller preflight report differs. Observed {fingerprint}\n")
    summary = {
        "report_sha256": fingerprint, "helper_sha256": report["helper_sha256"],
        "installation": report["installation"],
        "provider_inspection": report["provider_metadata"]["inspection_counts"],
        "source_derived_negative_controls": report["launch_boundary"]["source_derived_negative_controls"],
        "proposed_role_count": len(report["proposed_roles"]), "missing_evidence": report["missing_evidence"],
        "selected_identifier": report["selected_identifier"], "runtime_binding": report["runtime_binding"],
        "availability": report["availability"], "execution_authorized": False,
    }
    print(json.dumps({"report_sha256": fingerprint, **report} if args.details else summary, indent=2))


if __name__ == "__main__":
    main()
