#!/usr/bin/env python3
"""Export the dated retained-evidence presentation locally, without scientific runs.

One-slide and complete exports share render_slide(). Six historical PNGs are
copied; fig01 is a dated label-layout derivative of the pinned November builder.
Scientific inputs are read from exact committed Git blobs; deck text and this
builder are pinned separately as authoring inputs. An export directory must be
new. Raster/layout checks do not replace human slide review.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path, PurePosixPath
import platform
import re
import struct
import subprocess
import sys
from typing import Any


DECK_DIR = Path(__file__).resolve().parent
REPO_ROOT = DECK_DIR.parents[3]
PACKAGE = DECK_DIR.relative_to(REPO_ROOT).as_posix()
BASE = "data/coscientists/openscientist"
OLD_PACKAGE = f"{BASE}/slides_2026-11-06"
COHORT_BUILDER = f"{OLD_PACKAGE}/build_figures.py"
START_PACKAGE = f"{BASE}/retained_1sar_t05_population_2026_12_06_attempt04"
H_SOURCE = f"{BASE}/slides_2026-12-05_1sar_hydrogen_disclosure/evidence.json"
SOURCE_COMMIT = "638682d7ce0ffba622a2ebf2bf8f7639fa9d2178"
HISTORICAL_COMMIT = "f3cfad326f28ddbf652dcdb0c5858443bee6e413"
SCHEMA = "protstruct_presentation_v1"
FIGURE_IDS = tuple(f"fig{i:02d}" for i in range(1, 10))
SLIDE_SIZE = (1664, 936)
FIGURE_SIZE = (1664, 680)
SCALE = 2
DPI = 200
BG, PANEL, INK, MUTED, ACCENT = (
    "#fbfbf8", "#f4f4ee", "#1a1a2e", "#5a6071", "#1f4e8c"
)
PALETTE = {
    "PHENIX": {"color": "#0072B2", "marker": "o"},
    "Gemmi": {"color": "#E69F00", "marker": "D"},
    "REFMAC": {"color": "#009E73", "marker": "^"},
    "wwPDB": {"color": "#CC79A7", "marker": "s"},
    "Standalone Reduce/Probe": {"color": INK, "marker": "s"},
}
KINDS = {"opening", "concept", "intro", "figure", "results", "contributions"}
SLIDE_FIELDS = {
    "id", "section", "kind", "title_general", "subtitle_technical", "message",
    "bullets", "terms", "experiment", "reading", "caption", "sources", "notes",
}


class DeckError(ValueError):
    """A source, schema, destination, or measured-layout failure."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise DeckError(message)


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_json(raw: bytes) -> Any:
    def unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            require(key not in result, f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=unique_pairs)


def repository_path(relative: str, *, must_exist: bool = True) -> Path:
    """Accept lexical in-repository paths, rejecting traversal and symlink aliases."""
    require(isinstance(relative, str) and bool(relative), "Path must be a nonempty string")
    rel = PurePosixPath(relative)
    require(
        not rel.is_absolute() and rel.as_posix() == relative
        and all(part not in {"", ".", "..", ".git"} for part in relative.split("/"))
        and "\\" not in relative and "\x00" not in relative,
        f"Unsafe repository path: {relative!r}",
    )
    path = REPO_ROOT.joinpath(*rel.parts)
    current = REPO_ROOT
    for component in rel.parts:
        current = current / component
        require(not current.is_symlink(), f"Symlink paths are not accepted: {relative}")
    require(path.resolve().is_relative_to(REPO_ROOT.resolve()), f"Path escapes repository: {relative}")
    if must_exist:
        require(path.is_file(), f"Missing source file: {relative}")
    return path


def output_path(relative: str) -> Path:
    path = repository_path(relative, must_exist=False)
    require(
        relative.startswith(PACKAGE + "/") or relative.startswith(".temp/"),
        "Output must be below the new dated package or repository .temp/",
    )
    require(not path.exists(), f"Output must be a new directory: {relative}")
    return path


def png_dimensions(raw: bytes) -> list[int]:
    require(len(raw) >= 24 and raw[:8] == b"\x89PNG\r\n\x1a\n"
            and raw[12:16] == b"IHDR", "Invalid PNG header")
    return list(struct.unpack(">II", raw[16:24]))


class EvidenceStore:
    """Exact, offline blob reads; cache each source once for a complete export."""

    def __init__(self) -> None:
        self.blobs: dict[tuple[str, str], bytes] = {}
        self.pins: dict[tuple[str, str], dict[str, Any]] = {}

    def read(self, path: str, commit: str, expected_sha: str | None = None) -> bytes:
        repository_path(path)
        require(bool(re.fullmatch(r"[0-9a-f]{40}", commit)), f"Invalid source commit: {commit!r}")
        key = (path, commit)
        if key not in self.blobs:
            process = subprocess.run(
                ["git", "-C", str(REPO_ROOT), "show", f"{commit}:{path}"],
                check=False, capture_output=True,
            )
            require(process.returncode == 0, f"Missing committed source {commit}:{path}")
            self.blobs[key] = process.stdout
            self.pins[key] = {
                "path": path, "commit": commit, "sha256": sha256(process.stdout),
                "bytes": len(process.stdout),
            }
        pin = self.pins[key]
        if expected_sha is not None:
            require(pin["sha256"] == expected_sha, f"Source hash mismatch: {commit}:{path}")
        return self.blobs[key]

    def json(self, path: str, commit: str = SOURCE_COMMIT,
             expected_sha: str | None = None) -> Any:
        return load_json(self.read(path, commit, expected_sha))

    def pin(self, path: str, commit: str = SOURCE_COMMIT) -> dict[str, Any]:
        self.read(path, commit)
        return dict(self.pins[(path, commit)])

    def all_pins(self) -> list[dict[str, Any]]:
        return [self.pins[key] for key in sorted(self.pins)]


