#!/usr/bin/env python3
"""Active workflow contracts (#762/#815/#817/#819), with in-memory negatives."""
from __future__ import annotations

from fnmatch import fnmatchcase
import re
import shlex
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROMPT = "prompts/backlog-loop-goal.md"
REVIEW = ".claude/skills/review-open-issues/SKILL.md"
DOCS = ("CLAUDE.md", "CODING_STANDARDS.md", "README.md", "NEXT_TASKS.md",
        ".claude/skills/protstruct-eval/SKILL.md", REVIEW, PROMPT)

STAGE4_RENDER_FLAG = "PROTSTRUCT_STAGE4_RENDER_REQUIRED"
STAGE4_RENDER_SCRIPTS = {
    "plots": "scripts/test_phenix_stage4_plots.py",
    "bundle": "scripts/test_phenix_stage4_bundle.py",
}

STANDALONE_SYNC = "uv sync --locked --extra benchmark"
STANDALONE_GATE = "uv run --locked --extra benchmark -- bash scripts/validate.sh"
BENCHMARK_HELPER = "uv run --locked --extra benchmark -- python scripts/adhoc/ci_scheduling.py"
RENDER_HELPER = "uv run --locked --extra benchmark --extra slides -- python scripts/adhoc/ci_scheduling.py"
REMAINDER_COMMAND = RENDER_HELPER + ' ci-remainder --output-dir "${CI1851_RECEIPTS_ROOT}/remainder"'
OLD_SLIDES_COMMAND = (
    RENDER_HELPER + ' suite --name test_slides_2026_11_06 --attempt-role primary'
    ' --output-dir "${CI1851_RECEIPTS_ROOT}/oldslides" --'
    ' "${GITHUB_WORKSPACE}/.venv/bin/python" "${GITHUB_WORKSPACE}/scripts/test_slides_2026_11_06.py"'
)

PLATFORM_WORKFLOWS = {
    ".github/workflows/validate.yml": ("Ubuntu", "ubuntu-latest"),
    ".github/workflows/validate-macos.yml": ("macOS", "macos-latest"),
}


def _stage4_workflow_errors(config: dict) -> list[str]:
    """Keep dependency-absence probes separate from one complete rendered remainder."""
    failures = []
    steps = config["jobs"]["remainder"]["steps"]
    positions = {}
    for kind in STAGE4_RENDER_SCRIPTS:
        token = f"stage4 --suite {kind}"
        found = [
            index for index, step in enumerate(steps)
            if token in step.get("run", "")
        ]
        if len(found) != 1:
            failures.append(f"Stage 4 {kind}: exactly one dependency-absence probe is required")
            continue
        index = found[0]
        positions[kind] = index
        step = steps[index]
        expected = BENCHMARK_HELPER + f' stage4 --suite {kind} --absence-probe --output-dir "${{CI1851_RECEIPTS_ROOT}}/probe-{kind}"'
        try:
            observed = shlex.split(step.get("run", ""))
        except ValueError:
            observed = []
        if observed != shlex.split(expected):
            failures.append(
                f"Stage 4 {kind}: probe must use only the locked benchmark extra"
            )
    remainder = [index for index, step in enumerate(steps) if " ci-remainder " in step.get("run", "")]
    if len(remainder) != 1:
        failures.append("exactly one complete CI remainder is required")
    else:
        positions["remainder"] = remainder[0]
        step = steps[remainder[0]]
        if step.get("run") != REMAINDER_COMMAND:
            failures.append("CI remainder must use the locked benchmark and slides extras")
        if step.get("env", {}).get(STAGE4_RENDER_FLAG) != "1":
            failures.append("CI remainder requires the step-local render flag string 1")
    old_slides = [
        index for index, step in enumerate(steps)
        if "scripts/test_slides_2026_11_06.py" in step.get("run", "")
    ]
    if len(old_slides) != 1:
        failures.append("exactly one old-slides successor is required")
    else:
        positions["oldslides"] = old_slides[0]
        if steps[old_slides[0]].get("run") != OLD_SLIDES_COMMAND:
            failures.append("old slides require the exact timed command and both extras")
    slides_sync = [index for index, step in enumerate(steps) if step.get("run") == STANDALONE_SYNC + " --extra slides"]
    if len(slides_sync) != 1:
        failures.append("one rendering-dependency sync is required")
    elif len(positions) == 4 and not (
        positions["plots"] < positions["bundle"] < slides_sync[0]
        < positions["remainder"] < positions["oldslides"]
    ):
        failures.append("render order must be probes, slides sync, complete remainder, then old slides")
    if STAGE4_RENDER_FLAG in config.get("env", {}):
        failures.append("Stage 4 render flag leaks into workflow env")
    for job_name, job in config["jobs"].items():
        if STAGE4_RENDER_FLAG in job.get("env", {}):
            failures.append(f"Stage 4 render flag leaks into job env: {job_name}")
        for index, step in enumerate(job.get("steps", [])):
            if STAGE4_RENDER_FLAG not in step.get("env", {}):
                continue
            if job_name != "remainder" or index != positions.get("remainder"):
                failures.append(
                    "Stage 4 render flag leaks into non-render step: "
                    + step.get("name", str(index))
                )
    return failures


