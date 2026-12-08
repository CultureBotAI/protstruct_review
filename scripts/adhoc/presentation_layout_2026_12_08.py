#!/usr/bin/env python3
"""Measure every current presentation slide through its existing renderer.

Consumes already generated figures from a supplied export directory. It creates
one new JSON diagnostic receipt, no PNG/PDF/figure assets or scientific outputs.
Every slide is attempted so a failed slide cannot hide later layout failures.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "data/coscientists/openscientist/slides_2026-12-08"
SPEC = importlib.util.spec_from_file_location("presentation_builder_2026_12_08", PACKAGE / "build_deck.py")
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


def inspect_layout(export_dir: str) -> dict[str, Any]:
    source = builder.repository_path(export_dir, must_exist=False)
    builder.require(source.is_dir(), f"Missing export directory: {export_dir}")
    deck = builder.load_json((PACKAGE / "deck.json").read_bytes())
    builder.validate_deck(deck)
    matplotlib, plt, _, Image = builder.render_dependencies()
    figures: dict[str, Path] = {}
    figure_receipts = []
    for fid in builder.FIGURE_IDS:
        path = source / "figures" / f"{fid}.png"
        relative = path.relative_to(ROOT).as_posix()
        try:
            builder.repository_path(relative)
            raw = path.read_bytes()
            dimensions = builder.png_dimensions(raw)
            builder.require(dimensions == [3328, 1360], f"{fid}: unexpected image dimensions {dimensions}")
            figures[fid] = path
            figure_receipts.append({"id": fid, "path": relative, "sha256": builder.sha256(raw),
                                    "dimensions_px": dimensions, "available": True})
        except (builder.DeckError, OSError) as error:
            figure_receipts.append({"id": fid, "path": relative, "available": False, "error": str(error)})
    rows = []
    for number, slide in enumerate(deck["slides"], 1):
        prior_figures = set(plt.get_fignums())
        row: dict[str, Any] = {"id": slide["id"], "number": number, "kind": slide["kind"]}
        try:
            fid = slide.get("figure_id")
            builder.require(not fid or fid in figures, f"Required generated figure unavailable: {fid}")
            canvas = builder.render_slide(slide, number, len(deck["slides"]), figures, plt, Image)
            row["layout_bounds"] = canvas.bounds()
            row["status"] = "passed"
        except (builder.DeckError, OSError) as error:
            row.update({"status": "failed", "error_type": type(error).__name__, "error": str(error)})
        finally:
            # render_slide can fail before returning its Canvas. Close those too.
            for figure_number in set(plt.get_fignums()) - prior_figures:
                plt.close(figure_number)
        rows.append(row)
    return {
        "schema": "protstruct_presentation_layout_diagnostic_2026_12_08_v1",
        "purpose": "Current text/image layout diagnostic; no scientific or visual acceptance implied.",
        "renderer": "build_deck.render_slide followed by Canvas.bounds",
        "inputs": {
            "deck": builder.file_receipt(PACKAGE / "deck.json", ROOT),
            "builder": builder.file_receipt(PACKAGE / "build_deck.py", ROOT),
            "diagnostic_source": builder.file_receipt(Path(__file__).resolve(), ROOT),
            "existing_figures": figure_receipts,
        },
        "runtime": builder.runtime_receipt(matplotlib, Image),
        "slide_count": len(rows), "slide_ids": [row["id"] for row in rows],
        "passed_count": sum(row["status"] == "passed" for row in rows),
        "failed_count": sum(row["status"] == "failed" for row in rows),
        "slides": rows, "human_visual_review_required": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-dir", required=True, help="Repository-relative existing export containing figures/")
    parser.add_argument("--output", required=True, help="New repository-relative JSON receipt in the dated package or .temp/")
    args = parser.parse_args(argv)
    try:
        output = builder.output_path(args.output)
        builder.require(output.suffix == ".json", "Diagnostic receipt must use the .json suffix")
        receipt = inspect_layout(args.export_dir)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as handle:
            json.dump(receipt, handle, indent=2, sort_keys=True, ensure_ascii=False)
            handle.write("\n")
        print(f"Layout checks: {receipt['passed_count']} passed, {receipt['failed_count']} failed; {args.output}")
        for row in receipt["slides"]:
            if row["status"] == "failed":
                print(f"{row['id']}: {row['error']}")
        return 1 if receipt["failed_count"] else 0
    except (builder.DeckError, OSError, json.JSONDecodeError) as error:
        print(f"Layout diagnostic failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