def validate_deck(deck: Any, store: EvidenceStore | None = None) -> dict[str, Any]:
    require(isinstance(deck, dict), "Deck must be an object")
    require(set(deck) == {
        "schema", "source_commit", "title", "date", "audience", "duration_minutes", "slides"
    }, "Unexpected or missing deck fields")
    require(deck["schema"] == SCHEMA, "Unsupported presentation schema")
    require(deck["source_commit"] == SOURCE_COMMIT, "Current evidence commit changed")
    require(deck["date"] == "2026-12-08", "Wrong dated presentation")
    require(deck["duration_minutes"] == [30, 40], "Duration must retain the 30–40 minute scope")
    for key in ("title", "audience"):
        require(isinstance(deck[key], str) and bool(deck[key].strip()), f"Missing {key}")
    slides = deck["slides"]
    require(isinstance(slides, list) and 32 <= len(slides) <= 40, "Expected 32–40 slides")
    ids: set[str] = set()
    figures: list[str] = []
    citations: dict[str, tuple[str, str, str]] = {}
    for slide in slides:
        require(isinstance(slide, dict), "Slide must be an object")
        require(SLIDE_FIELDS <= set(slide) <= SLIDE_FIELDS | {"figure_id"},
                "Unexpected or missing slide fields")
        sid = slide["id"]
        require(isinstance(sid, str) and bool(re.fullmatch(r"S\d{2}[a-z]?", sid)), "Invalid slide id")
        require(sid not in ids, f"Duplicate slide identity: {sid}")
        ids.add(sid)
        require(slide["kind"] in KINDS, f"{sid}: invalid kind")
        for key in ("section", "title_general", "subtitle_technical", "message", "caption", "notes"):
            require(isinstance(slide[key], str), f"{sid}: {key} must be text")
        for key in ("section", "title_general", "subtitle_technical", "message"):
            require(bool(slide[key].strip()), f"{sid}: empty {key}")
        require(len(slide["notes"]) <= 1500, f"{sid}: notes exceed 1500 characters")
        for key in ("bullets", "experiment", "reading"):
            require(isinstance(slide[key], list)
                    and all(isinstance(item, str) and item.strip() for item in slide[key]),
                    f"{sid}: invalid {key}")
        require(isinstance(slide["terms"], list), f"{sid}: invalid terms")
        for term in slide["terms"]:
            require(isinstance(term, dict) and set(term) == {"term", "definition"}
                    and all(isinstance(item, str) and item.strip() for item in term.values()),
                    f"{sid}: invalid term")
        groups = sum(bool(slide[key]) for key in ("bullets", "terms", "experiment", "reading"))
        require(groups <= 3, f"{sid}: at most three body columns are supported")
        if slide["kind"] == "figure":
            require(slide.get("figure_id") in FIGURE_IDS, f"{sid}: unknown figure")
            require(groups == 0, f"{sid}: figure and takeaway bodies need separate slides")
            figures.append(slide["figure_id"])
        else:
            require(not slide.get("figure_id"), f"{sid}: figure_id on a non-figure slide")
        require(isinstance(slide["sources"], list), f"{sid}: invalid sources")
        for source in slide["sources"]:
            require(isinstance(source, dict) and set(source) == {"id", "path", "locator", "commit"},
                    f"{sid}: invalid source shape")
            require(all(isinstance(value, str) and value.strip() for value in source.values()),
                    f"{sid}: empty source field")
            require(bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", source["id"])), f"{sid}: invalid citation id")
            repository_path(source["path"])
            require(bool(re.fullmatch(r"[0-9a-f]{40}", source["commit"])), f"{sid}: invalid source commit")
            identity = (source["path"], source["locator"], source["commit"])
            require(source["id"] not in citations or citations[source["id"]] == identity,
                    f"{sid}: citation id {source['id']} identifies two sources")
            citations[source["id"]] = identity
            if store is not None:
                store.read(source["path"], source["commit"])
    require(set(figures) == set(FIGURE_IDS) and len(figures) == len(FIGURE_IDS),
            "The complete deck must use each figure fig01–fig09 exactly once")
    require(slides[0]["kind"] == "opening" and slides[-1]["kind"] == "contributions",
            "Deck must open with its promise and close with contributions")
    return deck


def start_summary(populations: dict[str, Any], comparison: dict[str, Any],
                  manifest: dict[str, Any]) -> dict[str, Any]:
    """Derive displayed START quantities while retaining distinct population meanings."""
    require(manifest["subject"] == "archived_1sar_START", "START source has the wrong subject")
    require(set(populations) == {"standalone", "phenix"}, "Unexpected START methods")
    require(comparison["scientific_comparison_admitted"] is False
            and comparison["causal_decomposition_established"] is False,
            "START diagnostic was promoted to an admitted or causal comparison")
    holds = manifest["scientific_holds"]
    for flag in ("development_frozen", "execution_authorized", "frozen_result_free",
                 "held_out_enrolled", "outcomes_included"):
        require(holds[flag] is False, f"Unexpected START scientific hold: {flag}")
    require(holds["selected_identifier"] is None and holds["actual_outcomes"] == []
            and holds["pass_criterion_bindings"] == [] and holds["refmac_followup"] == "held",
            "START holds no longer match this presentation's scope")
    rows: dict[str, Any] = {}
    record_ids = []
    for method in ("standalone", "phenix"):
        record = populations[method]
        require(record["original_input"]["sha256"] == manifest["input_origin"]["member_sha256"],
                f"{method}: wrong START input identity")
        require(record["independent_oracle"] is False
                and record["scientific_comparison_admitted"] is False
                and record["study_execution_authorized"] is False
                and record["synthetic"] is False,
                f"{method}: incompatible evidence classification")
        count = record["denominator_count"]
        pairs = record["clash_pair_count"]
        require(type(count) is int and count > 0 and count == len(record["denominator_keys"]),
                f"{method}: inconsistent denominator")
        require(type(pairs) is int and pairs == len(record["serious_pairs"]),
                f"{method}: inconsistent serious-pair count")
        require(math.isclose(record["clashscore"], 1000 * pairs / count, abs_tol=1e-10),
                f"{method}: clashscore does not match its own numerator and denominator")
        rows[method] = {
            "prepared_atom_records": len(record["prepared_atoms"]),
            "prepared_hydrogen_keys": len(record["prepared_hydrogen_keys"]),
            "selected_source_keys": len(record["prepared_source_keys"]),
            "selected_target_keys": len(record["prepared_target_keys"]),
            "generated_target_nodes": len(record["generated_target_nodes"]),
            "denominator": count, "serious_label_pairs": pairs,
            "clashscore_per_1000": record["clashscore"],
            "denominator_semantics": record["denominator_semantics"],
            "record_sha256": record["record_sha256"],
        }
        record_ids.append(record["record_sha256"])
    require(set(record_ids) == set(comparison["records"]), "Comparison cites different population records")
    return {"subject": manifest["subject"], "n_models": 1, "methods": rows,
            "comparison": comparison, "scientific_holds": holds,
            "independent_oracle": False}


def hydrogen_summary(evidence: dict[str, Any]) -> dict[str, Any]:
    require(evidence["record_kind"] == "slide_source_expectations_not_new_execution",
            "Hydrogen disclosure source kind changed")
    require(evidence["internal_active_scatterer_population_proven"] is False,
            "Written-output census cannot be substituted for an internal-scatterer census")
    require(evidence["policy"]["decision"] == "keep_defaults_disclose"
            and evidence["policy"]["make_hydr"] == "MAKE HYDR All"
            and evidence["policy"]["make_hout"] == "MAKE HOUT No", "Hydrogen policy mismatch")
    attempts = evidence["attempts"]
    require([item["attempt_id"] for item in attempts] == ["attempt03", "attempt04"],
            "Expected the two retained R4 diagnostic attempts")
    rows = []
    for item in attempts:
        require(item["subject_id"] == "R4", "Hydrogen source has the wrong subject")
        require(item["scientific_admission"] is False, "R4 diagnostic is not scientifically admitted")
        for fmt in ("pdb", "mmcif"):
            census = item[fmt]
            require(all(type(census[key]) is int and census[key] >= 0 for key in ("heavy", "H", "D")),
                    "Invalid atom count")
            total = sum(census[key] for key in ("heavy", "H", "D"))
            if fmt == "mmcif":
                require(total == census["atom_site_rows"], "mmCIF atom census is internally inconsistent")
                require(sum(census["H_occupancy_tokens"].values()) == census["H"],
                        "mmCIF hydrogen occupancy census is inconsistent")
            rows.append({"attempt": item["attempt_id"], "format": fmt, "total": total,
                         "producer": item["producer"], "heavy": census["heavy"],
                         "H": census["H"], "D": census["D"], "path": census["path"],
                         "sha256": census["sha256"]})
    return {"subject": "1SAR R4", "n_attempts": len(attempts), "rows": rows,
            "policy": evidence["policy"], "internal_active_scatterer_population_proven": False,
            "scientific_admission": False}


def prepare_inputs(deck: dict[str, Any], store: EvidenceStore) -> dict[str, Any]:
    validate_deck(deck, store)
    old = store.json(f"{OLD_PACKAGE}/figures.json")
    require(old["source_revision"] == HISTORICAL_COMMIT, "Historical scientific revision changed")
    require(len(old["figures"]) == 7, "Expected seven historical figures")
    figures: dict[str, Any] = {}
    for number, row in enumerate(old["figures"], 1):
        fid = f"fig{number:02d}"
        require(row["id"].startswith(fid + "_"), "Historical figure order or identity changed")
        path = f"{OLD_PACKAGE}/{row['file']}"
        raw = store.read(path, SOURCE_COMMIT, row["sha256"])
        require(png_dimensions(raw) == [value * SCALE for value in FIGURE_SIZE],
                f"{fid}: historical figure dimensions changed")
        for source in row["sources"]:
            store.read(source["path"], source["revision"], source["sha256"])
        figures[fid] = {"id": fid, "mode": "historical_png_copy", "input_path": path,
                        "input_commit": SOURCE_COMMIT, "historical": row,
                        "scientific_source_commit": HISTORICAL_COMMIT}
    figures["fig01"].update({
        "mode": "historical_layout_derivative",
        "derivative": {
            "id": "fig01_cohort_resolution_labels_2026-12-08",
            "date": "2026-12-08",
            "base_builder": store.pin(COHORT_BUILDER, SOURCE_COMMIT),
            "base_function": "build_fig01_cohort_resolution",
            "label_changes": {"stratum=T\n(n=20)": "stratum\nT\n(n=20)",
                              "stratum=F\n(n=2)": "stratum\nF\n(n=2)"},
            "scope": "Panel A label wrapping only; scientific inputs and all plotted content retained.",
        },
    })
    start_manifest = store.json(f"{START_PACKAGE}/manifest.json")
    populations = store.json(f"{START_PACKAGE}/populations.json", SOURCE_COMMIT,
                             start_manifest["populations"]["sha256"])
    comparison = store.json(f"{START_PACKAGE}/comparison.json", SOURCE_COMMIT,
                            start_manifest["comparison"]["sha256"])
    start = start_summary(populations, comparison, start_manifest)
    del populations
    figures["fig08"] = {
        "id": "fig08", "mode": "retained_record_plot", "summary": start,
        "sources": [store.pin(f"{START_PACKAGE}/{name}")
                    for name in ("populations.json", "comparison.json", "manifest.json")],
        "selectors": ["standalone|phenix/prepared_atoms", "prepared_hydrogen_keys",
                      "prepared_source_keys", "prepared_target_keys", "denominator_count",
                      "clash_pair_count", "clashscore", "generated_target_nodes"],
    }
    disclosure = store.json(H_SOURCE)
    hydrogen = hydrogen_summary(disclosure)
    for item in disclosure["attempts"]:
        for fmt in ("pdb", "mmcif"):
            store.read(item[fmt]["path"], SOURCE_COMMIT, item[fmt]["sha256"])
    store.read(disclosure["policy"]["path"], SOURCE_COMMIT, disclosure["policy"]["sha256"])
    figures["fig09"] = {
        "id": "fig09", "mode": "retained_record_plot", "summary": hydrogen,
        "sources": [store.pin(H_SOURCE)],
        "selectors": ["attempts[*]/pdb/{heavy,H,D}", "attempts[*]/mmcif/{heavy,H,D,atom_site_rows}",
                      "internal_active_scatterer_population_proven", "attempts[*]/scientific_admission"],
    }
    validate_figure_bindings(deck, figures)
    return figures


def validate_figure_bindings(deck: dict[str, Any], figures: dict[str, Any]) -> None:
    """Bind each plotted figure to its actual cited subject and source identity."""
    for slide in deck["slides"]:
        fid = slide.get("figure_id")
        if not fid:
            continue
        visible = " ".join(slide[key] for key in ("title_general", "subtitle_technical", "message", "caption"))
        require("1NAR" not in visible, f"{slide['id']}: retained figures must not be relabelled 1NAR")
        if fid in {"fig08", "fig09"}:
            require("1SAR" in visible, f"{slide['id']}: retained subject 1SAR must be visible")
            require(("START" if fid == "fig08" else "R4") in visible,
                    f"{slide['id']}: wrong retained subject stage")
            required_paths = ({f"{START_PACKAGE}/populations.json", f"{START_PACKAGE}/comparison.json"}
                              if fid == "fig08" else {H_SOURCE})
            require(required_paths <= {source["path"] for source in slide["sources"]
                                       if source["commit"] == SOURCE_COMMIT},
                    f"{slide['id']}: figure/source binding mismatch")
        else:
            require(any(source["path"] == f"{OLD_PACKAGE}/figures.json"
                        and figures[fid]["historical"]["id"] in source["locator"]
                        and source["commit"] == SOURCE_COMMIT for source in slide["sources"]),
                    f"{slide['id']}: historical figure/source binding mismatch")
            if fid == "fig01":
                require("2026-12-08 label-layout derivative" in slide["caption"]
                        and any(source["path"] == COHORT_BUILDER
                                and source["commit"] == SOURCE_COMMIT
                                and source["locator"] == "build_fig01_cohort_resolution"
                                for source in slide["sources"]),
                        f"{slide['id']}: cohort derivative/source binding mismatch")


def render_cohort_derivative(spec: dict[str, Any], store: EvidenceStore,
                            path: Path, plt: Any, Image: Any) -> dict[str, Any]:
    """Reuse the exact November plotting code, wrapping only its two stratum labels."""
    base = spec["derivative"]["base_builder"]
    namespace: dict[str, Any] = {
        "__name__": "pinned_november_cohort", "__file__": str(repository_path(base["path"]))}
    raw = store.read(base["path"], base["commit"], base["sha256"])
    exec(compile(raw, f"{base['commit']}:{base['path']}", "exec"), namespace)
    require(namespace["SOURCE_REVISION"] == HISTORICAL_COMMIT,
            "Cohort builder changed its scientific source revision")
    sources = {source["path"]: source for source in spec["historical"]["sources"]}

    def read_source(source_path: str) -> tuple[bytes, str]:
        require(source_path in sources, "Cohort builder requested an undeclared scientific source")
        source = sources[source_path]
        require(source["revision"] == HISTORICAL_COMMIT, "Cohort scientific input revision changed")
        blob = store.read(source_path, source["revision"], source["sha256"])
        return blob, sha256(blob)

    save_png = namespace["save_deterministic_png"]
    layout: dict[str, Any] = {}

    def save_derivative(fig: Any, _historical_path: Path) -> tuple[str, list[int]]:
        require(len(fig.axes) == 2, "Cohort panel structure changed")
        axis = fig.axes[0]
        labels = [label.get_text() for label in axis.get_xticklabels()]
        changes = spec["derivative"]["label_changes"]
        require(all(labels.count(label) == 1 for label in changes), "Cohort stratum labels changed")
        axis.set_xticklabels([changes.get(label, label) for label in labels])
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        boxes = [label.get_window_extent(renderer) for label in axis.get_xticklabels()]
        gap = min(right.x0 - left.x1 for left, right in zip(boxes, boxes[1:])) / SCALE
        require(gap >= 12, "Cohort category labels remain crowded")
        layout.update({"panel": "A", "labels": [label.get_text() for label in axis.get_xticklabels()],
                       "minimum_horizontal_gap_logical_px": gap,
                       "bounds_logical_px_bottom_left_origin": [
                           [value / SCALE for value in box.bounds] for box in boxes]})
        require(not path.exists(), "Cohort derivative output already exists")
        return save_png(fig, path)

    namespace["read_git_blob"] = read_source
    namespace["save_deterministic_png"] = save_derivative
    with plt.rc_context():
        namespace["configure_matplotlib"]()
        source_hashes: dict[str, str] = {}
        record = namespace["build_fig01_cohort_resolution"](path.parent.parent, source_hashes)
    require(source_hashes == {name: source["sha256"] for name, source in sources.items()},
            "Cohort derivative scientific source set changed")
    # Every scientific field must match; only the output file and its digest differ.
    scientific = {key: value for key, value in record.items() if key not in {"file", "sha256"}}
    historical = {key: value for key, value in spec["historical"].items() if key not in {"file", "sha256"}}
    require(scientific == historical,
            "Cohort derivative scientific record differs from the historical figure")
    with Image.open(path) as image:
        pixels = image.convert("RGB")
        return {"sha256": sha256(path.read_bytes()), "pixel_sha256": sha256(pixels.tobytes()),
                "dimensions_px": list(pixels.size), "layout_bounds": None,
                "layout_scope": "Pinned November geometry check plus measured category-label separation; human review required.",
                "derivative_label_layout": layout, "scientific_record_matches_historical": True}


def render_dependencies() -> tuple[Any, Any, Any, Any]:
    """Only absent optional packages are optional; broken installations fail normally."""
    missing = [name for name in ("matplotlib", "PIL") if importlib.util.find_spec(name) is None]
    require(not missing, "Rendering requires the locked slides extra: " + ", ".join(missing))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from PIL import Image

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.sans-serif": ["DejaVu Sans"],
        "font.size": 20, "text.color": INK, "figure.facecolor": BG,
        "figure.dpi": DPI, "savefig.dpi": DPI, "pdf.fonttype": 42,
        "ps.fonttype": 42, "text.usetex": False,
    })
    return matplotlib, plt, PdfPages, Image