def errors(documents: dict[str, str], workflow: str, python_version: str) -> list[str]:
    """Check only active routing docs, not historical scientific records."""
    failures = []
    config = yaml.safe_load(workflow)
    failures.extend(_stage4_workflow_errors(config))
    sync = STANDALONE_SYNC
    gate = STANDALONE_GATE
    for path, text in documents.items():
        if sync not in text or gate not in text:
            failures.append(f"{path}: CI sync/gate command drift")
        if f"Python {python_version}" not in text:
            failures.append(f"{path}: repository-selected interpreter absent")
        if "3.11" not in text or "skip" not in text or "no-extra" not in text:
            failures.append(f"{path}: reduced replay scope is not disclosed")
        if ("`bash scripts/validate.sh`" in text
                or "uv run --locked -- bash scripts/validate.sh" in text
                or re.search(r"(?m)^\s*bash scripts/validate\.sh", text)):
            failures.append(f"{path}: bare or no-extra required gate")
    prompt = documents[PROMPT]
    flat = re.sub(r"\\\n\s*", " ", prompt)
    if "there is no CI" in prompt:
        failures.append("prompt: false no-CI assertion")
    if re.search(r"/(?:Users|home)/[^/\s]+/", prompt):
        failures.append("prompt: personal checkout path")
    for kind in ("issue", "pr"):
        command = re.search(rf"gh {kind} list[^\n]+", flat)
        if not command or any(token not in command[0] for token in (
                "--repo CultureBotAI/protstruct_review", "--limit 5000", "--json")):
            failures.append(f"prompt: incomplete {kind} survey")
        if kind == "issue" and (not command or any(field not in command[0] for field in ("body", "comments"))):
            failures.append("prompt: title-only issue assessment")
    for path in (PROMPT, REVIEW):
        for field in ("issues.totalCount", "pullRequests.totalCount"):
            if field not in documents[path]:
                failures.append(f"{path}: missing {field} completeness check")
    for token in ("validate (ubuntu-latest)", "validate (macos-latest)", "SUCCESS",
                  "headRefOid", "--match-head-commit <reviewed-sha>", "closingIssuesReferences",
                  "planned squash message", "outstanding issues still open",
                  "Never negate a closing directive", "isolated scratch copy/fixture"):
        if token not in prompt:
            failures.append(f"prompt: missing safeguard {token}")
    if "PROVE IT — revert, watch it fail" in prompt:
        failures.append("prompt: review mutates active checkout")
    return failures


class WorkflowDocsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = {path: (ROOT / path).read_text() for path in DOCS}
        cls.workflow = (ROOT / ".github/workflows/validate.yml").read_text()
        cls.python_version = (ROOT / ".python-version").read_text().strip()

    def check(self, documents):
        return errors(documents, self.workflow, self.python_version)

    def test_active_documentation_matches_ci_and_workflow_contracts(self):
        self.assertEqual(self.check(self.documents), [])

    def test_each_active_document_cannot_drop_benchmark_extra(self):
        for path in DOCS:
            with self.subTest(path=path):
                changed = dict(self.documents)
                changed[path] = changed[path].replace("--extra benchmark ", "")
                self.assertTrue(self.check(changed))

    def test_claiming_any_supported_interpreter_is_equivalent_fails(self):
        for path in DOCS:
            changed = dict(self.documents)
            changed[path] = changed[path].replace(f"Python {self.python_version}", "any Python")
            with self.subTest(path=path):
                self.assertTrue(self.check(changed))

    def test_each_survey_must_name_repo_limit_and_evidence(self):
        for old, new in (
            ("--repo CultureBotAI/protstruct_review", ""), ("--limit 5000", ""),
            ("number,title,body,comments,labels,url", "number,title"),
            ("issues.totalCount", "issues.uncheckedCount"),
            ("pullRequests.totalCount", "pullRequests.uncheckedCount"),
        ):
            with self.subTest(old=old):
                changed = dict(self.documents)
                changed[PROMPT] = changed[PROMPT].replace(old, new)
                self.assertTrue(self.check(changed))

    def test_old_review_and_closure_failure_modes_are_detected(self):
        for addition in ("there is no CI", "PROVE IT — revert, watch it fail, restore."):
            changed = dict(self.documents)
            changed[PROMPT] += "\n" + addition
            self.assertTrue(self.check(changed))
        for token in ("closingIssuesReferences", "outstanding issues still open",
                      "Never negate a closing directive", "--match-head-commit <reviewed-sha>",
                      "isolated scratch copy/fixture", "validate (macos-latest)"):
            changed = dict(self.documents)
            changed[PROMPT] = changed[PROMPT].replace(token, "REMOVED")
            with self.subTest(token=token):
                self.assertTrue(self.check(changed))


