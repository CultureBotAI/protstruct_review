"""Stage 4 fixture checks for #1815, #1828, #2071 and #2073, 2026-12-19.

Check paired records against raw declarations and observe P6-3 SVG export.
The optional CLI reads one retained 7183 case directory and prints the number
of pairs checked. It never executes the historical helpers or writes results.
"""

from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from functools import wraps
import json
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET


def _index(rows, field):
    result = {row[field]: row for row in rows}
    if not rows or len(result) != len(rows):
        raise ValueError(f"Missing or duplicate {field}")
    return result


def _identity(row):
    # Equality alone admits True and 1.0 as model 1.
    model, dataset = row["model_num"], row["dataset_id"]
    if type(model) is not int or model < 1:
        raise ValueError("Expected a positive integer model_num")
    if not isinstance(dataset, str) or not dataset.strip():
        raise ValueError("Expected a dataset_id")
    return model, dataset


def verify_pairs(endpoints, declarations, payload, spec):
    """Derive the expected model and dataset from both raw endpoints."""
    raw = _index(endpoints, "endpoint_id")
    retained = _index(payload["endpoint_records"], "endpoint_id")
    pairs = _index(declarations, "pair_id")
    normalized = _index(payload["paired_profile_records"], "pair_id")
    projected = _index([
        row for panel in spec["metric_channel_panels"]
        for tier in panel["tier_subpanels"] for row in tier["paired_records"]
    ], "pair_id")
    if raw.keys() != retained.keys() or pairs.keys() != normalized.keys() or pairs.keys() != projected.keys():
        raise ValueError("Endpoint or pair inventory differs")
    for key, endpoint in raw.items():
        if _identity(endpoint) != _identity(retained[key]):
            raise ValueError(f"Endpoint identity differs for {key}")
    for key, declaration in pairs.items():
        before = declaration["before_endpoint_id"]
        after = declaration["after_endpoint_id"]
        expected = _identity(raw[before])
        if expected != _identity(raw[after]):
            raise ValueError(f"Raw endpoint identities differ for {key}")
        for row in normalized[key], projected[key]:
            if ((row["before_endpoint_id"], row["after_endpoint_id"]) != (before, after)
                    or _identity(row) != expected):
                raise ValueError(f"Pair identity differs for {key}")
    return len(pairs)


def _paint_state(artist):
    """Freeze the owned point or label in data space, independent of SVG DPI."""
    from matplotlib.collections import PathCollection
    from matplotlib.colors import to_rgba
    from matplotlib.transforms import Bbox, TransformedBbox
    import numpy as np

    if (artist.get_path_effects() or artist.get_agg_filter() is not None
            or artist.get_sketch_params() is not None or artist.get_rasterized()):
        raise ValueError("P6-3 unexpected drawing effect during export")
    axis = artist.axes
    figure = axis.get_figure()
    if not (artist.get_visible() and axis.get_visible() and figure.get_visible()):
        raise ValueError("P6-3 artist hidden during export")
    common = (
        id(artist), artist.get_gid(), artist.get_visible(), artist.get_alpha(),
        axis.get_gid(), tuple(axis.get_position().bounds), tuple(figure.get_size_inches()),
        axis.get_xlim(), axis.get_ylim(), axis.get_xscale(), axis.get_yscale(),
        artist.get_clip_on(), artist.get_zorder(), axis.get_zorder(),
    )
    if isinstance(artist, PathCollection):
        transform = artist.get_transform()
        if not transform.is_affine or not np.array_equal(transform.get_matrix(), np.eye(3)):
            raise ValueError("P6-3 marker transform changed during export")
        box = artist.get_clip_box()
        expected = TransformedBbox(Bbox.unit(), axis.patch.get_transform())
        if (not artist.get_clip_on() or artist.get_clip_path() is not None or box is None
                or not np.array_equal(box.extents, expected.extents)):
            raise ValueError("P6-3 point clipping changed during export")
        offsets = artist.get_offsets()
        if artist.get_offset_transform() is not axis.transData or np.ma.is_masked(offsets):
            raise ValueError("P6-3 point placement changed during export")
        return common + (
            tuple(map(tuple, offsets)), tuple(artist.get_sizes()),
            tuple(map(tuple, artist.get_facecolors())), tuple(map(tuple, artist.get_edgecolors())),
            tuple((tuple(map(tuple, p.vertices)), None if p.codes is None else tuple(p.codes))
                  for p in artist.get_paths()),
        )
    if (artist.get_clip_box() is not None or artist.get_clip_path() is not None
            or artist.get_annotation_clip() is not None):
        raise ValueError("P6-3 annotation clipping changed during export")
    return common + (
        tuple(artist.xy), artist.xycoords, artist.anncoords, tuple(artist.get_position()),
        artist.get_text(), to_rgba(artist.get_color()), artist.get_fontsize(),
        tuple(artist.get_fontfamily()), artist.get_fontweight(), artist.get_rotation(),
        artist.get_horizontalalignment(), artist.get_verticalalignment(),
    )