class Canvas:
    """Fixed-font slide elements with bounds measured by the actual Agg renderer."""

    def __init__(self, plt: Any, size: tuple[int, int]) -> None:
        self.width, self.height = size
        self.fig = plt.figure(figsize=(size[0] / 100, size[1] / 100), dpi=DPI, facecolor=BG)
        self.fig.canvas.draw()
        self.elements: list[dict[str, Any]] = []

    def wrap(self, text: str, width: float, fontsize: float, weight: str) -> str:
        from matplotlib.font_manager import FontProperties

        renderer = self.fig.canvas.get_renderer()
        font = FontProperties(family="DejaVu Sans", size=fontsize, weight=weight)
        lines = []
        for paragraph in text.split("\n"):
            line = ""
            for word in paragraph.split():
                candidate = (line + " " + word).strip()
                pixels = renderer.get_text_width_height_descent(candidate, font, ismath=False)[0]
                if line and pixels > width * SCALE:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            lines.append(line)
        return "\n".join(lines)

    def text(self, label: str, text: str, box: tuple[float, float, float, float],
             fontsize: float = 24, color: str = INK, weight: str = "normal") -> float:
        if not text:
            return 0
        x, y, width, height = box
        wrapped = self.wrap(text, width, fontsize, weight)
        artist = self.fig.text(x / self.width, 1 - y / self.height, wrapped,
                               ha="left", va="top", fontsize=fontsize, color=color,
                               fontweight=weight, linespacing=1.22, parse_math=False)
        bbox = artist.get_window_extent(self.fig.canvas.get_renderer())
        self.elements.append({"id": label, "kind": "text", "artist": artist,
                              "box": list(box), "font_pt": fontsize})
        actual_height = bbox.height / SCALE
        require(actual_height <= height + 1, f"{label}: text exceeds its region ({actual_height:.1f}>{height})")
        return actual_height

    def rectangle(self, box: tuple[float, float, float, float], color: str) -> None:
        from matplotlib.patches import Rectangle

        x, y, width, height = box
        self.fig.add_artist(Rectangle((x / self.width, 1 - (y + height) / self.height),
                                      width / self.width, height / self.height,
                                      transform=self.fig.transFigure, facecolor=color,
                                      edgecolor="none", zorder=-1))

    def marker(self, x: float, y: float, tool: str) -> None:
        from matplotlib.lines import Line2D

        style = PALETTE[tool]
        self.fig.add_artist(Line2D([x / self.width], [1 - y / self.height],
                                   transform=self.fig.transFigure, marker=style["marker"],
                                   color=style["color"], markersize=12, linestyle="none"))

    def image(self, label: str, path: Path, box: tuple[float, float, float, float], Image: Any) -> None:
        x, y, width, height = box
        axis = self.fig.add_axes([x / self.width, 1 - (y + height) / self.height,
                                  width / self.width, height / self.height])
        with Image.open(path) as source:
            artist = axis.imshow(source.convert("RGB"), interpolation="none", aspect="equal")
        axis.set_axis_off()
        self.elements.append({"id": label, "kind": "image", "artist": artist,
                              "box": list(box)})

    def bounds(self) -> list[dict[str, Any]]:
        self.fig.canvas.draw()
        renderer = self.fig.canvas.get_renderer()
        result = []
        for item in self.elements:
            if item["kind"] == "text":
                require(item["font_pt"] * 100 / 72 >= 24,
                        f"{item['id']}: visible text is below 24 logical pixels")
            bbox = item["artist"].get_window_extent(renderer)
            actual = [bbox.x0 / SCALE, self.height - bbox.y1 / SCALE,
                      bbox.width / SCALE, bbox.height / SCALE]
            x, y, width, height = item["box"]
            ax, ay, aw, ah = actual
            require(ax >= x - 1 and ay >= y - 1 and ax + aw <= x + width + 1
                    and ay + ah <= y + height + 1,
                    f"{item['id']}: measured bounds {actual} exceed assigned region {item['box']}")
            require(ax >= -1 and ay >= -1 and ax + aw <= self.width + 1
                    and ay + ah <= self.height + 1, f"{item['id']}: clipped at canvas edge")
            row = {key: value for key, value in item.items() if key != "artist"}
            row["actual_bounds_logical_px"] = [round(value, 3) for value in actual]
            result.append(row)
        for index, first in enumerate(result):
            a, b, w, h = first["actual_bounds_logical_px"]
            for second in result[index + 1:]:
                c, d, v, t = second["actual_bounds_logical_px"]
                require(min(a + w, c + v) - max(a, c) <= 1
                        or min(b + h, d + t) - max(b, d) <= 1,
                        f"Measured element overlap: {first['id']} / {second['id']}")
        return result


