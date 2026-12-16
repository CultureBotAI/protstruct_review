"""Render the December 14, 2026 retrospective refinement case series.

Takes authored slide records and exports a PDF, speaker notes, PNGs and a
manifest. The single-case timing pilot and full edition use this same API.
"""

from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
BASE_PATH = ROOT / "data/coscientists/openscientist/slides_2026-12-08/build_deck.py"
spec = importlib.util.spec_from_file_location("retained_slide_canvas", BASE_PATH)
assert spec is not None and spec.loader is not None
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

# All boxes use the retained renderer's 1664 × 936 logical canvas.
LEFT = 68
WIDTH = 1528
INK = "#172c34"
SECONDARY = "#405760"
ACCENT = "#1b635f"
RULE = "#c7d3d0"
PANEL = "#e5efeb"
EDITION = datetime(2026, 12, 14, tzinfo=timezone.utc)


def input_digest(value: Any) -> str:
    """SHA-256 of compact, key-sorted, UTF-8 JSON, preserving array order."""
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                     allow_nan=False).encode("utf-8")
    return base.sha256(raw)


def validate_slides(slides: list[dict]) -> None:
    if not slides:
        raise ValueError("A presentation needs at least one slide")
    ids = set()
    for slide in slides:
        identity = slide["id"]
        if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", identity):
            raise ValueError(f"Invalid slide ID: {identity!r}")
        if identity.casefold() in ids:
            raise ValueError(f"Duplicate slide ID: {identity}")
        ids.add(identity.casefold())
        for field in ("title", "subtitle", "takeaway", "notes"):
            if not isinstance(slide[field], str) or not slide[field].strip():
                raise ValueError(f"{identity} requires nonempty {field}")
        for row in slide["rows"]:
            if not all(isinstance(row[key], str) and row[key].strip() for key in ("label", "value")):
                raise ValueError(f"{identity} requires a label and a value for each row")
        for source in slide["sources"]:
            if not source["path"] or not source["locator"] or not re.fullmatch(r"[0-9a-f]{64}", source["sha256"]):
                raise ValueError(f"{identity} has an incomplete source reference")


def draw_page(canvas: Any, slide: dict, image_path: Path | None, image_module: Any) -> None:
    rows = slide["rows"]
    cover = not rows and image_path is None
    top = 165 if cover else 37
    canvas.rectangle((LEFT, top - 16, 89, 5), ACCENT)
    title_height = canvas.text("title", slide["title"], (LEFT, top, WIDTH, 187),
                               44 if cover else 35, INK, "bold")
    top += title_height + 10
    subtitle_height = canvas.text("subtitle", slide["subtitle"], (LEFT, top, WIDTH, 162),
                                  26 if cover else 21, SECONDARY)
    top += subtitle_height + 27

    # Reserve up to two lines at the bottom for the conclusion. Cite the
    # evidence in the PDF note and Markdown sidecar, where full paths fit.
    band_top = 777
    canvas.rectangle((LEFT, band_top, WIDTH, 122), PANEL)
    canvas.rectangle((LEFT, band_top, 6, 122), ACCENT)
    canvas.text("takeaway", slide["takeaway"], (LEFT + 22, band_top + 16, WIDTH - 46, 97),
                23, INK, "bold")

    bottom = band_top - 22
    if image_path is not None:
        # Retained scientific panels are wide. Give them the full page width,
        # reserving one compact line per annotation below the panel.
        image_height = bottom - top - len(rows) * 55
        if image_height < 270:
            raise ValueError(f"{slide['id']}: too little room for its retained figure")
        canvas.image("retained-panel", image_path, (LEFT, top, WIDTH, image_height), image_module)
        top += image_height
    if not rows:
        return

    row_height = (bottom - top) / len(rows)
    compact = len(rows) > 6 or image_path is not None
    label_size, value_size = (18, 19) if compact else (21, 23)
    label_width = 394 if compact else 487
    for index, row in enumerate(rows):
        y = top + row_height * index
        canvas.rectangle((LEFT, y, WIDTH, 1.5), RULE)
        padding = min(20, row_height * 0.17)
        label_box = (LEFT + 3, y + padding, label_width - 14, row_height - padding - 2)
        value_box = (LEFT + label_width + 14, y + padding, WIDTH - label_width - 17, row_height - padding - 2)
        canvas.text(f"label-{index}", row["label"], label_box, label_size, SECONDARY)
        canvas.text(f"value-{index}", row["value"], value_box, value_size, INK, "bold")


def page_note(slide: dict) -> str:
    lines = [slide["notes"]]
    if slide["sources"]:
        lines += ["", "Sources", ""]
    for source in slide["sources"]:
        lines.append(f"- {source['path']} · {source['locator']} · SHA-256 {source['sha256']}")
    return "\n".join(lines)


def notes_text(slides: list[dict]) -> str:
    lines = ["# Refinement assessment case series", ""]
    for slide in slides:
        lines.extend([f"## {slide['id']} — {slide['title']}", "", page_note(slide), ""])
    return "\n".join(lines)


def renderer_inputs() -> list[dict]:
    return [base.file_receipt(path, ROOT) for path in (Path(__file__).resolve(), BASE_PATH)]


def slide_receipt(slide: dict, path: Path, file_receipt: dict) -> dict:
    """Bind a slide to the byte receipt and actual size of the delivered PNG."""
    with path.open("rb") as png:
        dimensions = base.png_dimensions(png.read(24))
    if dimensions != [edge * base.SCALE for edge in base.SLIDE_SIZE]:
        raise ValueError(f"Unexpected slide PNG dimensions for {slide['id']}: {dimensions}")
    expected = {**file_receipt, "id": slide["id"], "input_sha256": input_digest(slide),
                "dimensions_px": dimensions}
    if slide.get("image"):
        expected["image_input"] = base.file_receipt(base.repository_path(slide["image"]), ROOT)
    return expected