class Stage4WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = {path: (ROOT / path).read_text() for path in DOCS}
        cls.workflow = (ROOT / ".github/workflows/validate.yml").read_text()
        cls.python_version = (ROOT / ".python-version").read_text().strip()

    def changed_errors(self, mutate):
        config = yaml.safe_load(self.workflow)
        mutate(config)
        changed = yaml.safe_dump(config)
        return errors(self.documents, changed, self.python_version)

    @staticmethod
    def render_step(config, kind):
        token = f"stage4 --suite {kind}"
        return next(
            step for step in config["jobs"]["remainder"]["steps"]
            if token in step.get("run", "")
        )

    @staticmethod
    def remainder_step(config):
        return next(step for step in config["jobs"]["remainder"]["steps"] if " ci-remainder " in step.get("run", ""))

    def test_render_workflow_positive_control(self):
        self.assertEqual(errors(self.documents, self.workflow, self.python_version), [])

    def test_each_render_step_is_required(self):
        for kind in STAGE4_RENDER_SCRIPTS:
            with self.subTest(kind=kind):
                def mutate(config, kind=kind):
                    job = config["jobs"]["remainder"]
                    job["steps"] = [
                        step for step in job["steps"]
                        if f"stage4 --suite {kind}" not in step.get("run", "")
                    ]
                self.assertIn(
                    f"Stage 4 {kind}: exactly one dependency-absence probe is required",
                    self.changed_errors(mutate),
                )

    def test_each_render_command_requires_locked_and_both_extras(self):
        for omitted in ("--locked ", "--extra benchmark ", "--extra slides "):
            with self.subTest(omitted=omitted):
                def mutate(config, omitted=omitted):
                    step = self.remainder_step(config)
                    step["run"] = step["run"].replace(omitted, "", 1)
                self.assertIn(
                    "CI remainder must use the locked benchmark and slides extras",
                    self.changed_errors(mutate),
                )

    def test_absence_probes_cannot_install_slides_or_drop_probe_mode(self):
        for kind in STAGE4_RENDER_SCRIPTS:
            for fragment, replacement in (("--absence-probe ", ""), ("--extra benchmark ", "--extra benchmark --extra slides ")):
                with self.subTest(kind=kind, fragment=fragment):
                    def mutate(config, kind=kind, fragment=fragment, replacement=replacement):
                        step = self.render_step(config, kind)
                        step["run"] = step["run"].replace(fragment, replacement, 1)
                    self.assertIn(f"Stage 4 {kind}: probe must use only the locked benchmark extra", self.changed_errors(mutate))

    def test_each_render_step_requires_its_own_flag(self):
        def missing(config):
            self.remainder_step(config)["env"].pop(STAGE4_RENDER_FLAG)
        self.assertIn("CI remainder requires the step-local render flag string 1", self.changed_errors(missing))
        for value in ("0", 1):
            with self.subTest(value=value):
                def wrong(config, value=value):
                    self.remainder_step(config)["env"][STAGE4_RENDER_FLAG] = value
                self.assertIn("CI remainder requires the step-local render flag string 1", self.changed_errors(wrong))

    def test_required_flag_cannot_leak_to_workflow_job_or_probe(self):
        def workflow_env(config):
            config.setdefault("env", {})[STAGE4_RENDER_FLAG] = "1"

        def job_env(config):
            config["jobs"]["remainder"].setdefault("env", {})[STAGE4_RENDER_FLAG] = "1"

        def probe_env(config):
            self.render_step(config, "plots").setdefault("env", {})[STAGE4_RENDER_FLAG] = "1"

        cases = (
            (workflow_env, "Stage 4 render flag leaks into workflow env"),
            (job_env, "Stage 4 render flag leaks into job env: remainder"),
            (probe_env, "Stage 4 render flag leaks into non-render step: Verify Stage 4 plots without rendering dependencies"),
        )
        for mutate, expected in cases:
            with self.subTest(location=expected):
                self.assertIn(expected, self.changed_errors(mutate))

    def test_render_order_is_enforced_from_the_mutated_workflow(self):
        def reversed_render_steps(config):
            steps = config["jobs"]["remainder"]["steps"]
            plots = steps.index(self.render_step(config, "plots"))
            bundle = steps.index(self.render_step(config, "bundle"))
            steps[plots], steps[bundle] = steps[bundle], steps[plots]

        self.assertIn(
            "render order must be probes, slides sync, complete remainder, then old slides",
            self.changed_errors(reversed_render_steps),
        )