def save_canvas(canvas: Canvas, path: Path, Image: Any) -> dict[str, Any]:
    bounds = canvas.bounds()
    image = Image.frombuffer("RGBA", canvas.fig.canvas.get_width_height(),
                             canvas.fig.canvas.buffer_rgba(), "raw", "RGBA", 0, 1).convert("RGB")
    image.save(path, format="PNG", optimize=False, compress_level=9)
    return {"file": path.name, "sha256": sha256(path.read_bytes()),
            "pixel_sha256": sha256(image.tobytes()), "dimensions_px": list(image.size),
            "layout_bounds": bounds}


def draw_start(summary: dict[str, Any], plt: Any) -> Canvas:
    canvas = Canvas(plt, FIGURE_SIZE)
    canvas.text("title", "One START model, two diagnostic populations", (45, 22, 1574, 79 - 22), 26, weight="bold")
    canvas.text("selection", "1SAR START · n = 1 model · retained native observations, 6 December 2026",
                (45, 79, 1574, 124 - 79), 18, MUTED)
    canvas.marker(810, 144, "Standalone Reduce/Probe")
    canvas.marker(1248, 144, "PHENIX")
    canvas.text("standalone", "Standalone Reduce/Probe", (835, 124, 410, 191 - 124), 18, INK, "bold")
    canvas.text("phenix", "PHENIX CLI-equivalent", (1273, 124, 350, 191 - 124), 18, PALETTE["PHENIX"]["color"], "bold")
    rows = [
        ("Prepared atom records / H–D keys", lambda r: f"{r['prepared_atom_records']:,} / {r['prepared_hydrogen_keys']:,}"),
        ("Selected source / target keys", lambda r: f"{r['selected_source_keys']:,} / {r['selected_target_keys']:,}"),
        ("Generated target nodes", lambda r: str(r["generated_target_nodes"])),
        ("Score denominator (atom count)", lambda r: f"{r['denominator']:,}"),
        ("Serious label pairs (count)", lambda r: str(r["serious_label_pairs"])),
        ("Clashscore (pairs per 1,000 atoms)", lambda r: f"{r['clashscore_per_1000']:.5f}"),
    ]
    for index, (label, value) in enumerate(rows):
        y = 191 + index * 55
        if index % 2 == 0:
            canvas.rectangle((40, y - 7, 1584, 51), PANEL)
        canvas.text(f"row{index}-label", label, (55, y, 730, 55), 19)
        for method, x in (("standalone", 860), ("phenix", 1300)):
            canvas.text(f"row{index}-{method}", value(summary["methods"][method]), (x, y, 300, 55), 21, weight="bold")
    canvas.text("caveat1", "Equal totals do not mean equal membership, prepared input, contact definition, or hydrogen coordinates.",
                (45, 543, 1574, 586 - 543), 18, MUTED)
    canvas.text("caveat2", "Standalone denominator: legacy occupancy-unfiltered count. PHENIX: native count-selected source population.",
                (45, 586, 1574, 632 - 586), 18, MUTED)
    canvas.text("source", "POPRAW / POPCMP · shared Probe lineage · no independent corroboration or causal attribution",
                (45, 632, 1574, 680 - 632), 18, ACCENT)
    return canvas