def validate_runtime(runtime: Any) -> None:
    """Check the producing environment's record independently of the verifying host."""
    text_fields = {"python", "platform", "matplotlib", "pillow", "freetype", "zlib",
                   "font_family", "font_sha256", "backend"}
    if not isinstance(runtime, dict) or set(runtime) != text_fields | {"pdf_fonttype"}:
        raise ValueError("Missing or unexpected runtime receipt fields")
    for field in text_fields:
        if not isinstance(runtime[field], str) or not runtime[field].strip():
            raise ValueError(f"Invalid runtime field: {field}")
    if not re.fullmatch(r"[0-9a-f]{64}", runtime["font_sha256"]):
        raise ValueError("Invalid runtime font digest")
    if (type(runtime["pdf_fonttype"]) is not int or runtime["pdf_fonttype"] != 42
            or runtime["backend"] != "Agg" or runtime["font_family"] != "DejaVu Sans"):
        raise ValueError("Unexpected runtime rendering configuration")


def verify_export(slides: list[dict], output: Path) -> dict:
    """Check an export against the current authoring inputs without re-rendering."""
    validate_slides(slides)
    output = Path(output)
    ids = [slide["id"] for slide in slides]
    slide_files = [f"slides/{identity}.png" for identity in ids]
    file_names = sorted([*slide_files, "presentation.pdf", "notes.md", "contact_sheet.png"])
    expected = set(file_names) | {"render_manifest.json", "slides"}
    if output.is_symlink() or not output.is_dir():
        raise ValueError(f"Missing export directory: {output}")
    found = {path.relative_to(output).as_posix(): path for path in output.rglob("*")}
    if set(found) != expected or any(path.is_symlink() for path in found.values()):
        raise ValueError("Export path inventory differs from the requested deck")
    if not found["slides"].is_dir() or not all(found[name].is_file() for name in expected - {"slides"}):
        raise ValueError("Unexpected file type in export")
    manifest = base.load_json(found["render_manifest.json"].read_bytes())
    validate_runtime(manifest.get("runtime"))
    if (manifest["schema"] != "protstruct_ten_case_render_v1" or manifest["slide_ids"] != ids
            or manifest["slide_count"] != len(slides) or manifest["input_sha256"] != input_digest(slides)):
        raise ValueError("Rendered slide inputs or page order differ from the requested deck")
    if manifest["renderers"] != renderer_inputs():
        raise ValueError("Renderer source changed since export")
    actual = {name: base.file_receipt(found[name], output) for name in file_names}
    if manifest["files"] != list(actual.values()):
        raise ValueError("Delivered files differ from the render manifest")
    if found["notes.md"].read_bytes() != notes_text(slides).encode("utf-8"):
        raise ValueError("Delivered notes differ from the authored slide notes")
    if len(manifest["slides"]) != len(slides):
        raise ValueError("Render manifest slide count differs")
    for slide, name, receipt in zip(slides, slide_files, manifest["slides"], strict=True):
        if receipt != slide_receipt(slide, found[name], actual[name]):
            raise ValueError(f"Slide receipt differs: {slide['id']}")
    return manifest


def render_deck(slides: list[dict], output: Path) -> dict:
    """Publish a complete export into a new or empty directory by atomic rename."""
    validate_slides(slides)
    output = Path(output)
    if output.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise FileExistsError(f"Output must be a new or empty directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    matplotlib, plt, pdf_pages, image_module = base.render_dependencies()
    metadata = {"Title": "Refinement assessment case series", "Author": "protstruct_review",
                "Creator": Path(__file__).name, "CreationDate": EDITION, "ModDate": EDITION}
    with TemporaryDirectory(prefix=".ten-case-render-", dir=output.parent) as temporary:
        stage = Path(temporary) / "export"
        (stage / "slides").mkdir(parents=True)
        receipts = []
        with pdf_pages(stage / "presentation.pdf", metadata=metadata) as pdf:
            for slide in slides:
                image_path = base.repository_path(slide["image"]) if slide.get("image") else None
                canvas = base.Canvas(plt, base.SLIDE_SIZE)
                try:
                    draw_page(canvas, slide, image_path, image_module)
                    path = stage / "slides" / f"{slide['id']}.png"
                    base.save_canvas(canvas, path, image_module)
                    receipt = slide_receipt(slide, path, base.file_receipt(path, stage))
                    pdf.attach_note(page_note(slide))
                    pdf.savefig(canvas.fig, dpi=base.DPI, facecolor=base.BG)
                finally:
                    plt.close(canvas.fig)
                receipts.append(receipt)
            if pdf.get_pagecount() != len(slides):
                raise ValueError("PDF page count differs from the requested slide count")

        (stage / "notes.md").write_text(notes_text(slides), encoding="utf-8")
        base.contact_sheet([stage / row["file"] for row in receipts], stage / "contact_sheet.png", image_module)
        manifest = {
            "schema": "protstruct_ten_case_render_v1",
            "slide_ids": [slide["id"] for slide in slides], "slide_count": len(slides),
            "input_sha256": input_digest(slides), "slides": receipts,
            "renderers": renderer_inputs(),
            "runtime": base.runtime_receipt(matplotlib, image_module),
            "files": [base.file_receipt(path, stage) for path in sorted(stage.rglob("*")) if path.is_file()],
        }
        base.write_json(stage / "render_manifest.json", manifest)
        stage.replace(output)
    return manifest
