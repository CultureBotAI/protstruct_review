#!/usr/bin/env python3
"""Check the manuscript case table's existing links, source pins and image bytes.

Purpose: static provenance check for the manuscript documentation PR and issue #1981.
Inputs: the dated Markdown table and released case-deck JSON manifests/Git objects.
Output: a JSON receipt on stdout; no files, renderers or scientific tools are run.
Date: 2026-12-11. This does not validate prose, causal claims or scientific quality.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[2]
DOCUMENT = ROOT / "ref/research/manuscript_case_figure_claims_2026-12-11.md"
DECK = ROOT / "data/coscientists/openscientist/slides_2026-12-08_case_series"


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    document_bytes = DOCUMENT.read_bytes()
    document = document_bytes.decode("utf-8")
    local_links, external_links = set(), set()
    for target in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)", document):
        parsed = urlsplit(target)
        if parsed.scheme:
            if parsed.scheme != "https":
                raise ValueError(f"Unexpected external link scheme: {target}")
            external_links.add(target)
            continue
        path = (DOCUMENT.parent / unquote(parsed.path)).resolve()
        path.relative_to(ROOT)
        if not path.is_file():
            raise ValueError(f"Missing local link target: {target}")
        local_links.add(path.relative_to(ROOT).as_posix())

    claims = json.loads((DECK / "claims.json").read_bytes())["claims"]
    known_claims = {row["id"] for row in claims}
    source_rows = json.loads((DECK / "sources.json").read_bytes())["citations"]
    cited_tokens = set(re.findall(r"\b(?:CASE_[A-Z0-9_]+|C[0-9]{2})\b", document))
    cited_claims = cited_tokens & known_claims
    unknown = cited_tokens - known_claims - {row["id"] for row in source_rows}
    if not cited_claims or unknown:
        raise ValueError(f"Unknown or absent claim/source IDs: {unknown}")

    git_environment = {
        **os.environ,
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_ALLOW_PROTOCOL": "",
    }
    source_checks = []
    for row in source_rows:
        raw = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
             "show", f"{row['commit']}:{row['path']}"],
            cwd=ROOT, env=git_environment, check=True, capture_output=True,
        ).stdout
        actual = digest(raw)
        if actual != row["sha256"]:
            raise ValueError(f"Retained source pin mismatch: {row['id']}")
        source_checks.append({
            "id": row["id"], "path": row["path"],
            "commit": row["commit"], "sha256": actual,
        })

    image_checks = []
    rendered = json.loads((DECK / "rendered/figures_manifest.json").read_bytes())
    for row in rendered["figures"]:
        path = DECK / "rendered" / row["file"]
        relative = path.relative_to(ROOT).as_posix()
        if relative not in local_links:
            raise ValueError(f"Unlinked rendered panel: {row['id']}")
        actual = digest(path.read_bytes())
        if actual != row["sha256"]:
            raise ValueError(f"Rendered image changed: {row['id']}")
        image_checks.append({"id": row["id"], "path": relative, "sha256": actual})

    print(json.dumps({
        "status": "pass",
        "scope": "Local link existence, retained Git source pins and image identity only; "
                 "external URLs are listed but not fetched; prose and numerical/context "
                 "transcription require separate review.",
        "document": DOCUMENT.relative_to(ROOT).as_posix(),
        "document_sha256": digest(document_bytes),
        "helper_sha256": digest(Path(__file__).read_bytes()),
        "claim_ids": sorted(cited_claims),
        "local_links": sorted(local_links),
        "external_links_not_fetched": sorted(external_links),
        "source_checks": source_checks,
        "rendered_image_checks": image_checks,
        "native_execution": False,
        "rendering": False,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