def draw_hydrogen(summary: dict[str, Any], plt: Any) -> Canvas:
    canvas = Canvas(plt, FIGURE_SIZE)
    green = PALETTE["REFMAC"]["color"]
    light = "#7fd1b9"
    canvas.text("title", "Written R4 outputs contain different atom populations", (45, 22, 1574, 80 - 22), 26, weight="bold")
    canvas.text("selection", "1SAR R4 · n = 2 diagnostic attempts · installed (03) and instrumented (04) producers",
                (45, 80, 1574, 125 - 80), 18, MUTED)
    canvas.marker(65, 144, "REFMAC")
    canvas.text("legend-heavy", "Heavy atoms", (91, 125, 310, 202 - 125), 19, green, "bold")
    canvas.rectangle((430, 132, 25, 25), light)
    canvas.text("legend-h", "Hydrogen (H)", (470, 125, 320, 202 - 125), 19)
    canvas.text("legend-unit", "Written atom counts · D = 0 in every output", (820, 125, 810, 202 - 125), 18, MUTED)
    max_total = max(row["total"] for row in summary["rows"])
    scale = 1050 / max_total
    for index, row in enumerate(summary["rows"]):
        y = 202 + index * 81
        label = f"Attempt {row['attempt'][-2:]} · {'PDB' if row['format'] == 'pdb' else 'mmCIF'}"
        canvas.text(f"row{index}-label", label, (45, y + 9, 430, 81 - 9), 21, weight="bold")
        heavy_width = row["heavy"] * scale
        canvas.rectangle((520, y, heavy_width, 56), green)
        canvas.text(f"row{index}-heavy", f"{row['heavy']:,}", (540, y + 8, heavy_width - 40, 56 - 8), 22, "white", "bold")
        if row["H"]:
            canvas.rectangle((520 + heavy_width, y, row["H"] * scale, 56), light)
            canvas.text(f"row{index}-h", f"{row['H']:,}", (540 + heavy_width, y + 8, row["H"] * scale - 40, 56 - 8), 22, INK, "bold")
        else:
            canvas.text(f"row{index}-h", "H = 0", (545 + heavy_width, y + 9, 330, 56 - 9), 20, MUTED)
    totals = {row["format"]: row["total"] for row in summary["rows"]}
    canvas.text("caveat", f"PDB: {totals['pdb']:,} records. mmCIF: {totals['mmcif']:,} records. Written files do not census internal active scatterers.",
                (45, 548, 1574, 597 - 548), 19, MUTED)
    canvas.text("policy", "Keep defaults, disclose · MAKE HYDR All / MAKE HOUT No · both attempts remain unadmitted",
                (45, 597, 1574, 641 - 597), 18, ACCENT)
    canvas.text("source", "HOUT · December 5 disclosure; no new refinement or native recount performed for this figure",
                (45, 641, 1574, 680 - 641), 18, MUTED)
    return canvas


