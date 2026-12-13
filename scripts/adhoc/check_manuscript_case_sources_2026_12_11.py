#!/usr/bin/env python3
"""Check manuscript panel associations, cited-source joins and image bytes.

Purpose: static provenance check for the manuscript documentation PR and issue #1981.
Inputs: the dated Markdown table and released case-deck JSON manifests/Git objects.
Output: a JSON receipt on stdout; no files, renderers or scientific tools are run.
Date: 2026-12-11. This does not validate prose, causal claims or scientific quality.
Review corrections 2004/2005: bind each declared panel and direct evidence link
to its specific retained source, rather than checking their presence separately.
Corrections 2010–2012 exclude hidden HTML comments, bind the Controls singleton
citations, and limit panel-row parsing to the two actual panel tables.
Corrections 2016–2019 preserve syntax boundaries around comments, exclude link
destinations from claim tokens, and require the supported table/Fig06 routes.
The 2016/2018 follow-ups and 2020 bind links/delimiters to original text while
retaining comment spans and whitespace-only paragraph boundaries.
Follow-ups 2016/2011 and 2021 search comment-free intervals independently,
stop Controls at blank lines, and align table views on preserved CR/LF boundaries.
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
LINKS = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
CLAIM_TOKENS = re.compile(r"\b(?:CASE_[A-Z0-9_]+|C[0-9]{2})\b")
HTML_COMMENTS = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
PANEL_TABLE_HEADERS = (
    "| Existing panel / claim | Baseline, endpoint and retained measurement | "
    "Supported manuscript statement | Principal limitation |",
    "| Existing panel | Retained measurement and denominator | "
    "Supported statement / principal limitation |",
)
PANEL_CLAIMS = {
    "fig01": {"C04"},
    "fig02": {"C05"},
    "fig03": {"C06"},
    "fig04": {"CASE_7R2H"},
    "fig05": {"CASE_6Q01"},
    "fig06": {"CASE_RULE_CONTEXT"},
    "fig07": {"CASE_1SAR"},
    "fig08": {"C12", "C13"},
    "fig09": {"C14"},
}
TABLE_PANEL_IDS = frozenset(PANEL_CLAIMS) - {"fig06"}
# These ten direct evidence links have specific ledger identities. The prose
# also cites supporting source IDs without directly linking each of their files:
# for example, POP links the results report, not POPRAW/POPCMP's separate JSON.
# Package indexes, the release URL and panel links have separate checks below.
SOURCE_LINKS = {
    "Round-4 rows": "ROUND4",
    "`unmasked_ca_shift`": "SHIFT_METHOD",
    "historical readout": "R4_READOUT",
    "assessment JSON": "CASE_NUM",
    "Source corrections": "CASE_FIX",
    "enrollment": "COHORT",
    "Round-9 null/ISOT/ANIS rows": "R9",
    "Round-4 recovery rows": "ROUND4",
    "START population results": "POP",
    "R4 output census": "HOUT",
}
CONTROLS_LINKS = {"enrollment", "Round-9 null/ISOT/ANIS rows", "Round-4 recovery rows"}


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def local_path(target: str) -> Path:
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc:
        raise ValueError(f"Expected a local source link: {target}")
    path = (DOCUMENT.parent / unquote(parsed.path)).resolve()
    path.relative_to(ROOT)
    return path


def visible_claim_tokens(text: str) -> set[str]:
    """Read claim text and inline-link labels, excluding their destinations."""
    return set(CLAIM_TOKENS.findall(LINKS.sub(lambda match: match[1], text)))


def panel_table_text(document: str, original_document: str) -> str:
    """Select only the two dated manuscript tables with panel declarations."""
    lines = re.split(r"\r\n|\r|\n", document)
    original_lines = re.split(r"\r\n|\r|\n", original_document)
    tables = []
    for header in PANEL_TABLE_HEADERS:
        starts = [index for index, line in enumerate(lines)
                  if line == header and original_lines[index] == header]
        if len(starts) != 1:
            raise ValueError("Expected the two manuscript panel tables")
        index = starts[0] + 1
        columns = header.count("|") - 1
        delimiter = r"\|" + r"[ \t]*:?-{3,}:?[ \t]*\|" * columns
        if index >= len(lines) or re.fullmatch(delimiter, original_lines[index]) is None:
            raise ValueError("Missing or invalid manuscript panel-table delimiter")
        index += 1
        while index < len(lines) and lines[index].startswith("|"):
            tables.append(lines[index])
            index += 1
    return "\n".join(tables)


def panel_checks(document: str, original_document: str) -> list[dict]:
    """Check the eight table declarations and the separate Fig06 paragraph."""
    declarations = {figure: [] for figure in TABLE_PANEL_IDS}
    for match in re.finditer(r"(?m)^\|\s*\*\*([^*\n]+)\*\*([^|\n]*)\|",
                             panel_table_text(document, original_document)):
        figures = re.findall(r"\bfig[0-9]{2}\b", match[1])
        if len(figures) != 1:
            raise ValueError("Unexpected manuscript panel declaration")
        if figures[0] not in TABLE_PANEL_IDS:
            raise ValueError(f"Unexpected table panel declaration: {figures[0]}")
        declarations[figures[0]].append(match[0])
    declarations["fig06"] = [
        paragraph for paragraph in re.split(r"\n(?:[ \t\r]*\n)+", document)
        if paragraph.startswith("[Fig06](")
    ]
    if any(len(rows) != 1 for rows in declarations.values()):
        raise ValueError("Expected one manuscript declaration for each of nine released panels")

    checks = []
    for figure, required_claims in PANEL_CLAIMS.items():
        declaration = declarations[figure][0]
        images = [local_path(target) for _, target in LINKS.findall(declaration)
                  if urlsplit(target).path.endswith(".png")]
        expected = DECK / "rendered/figures" / f"{figure}.png"
        if images != [expected]:
            raise ValueError(f"Panel image association mismatch: {figure}")
        claims = visible_claim_tokens(declaration)
        if claims != required_claims:
            raise ValueError(f"Panel claim association mismatch: {figure}")
        checks.append({"id": figure, "path": expected.relative_to(ROOT).as_posix(),
                       "claim_ids": sorted(claims)})
    return checks


def source_link_checks(document: str, source_rows: list[dict], *, original_document: str,
                       comment_spans: list[tuple[int, int]]) -> list[dict]:
    """Join the bounded direct source routes to verified ledger paths/bytes."""
    sources = {row["id"]: row for row in source_rows}
    if len(sources) != len(source_rows):
        raise ValueError("Duplicate retained source IDs")
    # Search each original comment-free interval independently, so a hidden
    # opening bracket cannot consume a visible link. Regex positions remain
    # absolute and agree with the visible mask used for the Controls join.
    links = []
    start = 0
    for comment_start, comment_end in comment_spans:
        links.extend(LINKS.finditer(original_document, start, comment_start))
        start = comment_end
    links.extend(LINKS.finditer(original_document, start))
    controls_pattern = (r"(?m)^- \*\*Controls\*\*:[^\r\n]*"
                        r"(?:(?:\r\n|\r|\n) {2}[^\S\r\n]*\S[^\r\n]*)*")
    controls = list(re.finditer(controls_pattern, document))
    if len(controls) != 1:
        raise ValueError("Expected one Controls source-route bullet")
    controls = controls[0]
    checks = []
    for label, source_id in SOURCE_LINKS.items():
        matches = [match for match in links if match[1] == label]
        source = sources.get(source_id)
        if len(matches) != 1 or source is None:
            raise ValueError(f"Source link association mismatch: {source_id}")
        link = matches[0]
        cited_id = None
        if label in CONTROLS_LINKS:
            if not controls.start() <= link.start() < controls.end():
                raise ValueError(f"Source citation ID mismatch: {source_id}")
            adjacent = re.match(r"\s*\(`([A-Z][A-Z0-9_]*)`\)",
                                document[link.end():controls.end()])
            if adjacent is None or adjacent[1] != source_id:
                raise ValueError(f"Source citation ID mismatch: {source_id}")
            cited_id = adjacent[1]
        path = local_path(link[2])
        if path.relative_to(ROOT).as_posix() != source["path"]:
            raise ValueError(f"Source link association mismatch: {source_id}")
        actual = digest(path.read_bytes())
        if actual != source["sha256"]:
            raise ValueError(f"Source link digest mismatch: {source_id}")
        check = {"label": label, "source_id": source_id, "path": source["path"],
                 "commit": source["commit"], "sha256": actual}
        if cited_id is not None:
            check["adjacent_source_id"] = cited_id
        checks.append(check)
    return checks


def main() -> None:
    document_bytes = DOCUMENT.read_bytes()
    original_document = document_bytes.decode("utf-8")
    comment_spans = [(match.start(), match.end())
                     for match in HTML_COMMENTS.finditer(original_document)]
    # Preserve character offsets and line boundaries for joins to the original
    # text. Hidden comments cannot supply visible claims; unclosed ones hide to EOF.
    document = HTML_COMMENTS.sub(
        lambda match: re.sub(r"[^\r\n]", " ", match[0]), original_document)
    local_links, external_links = set(), set()
    for _, target in LINKS.findall(document):
        parsed = urlsplit(target)
        if parsed.scheme:
            if parsed.scheme != "https":
                raise ValueError(f"Unexpected external link scheme: {target}")
            external_links.add(target)
            continue
        path = local_path(target)
        if not path.is_file():
            raise ValueError(f"Missing local link target: {target}")
        local_links.add(path.relative_to(ROOT).as_posix())

    claims = json.loads((DECK / "claims.json").read_bytes())["claims"]
    known_claims = {row["id"] for row in claims}
    source_rows = json.loads((DECK / "sources.json").read_bytes())["citations"]
    cited_tokens = visible_claim_tokens(document)
    cited_claims = cited_tokens & known_claims
    unknown = cited_tokens - known_claims - {row["id"] for row in source_rows}
    if not cited_claims or unknown:
        raise ValueError(f"Unknown or absent claim/source IDs: {unknown}")
    panel_associations = panel_checks(document, original_document)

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

    evidence_links = source_link_checks(document, source_rows,
                                       original_document=original_document,
                                       comment_spans=comment_spans)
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
        "scope": "Local link existence, declared panel/image/claim associations, direct "
                 "evidence-link path/byte joins, retained Git source pins and image identity; "
                 "external URLs are listed but not fetched; prose and numerical/context "
                 "transcription require separate review.",
        "document": DOCUMENT.relative_to(ROOT).as_posix(),
        "document_sha256": digest(document_bytes),
        "document_interpretation": "HTML comments masked with equal-length whitespace "
                                   "preserving newlines and original offsets; named direct "
                                   "links are read independently in comment-free original "
                                   "intervals; Controls continuations cannot cross blank "
                                   "lines; raw and visible table lines share CR/LF boundaries; "
                                   "table delimiters are checked in original text; "
                                   "inline-link destinations excluded from claim tokens; "
                                   "the digest binds the original unmodified bytes. "
                                   "Panel checks require two delimited tables with eight "
                                   "panel declarations and the separate Fig06 paragraph, "
                                   "including whitespace-only paragraph separators.",
        "helper_sha256": digest(Path(__file__).read_bytes()),
        "claim_ids": sorted(cited_claims),
        "local_links": sorted(local_links),
        "external_links_not_fetched": sorted(external_links),
        "source_checks": source_checks,
        "panel_association_checks": panel_associations,
        "source_link_checks": evidence_links,
        "source_link_scope": "Ten declared direct evidence links, including adjacent singleton "
                             "IDs on the three Controls routes; supporting source IDs "
                             "without direct links are checked as retained Git pins only.",
        "rendered_image_checks": image_checks,
        "native_execution": False,
        "rendering": False,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