def expected_platform_jobs(platform: str) -> dict:
    """Fixed producer ownership and receipt delivery for one platform."""
    prefix = f"ci1851-{platform}-" + "${{ github.run_id }}-${{ github.run_attempt }}"
    root = "${{ env.CI1851_RECEIPTS_ROOT }}"
    inputs = "${{ runner.temp }}/" + prefix + "-inputs"
    aggregate = "${{ runner.temp }}/" + prefix + "-aggregate"
    upload = "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9"
    download = "actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333"

    def setup(receipt_lane=None):
        steps = [
            {"name": "Check out repository", "uses": "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1", "with": {"fetch-depth": 0}},
        ]
        if receipt_lane is not None:
            runtime_path = "${RUNNER_TEMP}/ci1851-" + platform + "-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}-" + receipt_lane
            if receipt_lane == "stage3":
                runtime_path += "-${CI1851_STAGE3_GROUP}"
            initialization = {
                "name": "Initialize receipt root",
                "run": "printf 'CI1851_RECEIPTS_ROOT=%s\\n' \"" + runtime_path + "\" >> \"${GITHUB_ENV}\"\n",
            }
            if receipt_lane == "stage3":
                initialization["env"] = {"CI1851_STAGE3_GROUP": "${{ matrix.group }}"}
            steps.append(initialization)
        steps.extend([
            {"name": "Install uv", "uses": "astral-sh/setup-uv@20cfd1bf945f4377ade1205e4dbc17946fc9a30d", "with": {"version": "0.6.13", "enable-cache": True}},
            {"name": "Sync locked development and benchmark environment", "run": STANDALONE_SYNC},
        ])
        return steps

    def artifact(name, label, path):
        return {"name": label, "if": "always()", "uses": upload, "with": {"name": name, "path": path, "if-no-files-found": "error"}}

    remainder_steps = setup("remainder")
    for kind in STAGE4_RENDER_SCRIPTS:
        remainder_steps.append({
            "name": f"Verify Stage 4 {kind} without rendering dependencies",
            "run": BENCHMARK_HELPER + f' stage4 --suite {kind} --absence-probe --output-dir "${{CI1851_RECEIPTS_ROOT}}/probe-{kind}"',
        })
    remainder_steps.extend([
        {"name": "Sync locked benchmark and rendering environment", "run": STANDALONE_SYNC + " --extra slides"},
        {"name": "Run CI remainder with required rendering", "env": {STAGE4_RENDER_FLAG: "1", "PROTSTRUCT_CI_TIMINGS_DIR": root + "/gate", "SLIDES_DIAGNOSTICS_DIR": root + "/gate-slides-diagnostics"}, "run": REMAINDER_COMMAND},
        {"name": "Verify slide package provenance and figure determinism", "env": {"SLIDES_DIAGNOSTICS_DIR": root + "/slides-diagnostics"}, "run": OLD_SLIDES_COMMAND},
        artifact(prefix + "-remainder", "Upload remainder receipts and logs", root),
    ])
    stage3_steps = setup("stage3") + [
        {"name": "Run Stage 3 group", "run": BENCHMARK_HELPER + ' stage3 --group "${{ matrix.group }}" --output-dir "${CI1851_RECEIPTS_ROOT}"'},
        artifact(prefix + "-stage3-${{ matrix.group }}", "Upload Stage 3 receipts and logs", root),
    ]
    aggregate_steps = setup() + [{
        "name": "Require both producer jobs to succeed", "if": "always()",
        "env": {"CI1851_REMAINDER_RESULT": "${{ needs.remainder.result }}", "CI1851_STAGE3_RESULT": "${{ needs.stage3.result }}"},
        "run": 'test "${CI1851_REMAINDER_RESULT}" = "success"\ntest "${CI1851_STAGE3_RESULT}" = "success"\n',
    }]
    aggregate_steps.append({
        "name": "Download producer receipts", "if": "always()", "uses": download,
        "with": {"pattern": f"ci1851-{platform}-" + "${{ github.run_id }}-*-{stage3-*,remainder}", "path": inputs, "merge-multiple": False},
    })
    aggregate_steps.extend([
        {
            "name": "Verify complete platform receipts", "if": "always()",
            "env": {"PROTSTRUCT_CI_REMAINDER_RESULT": "${{ needs.remainder.result }}", "PROTSTRUCT_CI_STAGE3_RESULT": "${{ needs.stage3.result }}"},
            "run": BENCHMARK_HELPER + f' ci-aggregate --artifacts-root "{inputs}" --output-dir "{aggregate}" --platform-label {platform}',
        },
        artifact(prefix + "-aggregate", "Upload aggregate receipt and diagnostics", aggregate),
    ])
    return {
        "remainder": {"name": f"remainder ({platform})", "runs-on": platform, "steps": remainder_steps},
        "stage3": {"name": f"stage3 ({platform}, " + "${{ matrix.group }})", "runs-on": platform, "strategy": {"fail-fast": False, "matrix": {"group": ["A", "B", "C", "D"]}}, "steps": stage3_steps},
        "validate": {"name": f"validate ({platform})", "runs-on": platform, "needs": ["remainder", "stage3"], "if": "always()", "steps": aggregate_steps},
    }