def render_slide(slide: dict[str, Any], number: int, total: int,
                 figure_paths: dict[str, Path], plt: Any, Image: Any) -> Canvas:
    canvas = Canvas(plt, SLIDE_SIZE)
    # Regions extend to the next fixed anchor, rather than estimated font heights.
    # Actual drawn bounds and pairwise overlap checks still govern acceptance.
    if slide["kind"] == "figure":
        # The locked canary measured a 47.4 px title at this unchanged 28 pt.
        # Use the available header space up to the subtitle; retain hard bounds.
        canvas.text("title", slide["title_general"], (60, 13, 1544, 64 - 13), 28, weight="bold")
        canvas.text("subtitle", slide["subtitle_technical"], (60, 64, 1544, 98 - 64), 18, MUTED)
        canvas.text("message", slide["message"], (60, 98, 1544, 157 - 98), 18, ACCENT, "bold")
        canvas.image(slide["figure_id"], figure_paths[slide["figure_id"]],
                     (0, 157, 1664, 680), Image)
        canvas.text("caption", slide["caption"], (60, 842, 1544, 904 - 842), 18, MUTED)
    else:
        canvas.text("title", slide["title_general"], (60, 30, 1544, 106 - 30), 32, weight="bold")
        canvas.text("subtitle", slide["subtitle_technical"], (60, 106, 1544, 151 - 106), 20, MUTED)
        canvas.text("message", slide["message"], (60, 151, 1544, 250 - 151), 21, ACCENT, "bold")
        groups = [("Key points", slide["bullets"]), ("Terms", slide["terms"]),
                  ("Experiment", slide["experiment"]), ("Read the figure", slide["reading"])]
        groups = [(label, values) for label, values in groups if values]
        count = len(groups)
        if count:
            gap = 35
            width = (1544 - gap * (count - 1)) / count
            for index, (label, values) in enumerate(groups):
                x = 60 + index * (width + gap)
                canvas.rectangle((x, 250, width, 590), PANEL)
                canvas.text(f"group{index}", label, (x + 22, 273, width - 44, 338 - 273), 21, ACCENT, "bold")
                y = 338
                for item_index, value in enumerate(values):
                    key = f"group{index}-item{item_index}"
                    if isinstance(value, dict):
                        height = canvas.text(key + "-term", value["term"], (x + 22, y, width - 44, 840 - 22 - y), 21, weight="bold")
                        y += height + 9
                        height = canvas.text(key, value["definition"], (x + 22, y, width - 44, 840 - 22 - y), 20)
                    else:
                        height = canvas.text(key, "• " + value, (x + 22, y, width - 44, 840 - 22 - y),
                                             25 if count == 1 else 20)
                    y += height + 23
        if slide["caption"]:
            canvas.text("caption", slide["caption"], (60, 842, 1544, 904 - 842), 18, MUTED)
    refs = " · ".join(dict.fromkeys(source["id"] for source in slide["sources"]))
    canvas.text("citations", "Sources: " + refs if refs else "Editorial roadmap · see notes",
                (60, 904, 1120, 936 - 904), 18, MUTED)
    canvas.text("identity", f"{slide['id']} · {number}/{total} · 2026-12-08", (1190, 904, 414, 936 - 904), 18, MUTED)
    return canvas


