#!/usr/bin/env python3
"""Active workflow contracts (#762/#815/#817/#819), with in-memory negatives."""
from __future__ import annotations

import re
import shlex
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


def _stage4_workflow_errors(config: dict) -> list[str]:
    """Require dedicated render steps without changing the benchmark-only gate."""
    failures = []
    steps = config["jobs"]["validate"]["steps"]
    positions = {}
    for kind, script in STAGE4_RENDER_SCRIPTS.items():
        found = [
            index for index, step in enumerate(steps)
            if script in step.get("run", "")
        ]
        if len(found) != 1:
            failures.append(f"Stage 4 {kind}: exactly one render step is required")
            continue
        index = found[0]
        positions[kind] = index
        step = steps[index]
        expected = [
            "uv", "run", "--locked", "--extra", "benchmark", "--extra", "slides",
            "--", "python", script,
        ]
        try:
            observed = shlex.split(step.get("run", ""))
        except ValueError:
            observed = []
        if observed != expected:
            failures.append(
                f"Stage 4 {kind}: command must use the locked benchmark and slides extras"
            )
        if step.get("env", {}).get(STAGE4_RENDER_FLAG) != "1":
            failures.append(
                f"Stage 4 {kind}: step-local required-render flag must be the string 1"
            )
    old_slides = [
        index for index, step in enumerate(steps)
        if "scripts/test_slides_2026_11_06.py" in step.get("run", "")
    ]
    if len(old_slides) != 1:
        failures.append("Stage 4 render steps require one old-slides predecessor")
    elif len(positions) == 2 and not (
        old_slides[0] < positions["plots"] < positions["bundle"]
    ):
        failures.append("Stage 4 render order must be old slides, plots, then bundle")
    if STAGE4_RENDER_FLAG in config.get("env", {}):
        failures.append("Stage 4 render flag leaks into workflow env")
    for job_name, job in config["jobs"].items():
        if STAGE4_RENDER_FLAG in job.get("env", {}):
            failures.append(f"Stage 4 render flag leaks into job env: {job_name}")
        for index, step in enumerate(job.get("steps", [])):
            if STAGE4_RENDER_FLAG not in step.get("env", {}):
                continue
            if job_name != "validate" or index not in positions.values():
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
    commands = [step.get("run", "") for step in config["jobs"]["validate"]["steps"]]
    sync = next(command for command in commands if command.startswith("uv sync "))
    gate = next(command for command in commands if "bash scripts/validate.sh" in command)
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
        script = STAGE4_RENDER_SCRIPTS[kind]
        return next(
            step for step in config["jobs"]["validate"]["steps"]
            if script in step.get("run", "")
        )

    def test_render_workflow_positive_control(self):
        self.assertEqual(errors(self.documents, self.workflow, self.python_version), [])

    def test_each_render_step_is_required(self):
        for kind, script in STAGE4_RENDER_SCRIPTS.items():
            with self.subTest(kind=kind):
                def mutate(config, script=script):
                    job = config["jobs"]["validate"]
                    job["steps"] = [
                        step for step in job["steps"]
                        if script not in step.get("run", "")
                    ]
                self.assertIn(
                    f"Stage 4 {kind}: exactly one render step is required",
                    self.changed_errors(mutate),
                )

    def test_each_render_command_requires_locked_and_both_extras(self):
        for kind in STAGE4_RENDER_SCRIPTS:
            for omitted in ("--locked ", "--extra benchmark ", "--extra slides "):
                with self.subTest(kind=kind, omitted=omitted):
                    def mutate(config, kind=kind, omitted=omitted):
                        step = self.render_step(config, kind)
                        step["run"] = step["run"].replace(omitted, "", 1)
                    self.assertIn(
                        f"Stage 4 {kind}: command must use the locked benchmark and slides extras",
                        self.changed_errors(mutate),
                    )

    def test_each_render_step_requires_its_own_flag(self):
        for kind in STAGE4_RENDER_SCRIPTS:
            with self.subTest(kind=kind, mutation="missing"):
                def missing(config, kind=kind):
                    self.render_step(config, kind)["env"].pop(STAGE4_RENDER_FLAG)
                self.assertIn(
                    f"Stage 4 {kind}: step-local required-render flag must be the string 1",
                    self.changed_errors(missing),
                )
            for value in ("0", 1):
                with self.subTest(kind=kind, mutation="wrong-value", value=value):
                    def wrong(config, kind=kind, value=value):
                        self.render_step(config, kind)["env"][STAGE4_RENDER_FLAG] = value
                    self.assertIn(
                        f"Stage 4 {kind}: step-local required-render flag must be the string 1",
                        self.changed_errors(wrong),
                    )

    def test_required_flag_cannot_leak_to_workflow_job_or_gate(self):
        def workflow_env(config):
            config.setdefault("env", {})[STAGE4_RENDER_FLAG] = "1"

        def job_env(config):
            config["jobs"]["validate"].setdefault("env", {})[STAGE4_RENDER_FLAG] = "1"

        def gate_env(config):
            gate = next(
                step for step in config["jobs"]["validate"]["steps"]
                if "bash scripts/validate.sh" in step.get("run", "")
            )
            gate.setdefault("env", {})[STAGE4_RENDER_FLAG] = "1"

        cases = (
            (workflow_env, "Stage 4 render flag leaks into workflow env"),
            (job_env, "Stage 4 render flag leaks into job env: validate"),
            (gate_env, "Stage 4 render flag leaks into non-render step: Run hermetic gate"),
        )
        for mutate, expected in cases:
            with self.subTest(location=expected):
                self.assertIn(expected, self.changed_errors(mutate))

    def test_render_order_is_enforced_from_the_mutated_workflow(self):
        def reversed_render_steps(config):
            steps = config["jobs"]["validate"]["steps"]
            plots = steps.index(self.render_step(config, "plots"))
            bundle = steps.index(self.render_step(config, "bundle"))
            steps[plots], steps[bundle] = steps[bundle], steps[plots]

        self.assertIn(
            "Stage 4 render order must be old slides, plots, then bundle",
            self.changed_errors(reversed_render_steps),
        )


if __name__ == "__main__":
    unittest.main()
