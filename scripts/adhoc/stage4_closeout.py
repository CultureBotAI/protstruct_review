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


@contextmanager
def observe_export():
    """Observe the single bound P6-3 SVG save, including transient artist state."""
    from matplotlib.collections import PathCollection
    from matplotlib.figure import Figure
    from matplotlib.text import Annotation, Text
    from matplotlib.transforms import IdentityTransform

    save = Figure.savefig
    draw_points = PathCollection.draw
    draw_text = Text.draw
    exports = []

    @wraps(save)
    def capture(figure, stream, *args, **kwargs):
        painted = []

        @wraps(draw_points)
        def points(artist, renderer):
            gid = artist.get_gid() or ""
            if gid.startswith("p63_") and "_points__" in gid:
                # Scatter positions use the offset transform. The marker itself
                # must stay at the origin, independently of the SVG save DPI.
                if type(artist.get_transform()) is not IdentityTransform:
                    raise ValueError("P6-3 marker transform changed during export")
                painted.append(artist)
            return draw_points(artist, renderer)

        @wraps(draw_text)
        def text(artist, renderer):
            gid = artist.get_gid() or ""
            if isinstance(artist, Annotation) and gid.startswith("p63_") and "_label__" in gid:
                if (artist.get_clip_box() is not None or artist.get_clip_path() is not None
                        or artist.get_annotation_clip() is not None):
                    raise ValueError("P6-3 annotation clipping changed during export")
                painted.append(artist)
            return draw_text(artist, renderer)

        with patch.object(PathCollection, "draw", points), patch.object(Text, "draw", text):
            result = save(figure, stream, *args, **kwargs)
        exports.append((figure, stream.getvalue(), painted))
        return result

    with patch.object(Figure, "savefig", capture):
        yield exports


def verify_export(exports, figure, published):
    """Bind the emitted SVG tree to the Figure whose artists the caller checks."""
    from matplotlib.collections import PathCollection
    from matplotlib.text import Annotation

    if len(exports) != 1 or exports[0][0] is not figure:
        raise ValueError("Expected one export of the returned Figure")
    _, raw, painted = exports[0]
    markers = [a for ax in figure.axes for a in ax.collections if isinstance(a, PathCollection)
               and (a.get_gid() or "").startswith("p63_") and "_points__" in a.get_gid()]
    labels = [a for ax in figure.axes for a in ax.texts if isinstance(a, Annotation)
              and (a.get_gid() or "").startswith("p63_") and "_label__" in a.get_gid()]
    if not markers or not labels or Counter(painted) != Counter(markers + labels):
        raise ValueError("Exported P6-3 artist inventory differs from the returned Figure")
    # The caller checks the provenance payload independently. Only this one
    # inserted element may differ from Matplotlib's original output.
    emitted = ET.fromstring(published)
    if (emitted[0].tag != "{http://www.w3.org/2000/svg}desc"
            or emitted[0].get("id") != "stage4_provenance_binding"):
        raise ValueError("Missing SVG provenance")
    emitted.remove(emitted[0])
    if ET.tostring(emitted) != ET.tostring(ET.fromstring(raw)):
        raise ValueError("Published SVG differs from the observed export")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    directory = parser.parse_args().case
    files = ("raw-endpoints.json", "raw-pairs.json", "input.json", "draw-spec.json")
    count = verify_pairs(*(json.loads((directory / name).read_bytes()) for name in files))
    print(json.dumps({"case": directory.name, "pairs_checked": count}))