def _inventory(figure):
    from matplotlib.collections import PathCollection
    from matplotlib.text import Annotation

    markers = [a for ax in figure.axes for a in ax.collections if isinstance(a, PathCollection)
               and (a.get_gid() or "").startswith("p63_") and "_points__" in a.get_gid()]
    labels = [a for ax in figure.axes for a in ax.texts if isinstance(a, Annotation)
              and (a.get_gid() or "").startswith("p63_") and "_label__" in a.get_gid()]
    if not markers or not labels:
        raise ValueError("Missing P6-3 artists")
    return Counter(map(_paint_state, markers + labels))


@contextmanager
def observe_export():
    """Observe the single bound P6-3 SVG save, including transient artist state."""
    from matplotlib.collections import PathCollection
    from matplotlib.figure import Figure
    from matplotlib.text import Annotation, Text

    save = Figure.savefig
    draw_points = PathCollection.draw
    draw_text = Text.draw
    exports = []

    @wraps(save)
    def capture(figure, stream, *args, **kwargs):
        expected = _inventory(figure)
        painted = Counter()

        @wraps(draw_points)
        def points(artist, renderer):
            gid = artist.get_gid() or ""
            if gid.startswith("p63_") and "_points__" in gid:
                painted[_paint_state(artist)] += 1
            return draw_points(artist, renderer)

        @wraps(draw_text)
        def text(artist, renderer):
            gid = artist.get_gid() or ""
            if isinstance(artist, Annotation) and gid.startswith("p63_") and "_label__" in gid:
                painted[_paint_state(artist)] += 1
            return draw_text(artist, renderer)

        with patch.object(PathCollection, "draw", points), patch.object(Text, "draw", text):
            result = save(figure, stream, *args, **kwargs)
        if painted != expected:
            raise ValueError("P6-3 paint state changed during export")
        exports.append((figure, stream.getvalue(), painted))
        return result

    with patch.object(Figure, "savefig", capture):
        yield exports


def _svg_root(svg, *, original=False):
    """Admit only the known declarations, with Matplotlib's DTD on raw input."""
    text = svg.decode("utf-8") if isinstance(svg, bytes) else svg
    if original:
        text = text.removeprefix('<?xml version="1.0" encoding="utf-8" standalone="no"?>').lstrip()
        text = text.removeprefix(
            '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN"\n'
            '  "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">'
        )
    else:
        text = text.removeprefix("<?xml version='1.0' encoding='utf-8'?>")
    # Neither document in this fixture uses comments, processing instructions,
    # CDATA, or entity declarations. A default parser would discard some of them.
    if "<!" in text or "<?" in text:
        raise ValueError("Published SVG or observed export has unexpected document nodes")
    root = ET.fromstring(text)
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Published SVG or observed export has an unexpected root")
    return root


def _tree(node):
    # Preserve namespace identity even when the default namespace is rebound.
    return node.tag, node.attrib, node.text, node.tail, tuple(map(_tree, node))


def verify_export(exports, figure, published, expected_provenance):
    """Bind every element of the published SVG to the checked Figure and fixture."""
    if len(exports) != 1 or exports[0][0] is not figure:
        raise ValueError("Expected one export of the returned Figure")
    _, raw, painted = exports[0]
    if painted != _inventory(figure):
        raise ValueError("Exported P6-3 artist inventory differs from the returned Figure")
    expected = _svg_root(raw, original=True)
    desc = ET.Element("{http://www.w3.org/2000/svg}desc", id="stage4_provenance_binding")
    desc.text = expected_provenance
    expected.insert(0, desc)
    if _tree(_svg_root(published)) != _tree(expected):
        raise ValueError("Published SVG differs from the observed export or expected provenance")


def verify_redraw(exports, figure, style, background, fixture_id):
    """Check what the returned Figure paints outside the renderer's save call."""
    from io import BytesIO
    import matplotlib as mpl
    from matplotlib.figure import Figure

    stream = BytesIO()
    with mpl.rc_context(style):
        Figure.savefig(figure, stream, format="svg", facecolor=background, edgecolor="none",
                       metadata={"Date": None, "Creator": "protstruct_review.phenix_stage4_plots",
                                 "Title": f"P6-3:{fixture_id}"})
    if _tree(_svg_root(stream.getvalue(), original=True)) != _tree(_svg_root(exports[0][1], original=True)):
        raise ValueError("Returned P6-3 Figure paints a different SVG")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    directory = parser.parse_args().case
    files = ("raw-endpoints.json", "raw-pairs.json", "input.json", "draw-spec.json")
    count = verify_pairs(*(json.loads((directory / name).read_bytes()) for name in files))
    print(json.dumps({"case": directory.name, "pairs_checked": count}))