def file_receipt(path: Path, root: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    return {"file": path.relative_to(root).as_posix(), "sha256": sha256(raw), "bytes": len(raw)}


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def write_notes(path: Path, deck: dict[str, Any], slides: list[dict[str, Any]], store: EvidenceStore) -> None:
    lines = [f"# {deck['title']}", "", f"Date: {deck['date']}. Evidence base: `{SOURCE_COMMIT}`.", "",
             "This sidecar retains presenter notes and full source identities. PDF pages contain short source IDs.",
             "Measured bounds are a clipping check. Every exported slide still requires visual review at presentation size.", ""]
    for slide in slides:
        lines += [f"## {slide['id']} — {slide['title_general']}", "", slide["subtitle_technical"], "",
                  slide["message"], "", slide["notes"], "", "Sources:", ""]
        for source in slide["sources"]:
            pin = store.pins[(source["path"], source["commit"])]
            lines += [f"- {source['id']}: `{source['path']}` · {source['locator']} · commit `{source['commit']}` · SHA-256 `{pin['sha256']}`"]
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def contact_sheet(paths: list[Path], output: Path, Image: Any) -> dict[str, Any]:
    columns, cell_w, cell_h = 4, 416, 234
    sheet = Image.new("RGB", (columns * cell_w, math.ceil(len(paths) / columns) * cell_h), BG)
    for index, path in enumerate(paths):
        with Image.open(path) as image:
            thumb = image.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb, ((index % columns) * cell_w, (index // columns) * cell_h))
    sheet.save(output, format="PNG", optimize=False, compress_level=9)
    return {"file": output.name, "dimensions_px": list(sheet.size), "sha256": sha256(output.read_bytes())}


def runtime_receipt(matplotlib: Any, Image: Any) -> dict[str, Any]:
    from matplotlib import font_manager, ft2font
    import zlib

    font = Path(font_manager.findfont("DejaVu Sans", fallback_to_default=False))
    return {"python": platform.python_version(), "platform": platform.platform(),
            "matplotlib": matplotlib.__version__, "pillow": Image.__version__,
            "freetype": ft2font.__freetype_version__, "zlib": zlib.ZLIB_VERSION,
            "font_family": "DejaVu Sans", "font_sha256": sha256(font.read_bytes()),
            "backend": "Agg", "pdf_fonttype": 42}


def compare_manifests(first: dict[str, Any], second: dict[str, Any]) -> dict[str, Any]:
    def slide_values(manifest: dict[str, Any], key: str) -> list[Any]:
        return [row[key] for row in manifest["slides"]]

    result = {
        "same_inputs": first["inputs"] == second["inputs"],
        "same_slide_ids": first["slide_ids"] == second["slide_ids"],
        "same_dimensions": slide_values(first, "dimensions_px") == slide_values(second, "dimensions_px"),
        "same_pixels": slide_values(first, "pixel_sha256") == slide_values(second, "pixel_sha256"),
        "same_measured_layout": slide_values(first, "layout_bounds") == slide_values(second, "layout_bounds"),
        "same_runtime": first["runtime"] == second["runtime"],
    }
    result["passed"] = all(result[key] for key in ("same_inputs", "same_slide_ids", "same_dimensions"))
    if result["same_runtime"]:
        result["passed"] = result["passed"] and result["same_pixels"] and result["same_measured_layout"]
    result["interpretation"] = (
        "Same-runtime raster and measured-layout comparison; PDF/PNG container bytes are recorded separately."
        if result["same_runtime"] else
        "Different runtime: only source identity, slide identity, and dimensions are required to match; inspect raster/layout differences."
    )
    return result


def authoring_inputs(deck: dict[str, Any]) -> list[dict[str, str]]:
    pins = []
    for name in ("deck.json", "claims.json", "outline.md", "slides.md", "questions.md", "README.md", "build_deck.py"):
        path = repository_path(f"{PACKAGE}/{name}")
        raw = path.read_bytes()
        require(bool(raw.strip()), f"Empty authoring source: {name}")
        if name == "deck.json":
            require(load_json(raw) == deck, "In-memory deck differs from the pinned authoring file")
        elif name == "claims.json":
            claims = load_json(raw)
            require(claims["schema"] == "protstruct_presentation_claims_v1"
                    and claims["source_commit"] == SOURCE_COMMIT,
                    "Claim table does not match the dated source package")
        pins.append({"path": f"{PACKAGE}/{name}", "sha256": sha256(raw)})
    return pins


def export_deck(deck: dict[str, Any], store: EvidenceStore, figures: dict[str, Any],
                destination: str, slide_id: str | None = None) -> dict[str, Any]:
    out = output_path(destination)
    selected = [slide for slide in deck["slides"] if slide_id is None or slide["id"] == slide_id]
    require(bool(selected), f"Unknown slide: {slide_id}")
    authoring_pins = authoring_inputs(deck)
    matplotlib, plt, PdfPages, Image = render_dependencies()
    # mkdir is exclusive: any existing result, including a failed export, is retained.
    out.parent.mkdir(parents=True, exist_ok=True)
    out.mkdir(exist_ok=False)
    (out / "figures").mkdir()
    (out / "slides").mkdir()
    figure_paths: dict[str, Path] = {}
    figure_receipts = []
    used_figures = sorted({slide["figure_id"] for slide in selected if slide["kind"] == "figure"})
    for fid in used_figures:
        spec = figures[fid]
        path = out / "figures" / f"{fid}.png"
        if spec["mode"] == "historical_png_copy":
            path.write_bytes(store.read(spec["input_path"], spec["input_commit"], spec["historical"]["sha256"]))
            with Image.open(path) as img:
                pixels = img.convert("RGB")
                receipt = {"file": path.name, "sha256": sha256(path.read_bytes()),
                           "pixel_sha256": sha256(pixels.tobytes()), "dimensions_px": list(pixels.size),
                           "layout_bounds": None,
                           "layout_scope": "Historical image internals unchanged; current slide image bounds are measured."}
        elif spec["mode"] == "historical_layout_derivative":
            path = out / "figures" / f"{spec['derivative']['id']}.png"
            receipt = render_cohort_derivative(spec, store, path, plt, Image)
        else:
            canvas = draw_start(spec["summary"], plt) if fid == "fig08" else draw_hydrogen(spec["summary"], plt)
            receipt = save_canvas(canvas, path, Image)
            plt.close(canvas.fig)
        receipt.update(spec)
        receipt["file"] = path.relative_to(out).as_posix()
        figure_receipts.append(receipt)
        figure_paths[fid] = path
    fixed_time = datetime(2026, 12, 8, tzinfo=timezone.utc)
    pdf_path = out / "presentation.pdf"
    slide_receipts, slide_paths = [], []
    with PdfPages(pdf_path, metadata={
        "Title": deck["title"], "Author": "protstruct_review", "Subject": "Retained-evidence methods review",
        "Creator": "protstruct_review build_deck.py", "CreationDate": fixed_time, "ModDate": fixed_time,
    }) as pdf:
        for slide in selected:
            number = next(index + 1 for index, item in enumerate(deck["slides"]) if item["id"] == slide["id"])
            canvas = render_slide(slide, number, len(deck["slides"]), figure_paths, plt, Image)
            path = out / "slides" / f"{number:02d}_{slide['id']}.png"
            receipt = save_canvas(canvas, path, Image)
            receipt.update({"id": slide["id"], "number": number,
                            "file": path.relative_to(out).as_posix(), "kind": slide["kind"]})
            pdf.attach_note(slide["notes"])
            pdf.savefig(canvas.fig, dpi=DPI, facecolor=BG)
            plt.close(canvas.fig)
            slide_receipts.append(receipt)
            slide_paths.append(path)
    write_notes(out / "notes.md", deck, selected, store)
    write_json(out / "figures_manifest.json", {
        "schema": "protstruct_presentation_figures_v1", "source_commit": SOURCE_COMMIT,
        "canvas_logical_px": list(FIGURE_SIZE), "render_scale": SCALE, "palette": PALETTE,
        "figures": figure_receipts,
    })
    manifest = {
        "schema": "protstruct_presentation_render_v1", "deck_schema": SCHEMA,
        "source_commit": SOURCE_COMMIT, "date": deck["date"], "mode": "canary" if slide_id else "full",
        "deck_slide_count": len(deck["slides"]), "slide_count": len(selected),
        "deck_slide_ids": [slide["id"] for slide in deck["slides"]],
        "slide_ids": [slide["id"] for slide in selected], "slides": slide_receipts,
        "canvas_logical_px": list(SLIDE_SIZE), "render_scale": SCALE,
        "inputs": {"authoring": authoring_pins, "committed_sources": store.all_pins()},
        "runtime": runtime_receipt(matplotlib, Image),
        "pdf": file_receipt(pdf_path, out),
        "contact_sheet": contact_sheet(slide_paths, out / "contact_sheet.png", Image),
        "sidecars": [file_receipt(out / name, out) for name in ("notes.md", "figures_manifest.json")],
        "layout_check": "Actual Agg text and image bounds fit assigned regions without element overlap.",
        "human_visual_review_required": True, "human_visual_review_recorded": False,
        "determinism_scope": "Fixed inputs, layout, font and metadata; renderer, font rasterizer and compression versions can affect bytes across platforms.",
    }
    write_json(out / "render_manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=f"{PACKAGE}/rendered", help="New repository-relative output directory")
    parser.add_argument("--slide", help="One-slide canary, retaining its full-deck slide number")
    parser.add_argument("--check-only", action="store_true", help="Validate schema and committed evidence without creating output")
    parser.add_argument("--compare", help="Repository-relative prior render_manifest.json; compare after a fresh export")
    args = parser.parse_args(argv)
    try:
        deck = load_json((DECK_DIR / "deck.json").read_bytes())
        authoring_inputs(deck)
        store = EvidenceStore()
        figures = prepare_inputs(deck, store)
        if args.check_only:
            require(not args.compare and not args.slide, "--check-only cannot be combined with --compare or --slide")
            print(f"Validated {len(deck['slides'])} slides, {len(figures)} figures, {len(store.pins)} committed source pins.")
            return 0
        previous = load_json(repository_path(args.compare).read_bytes()) if args.compare else None
        manifest = export_deck(deck, store, figures, args.output, args.slide)
        print(f"Exported {manifest['slide_count']} / {manifest['deck_slide_count']} slides to {args.output}; human visual review required.")
        if previous is not None:
            comparison = compare_manifests(previous, manifest)
            write_json(repository_path(args.output, must_exist=False) / "comparison.json", comparison)
            print(json.dumps(comparison, sort_keys=True))
            return 0 if comparison["passed"] else 1
        return 0
    except (DeckError, OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"Presentation export failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