def independent_workflow_errors(
    documents: dict[str, str], workflows: dict[str, str], python_version: str,
) -> list[str]:
    """Require independent platform workflows with complete matrix aggregation."""
    failures = []
    if set(workflows) != set(PLATFORM_WORKFLOWS):
        return ["platform workflows: exactly the Ubuntu and macOS files are required"]
    for path, (display, platform) in PLATFORM_WORKFLOWS.items():
        prefix = f"{path}: "
        try:
            config = yaml.safe_load(workflows[path])
        except yaml.YAMLError:
            failures.append(prefix + "invalid workflow YAML")
            continue
        if not isinstance(config, dict):
            failures.append(prefix + "workflow must be a mapping")
            continue
        # PyYAML's YAML 1.1 loader reads an unquoted on key as boolean True.
        trigger_keys = [key for key in config if key == "on" or key is True]
        expected_keys = {"name", "permissions", "env", "jobs"}
        if len(trigger_keys) != 1 or set(config) != expected_keys | set(trigger_keys):
            failures.append(prefix + "unexpected workflow keys or missing triggers")
            continue
        if config[trigger_keys[0]] != {
            "pull_request": None, "push": {"branches": ["main"]}, "workflow_dispatch": None,
        }:
            failures.append(prefix + "independent PR, main-push and manual triggers required")
        if config.get("name") != f"Hermetic validation ({display})":
            failures.append(prefix + "distinct platform workflow name required")
        if config.get("permissions") != {"contents": "read"}:
            failures.append(prefix + "workflow permissions must remain contents read")
        if config.get("env") != {"PROTSTRUCT_CI_PR_HEAD_SHA": "${{ github.event.pull_request.head.sha }}"}:
            failures.append(prefix + "common reported PR head must remain separate from checkout identity")
        jobs = config.get("jobs")
        if isinstance(jobs, dict):
            for job_name in ("remainder", "stage3"):
                job = jobs.get(job_name)
                if isinstance(job, dict) and isinstance(job.get("env"), dict):
                    root_value = job["env"].get("CI1851_RECEIPTS_ROOT", "")
                    if isinstance(root_value, str) and "${{ runner." in root_value:
                        failures.append(prefix + "receipt root cannot use runner context in job env: " + job_name)
        if config.get("jobs") != expected_platform_jobs(platform):
            failures.append(prefix + "complete fixed-platform producers, dependency checks and artifact aggregation required")
            continue
        failures.extend(prefix + error for error in errors(documents, workflows[path], python_version))
    return failures


class IndependentPlatformWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = {path: (ROOT / path).read_text() for path in DOCS}
        cls.workflows = {path: (ROOT / path).read_text() for path in PLATFORM_WORKFLOWS}
        cls.python_version = (ROOT / ".python-version").read_text().strip()

    def check(self, workflows):
        return independent_workflow_errors(self.documents, workflows, self.python_version)

    def mutated(self, path, mutate):
        workflows = dict(self.workflows)
        config = yaml.safe_load(workflows[path])
        mutate(config)
        workflows[path] = yaml.safe_dump(config)
        return workflows

    def test_both_independent_platform_workflows_are_complete(self):
        self.assertEqual(self.check(self.workflows), [])

    def test_missing_or_additional_workflow_cannot_satisfy_platform_coverage(self):
        for path in PLATFORM_WORKFLOWS:
            with self.subTest(path=path):
                workflows = dict(self.workflows)
                del workflows[path]
                self.assertTrue(self.check(workflows))
        workflows = dict(self.workflows)
        workflows[".github/workflows/validate-extra.yml"] = next(iter(workflows.values()))
        self.assertTrue(self.check(workflows))

    def test_each_platform_requires_all_independent_triggers(self):
        for path in PLATFORM_WORKFLOWS:
            for trigger in ("pull_request", "push", "workflow_dispatch"):
                with self.subTest(path=path, trigger=trigger):
                    def drop(config, trigger=trigger):
                        config.get("on", config.get(True)).pop(trigger)
                    self.assertTrue(self.check(self.mutated(path, drop)))
            with self.subTest(path=path, trigger="wrong-push-branch"):
                def wrong_branch(config):
                    config.get("on", config.get(True))["push"]["branches"] = ["other"]
                self.assertTrue(self.check(self.mutated(path, wrong_branch)))

    def test_each_platform_requires_its_fixed_runner_and_success_name(self):
        for path in PLATFORM_WORKFLOWS:
            for job in ("remainder", "stage3", "validate"):
                for field, value in (("runs-on", "other-runner"), ("name", "other-check")):
                    with self.subTest(path=path, job=job, field=field):
                        def mutate(config, job=job, field=field, value=value):
                            config["jobs"][job][field] = value
                        self.assertTrue(self.check(self.mutated(path, mutate)))

    def test_stage3_matrix_requires_all_four_groups_without_fail_fast(self):
        for path in PLATFORM_WORKFLOWS:
            for groups in (["A", "B", "C"], ["A", "B", "C", "C"], ["A", "B", "C", "D", "E"]):
                with self.subTest(path=path, groups=groups):
                    def change(config, groups=groups):
                        config["jobs"]["stage3"]["strategy"]["matrix"]["group"] = groups
                    self.assertTrue(self.check(self.mutated(path, change)))
            def fail_fast(config):
                config["jobs"]["stage3"]["strategy"]["fail-fast"] = True
            self.assertTrue(self.check(self.mutated(path, fail_fast)))
            for name in ("remainder", "stage3"):
                def drop(config, name=name):
                    config["jobs"].pop(name)
                self.assertTrue(self.check(self.mutated(path, drop)))

    def test_each_platform_rejects_retry_coupling_or_success_bypass(self):
        additions = (
            ("needs", ["other-platform"]),
            ("uses", "./.github/workflows/validate.yml"),
            ("strategy", {"matrix": {"os": ["ubuntu-latest", "macos-latest"]}}),
            ("if", "false"),
            ("continue-on-error", True),
        )
        for path in PLATFORM_WORKFLOWS:
            for key, value in additions:
                with self.subTest(path=path, key=key):
                    def mutate(config, key=key, value=value):
                        config["jobs"]["validate"][key] = value
                    self.assertTrue(self.check(self.mutated(path, mutate)))
            with self.subTest(path=path, key="workflow-concurrency"):
                def coupled_concurrency(config):
                    config["concurrency"] = {"group": "both-platforms", "cancel-in-progress": True}
                self.assertTrue(self.check(self.mutated(path, coupled_concurrency)))

    def test_each_required_step_cannot_be_removed_skipped_or_soft_failed(self):
        for path in PLATFORM_WORKFLOWS:
            for job, count in (("remainder", 10), ("stage3", 6), ("validate", 7)):
                for index in range(count):
                    with self.subTest(path=path, job=job, step=index, mutation="removed"):
                        def remove(config, job=job, index=index):
                            del config["jobs"][job]["steps"][index]
                        self.assertTrue(self.check(self.mutated(path, remove)))
                    for key, value in (("if", "false"), ("continue-on-error", True)):
                        with self.subTest(path=path, job=job, step=index, mutation=key):
                            def add(config, job=job, index=index, key=key, value=value):
                                config["jobs"][job]["steps"][index][key] = value
                            self.assertTrue(self.check(self.mutated(path, add)))

    def test_each_platform_rejects_command_flag_order_or_diagnostics_drift(self):
        for path in PLATFORM_WORKFLOWS:
            mutations = (
                lambda steps: steps[7].update(run="echo gate omitted"),
                lambda steps: steps[7].update(run=steps[7]["run"].replace("--extra slides ", "")),
                lambda steps: steps[7].update(run=steps[7]["run"].replace("--locked ", "")),
                lambda steps: steps[8].update(run=steps[8]["run"].replace("--extra benchmark ", "")),
                lambda steps: steps[4].update(run=steps[4]["run"].replace("--absence-probe ", "")),
                lambda steps: steps[5].update(run=steps[5]["run"].replace("--extra benchmark ", "--extra benchmark --extra slides ")),
                lambda steps: steps[7]["env"].pop(STAGE4_RENDER_FLAG),
                lambda steps: steps[7]["env"].update({STAGE4_RENDER_FLAG: "0"}),
                lambda steps: steps[4].update(env={STAGE4_RENDER_FLAG: "1"}),
                lambda steps: steps.__setitem__(slice(5, 7), [steps[6], steps[5]]),
                lambda steps: steps.__setitem__(slice(7, 9), [steps[8], steps[7]]),
                lambda steps: steps[8]["env"].update(SLIDES_DIAGNOSTICS_DIR="shared-diagnostics"),
                lambda steps: steps.append({"name": "Duplicate full plots", "run": "python scripts/test_phenix_stage4_plots.py"}),
            )
            for index, mutate_steps in enumerate(mutations):
                with self.subTest(path=path, mutation=index):
                    def mutate(config, mutate_steps=mutate_steps):
                        mutate_steps(config["jobs"]["remainder"]["steps"])
                    self.assertTrue(self.check(self.mutated(path, mutate)))

    def test_receipt_roots_require_supported_runtime_initialization(self):
        for path in PLATFORM_WORKFLOWS:
            for job in ("remainder", "stage3"):
                with self.subTest(path=path, job=job):
                    def unsupported(config, job=job):
                        config["jobs"][job]["env"] = {"CI1851_RECEIPTS_ROOT": "${{ runner.temp }}/owned-receipts"}
                    observed = self.check(self.mutated(path, unsupported))
                    self.assertTrue(any("receipt root cannot use runner context in job env: " + job in error for error in observed))
                for label, change in (
                    ("missing-runtime-path", lambda step: step.update(run="true")),
                    ("missing-environment-export", lambda step: step.update(run=step["run"].replace(' >> "${GITHUB_ENV}"', ""))),
                ):
                    with self.subTest(path=path, job=job, mutation=label):
                        def mutate(config, job=job, change=change):
                            change(config["jobs"][job]["steps"][1])
                        self.assertTrue(self.check(self.mutated(path, mutate)))

    def test_gate_and_explicit_slides_keep_distinct_uploaded_diagnostics(self):
        for path in PLATFORM_WORKFLOWS:
            for label, change in (
                ("missing-gate-diagnostics", lambda steps: steps[7]["env"].pop("SLIDES_DIAGNOSTICS_DIR")),
                ("shared-gate-and-explicit-destination", lambda steps: steps[7]["env"].update(SLIDES_DIAGNOSTICS_DIR=steps[8]["env"]["SLIDES_DIAGNOSTICS_DIR"])),
                ("gate-diagnostics-outside-upload-root", lambda steps: steps[7]["env"].update(SLIDES_DIAGNOSTICS_DIR="${{ runner.temp }}/unretained-gate-slides")),
                ("upload-only-explicit-diagnostics", lambda steps: steps[9]["with"].update(path=steps[8]["env"]["SLIDES_DIAGNOSTICS_DIR"])),
            ):
                with self.subTest(path=path, mutation=label):
                    def mutate(config, change=change):
                        change(config["jobs"]["remainder"]["steps"])
                    self.assertTrue(self.check(self.mutated(path, mutate)))

    def test_separate_stage3_and_remainder_downloads_are_rejected(self):
        for path in PLATFORM_WORKFLOWS:
            with self.subTest(path=path):
                def separate(config):
                    steps = config["jobs"]["validate"]["steps"]
                    combined = steps[4]
                    separated = []
                    for label, suffix in (("Stage 3", "stage3-*"), ("remainder", "remainder")):
                        separated.append({
                            **combined,
                            "name": f"Download {label} receipts",
                            "with": {
                                **combined["with"],
                                "pattern": combined["with"]["pattern"].replace("{stage3-*,remainder}", suffix),
                            },
                        })
                    steps[4:5] = separated
                self.assertTrue(self.check(self.mutated(path, separate)))

    def test_combined_download_keeps_owned_producer_directories(self):
        # The pinned v8.0.2 download-artifact action flattens a single match even
        # when merge-multiple is false (download-artifact.ts, lines 189-194).
        # Model only that retained layout rule, using disposable owned markers.
        def download_layout(destination, artifact_names):
            for name in artifact_names:
                directory = destination if len(artifact_names) == 1 else destination / name
                directory.mkdir(parents=True, exist_ok=True)
                (directory / "owned-receipt.txt").write_text(name + "\n")

        for path, (_, platform) in PLATFORM_WORKFLOWS.items():
            with self.subTest(path=path):
                config = yaml.safe_load(self.workflows[path])
                downloads = [
                    step for step in config["jobs"]["validate"]["steps"]
                    if step.get("uses", "").startswith("actions/download-artifact@")
                ]
                self.assertEqual(len(downloads), 1)
                self.assertIs(downloads[0]["with"]["merge-multiple"], False)
                pattern = downloads[0]["with"]["pattern"].replace("${{ github.run_id }}", "123")
                self.assertTrue(pattern.endswith("-{stage3-*,remainder}"))
                # Fixed brace alternatives only; this is not a general glob parser.
                patterns = [pattern.replace("{stage3-*,remainder}", suffix) for suffix in ("stage3-*", "remainder")]
                producers = [
                    f"ci1851-{platform}-123-1-stage3-A",
                    f"ci1851-{platform}-123-2-stage3-B",
                    f"ci1851-{platform}-123-2-stage3-C",
                    f"ci1851-{platform}-123-2-stage3-D",
                    f"ci1851-{platform}-123-1-remainder",
                ]
                foreign_platform = "macos-latest" if platform == "ubuntu-latest" else "ubuntu-latest"
                rejected = [
                    f"ci1851-{platform}-123-2-aggregate",
                    f"ci1851-{platform}-999-2-remainder",
                    f"ci1851-{foreign_platform}-123-2-stage3-A",
                ]
                selected = [
                    name for name in producers + rejected
                    if any(fnmatchcase(name, candidate) for candidate in patterns)
                ]
                self.assertEqual(selected, producers)
                with tempfile.TemporaryDirectory(prefix="ci1851-download-layout-owned-") as temporary:
                    root = Path(temporary)
                    combined = root / "combined"
                    download_layout(combined, selected)
                    self.assertEqual({entry.name for entry in combined.iterdir()}, set(producers))
                    self.assertFalse((combined / "owned-receipt.txt").exists())
                    for name in producers:
                        self.assertEqual((combined / name / "owned-receipt.txt").read_text(), name + "\n")
                    separated = root / "old-separated"
                    download_layout(separated, selected[:-1])
                    download_layout(separated, selected[-1:])
                    self.assertTrue((separated / "owned-receipt.txt").is_file())
                    self.assertFalse((separated / producers[-1] / "owned-receipt.txt").exists())

    def test_each_platform_requires_timing_identity_and_artifact_delivery(self):
        for path in PLATFORM_WORKFLOWS:
            mutations = (
                ("missing-timing-directory", lambda config: config["jobs"]["remainder"]["steps"][7]["env"].pop("PROTSTRUCT_CI_TIMINGS_DIR")),
                ("shared-timing-directory", lambda config: config["jobs"]["remainder"]["steps"][7]["env"].update(PROTSTRUCT_CI_TIMINGS_DIR="${{ runner.temp }}/shared-timings")),
                ("missing-pr-head", lambda config: config["env"].pop("PROTSTRUCT_CI_PR_HEAD_SHA")),
                ("checkout-sha-as-pr-head", lambda config: config["env"].update(PROTSTRUCT_CI_PR_HEAD_SHA="${{ github.sha }}")),
                ("missing-producer-dependency", lambda config: config["jobs"]["validate"].update(needs=["remainder"])),
                ("missing-explicit-success-check", lambda config: config["jobs"]["validate"]["steps"][3].update(run="true")),
                ("missing-remainder-result", lambda config: config["jobs"]["validate"]["steps"][5]["env"].pop("PROTSTRUCT_CI_REMAINDER_RESULT")),
                ("missing-stage3-result", lambda config: config["jobs"]["validate"]["steps"][5]["env"].pop("PROTSTRUCT_CI_STAGE3_RESULT")),
                ("hardcoded-stage3-success", lambda config: config["jobs"]["validate"]["steps"][5]["env"].update(PROTSTRUCT_CI_STAGE3_RESULT="success")),
            )
            for label, mutate in mutations:
                with self.subTest(path=path, mutation=label):
                    self.assertTrue(self.check(self.mutated(path, mutate)))
            for job, index in (("remainder", 9), ("stage3", 5), ("validate", 6)):
                for label, change in (
                    ("missing-always", lambda step: step.pop("if")),
                    ("missing-required-policy", lambda step: step["with"].pop("if-no-files-found")),
                    ("ignored-missing-receipts", lambda step: step["with"].update({"if-no-files-found": "ignore"})),
                    ("shared-artifact-name", lambda step: step["with"].update(name="shared-timings")),
                    ("wrong-upload-path", lambda step: step["with"].update(path="${{ runner.temp }}/other-timings")),
                    ("changed-upload-action", lambda step: step.update(uses="unapproved/upload-action")),
                ):
                    with self.subTest(path=path, job=job, mutation=label):
                        def mutate(config, job=job, index=index, change=change):
                            change(config["jobs"][job]["steps"][index])
                        self.assertTrue(self.check(self.mutated(path, mutate)))
            for index in (4,):
                for label, change in (
                    ("missing-always", lambda step: step.pop("if")),
                    ("flattened-artifacts", lambda step: step["with"].update({"merge-multiple": True})),
                    ("includes-aggregate-or-other-platform", lambda step: step["with"].update(pattern="ci1851-*")),
                    ("forbids-carried-attempt", lambda step: step["with"].update(pattern=step["with"]["pattern"].replace("-*", "-${{ github.run_attempt }}", 1))),
                    ("changed-download-action", lambda step: step.update(uses="unapproved/download-action")),
                ):
                    with self.subTest(path=path, download=index, mutation=label):
                        def mutate(config, index=index, change=change):
                            change(config["jobs"]["validate"]["steps"][index])
                        self.assertTrue(self.check(self.mutated(path, mutate)))


if __name__ == "__main__":
    unittest.main()
