"""Supported beta APIs for informational reports, without native execution.

Input files and installed resources are read-only. Only ``copy_examples`` writes,
to a new explicitly supplied destination. Large retained evidence is external.
"""
from __future__ import annotations

import hashlib
from importlib.resources import files
import json
import os
from pathlib import Path
import stat

from ._internal.retained_phenix_job import JobEvidenceError, report_retained_job

__all__ = ["JobEvidenceError", "assess_manifest", "assess_pair", "copy_examples",
           "report_retained_job", "replay_t05"]

# These are the three supported, unchanged historical bundles. A caller must
# additionally supply the expected manifest digest; paths never select a run.
T05_MANIFESTS = frozenset({
    "ef54a865cc9671ca21c64189111a9b4e05ed2a4e6814c2210e40ea37c8251979",  # START attempt04
    "221c3e0249b8b2fa14c04f7a83eccea69a1916006e699b54d2f6b06d95f3afd2",  # START attempt01
    "769d1e2891b67fcb264c12f990dae523fccfe21d727ddcf067ab41d6d31cfad3",  # owned control01
})


def assess_pair(manifest: dict, *, base_dir: Path) -> dict:
    """Hash-check and measure a supported PDB pair; no quality verdict or writes."""
    from ._internal.assess_pair import assess_pair as implementation

    return implementation(manifest, base_dir=Path(base_dir))


def assess_manifest(manifest_path: Path) -> dict:
    """Read a schema-1 pair manifest and report its verified coordinate changes."""
    from ._internal.assess_pair import assess_manifest as implementation

    return implementation(Path(manifest_path))


def _read_t05_manifest(path: Path) -> bytes:
    """Read only the opened regular file; never block on a FIFO manifest."""
    with open(path, "rb", opener=lambda name, flags: os.open(name, flags | os.O_NONBLOCK)) as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("T05 manifest must be a regular file")
        return stream.read()


def replay_t05(evidence_root: Path, *, manifest_sha256: str) -> dict:
    """Replay one supported retained T05 directory, including its full inventory.

The supplied digest must name a supported original manifest. A moved bundle is
admitted without rewriting native receipts or resolving their historical paths.
Replay consistency is not an independent scientific measurement or a grade.
"""
    from ._internal.onesar_t05_diagnostic import replay

    if manifest_sha256 not in T05_MANIFESTS:
        raise ValueError("unsupported T05 manifest digest; see ref/installable_beta.md")
    root = Path(evidence_root)
    manifest = root / "manifest.json"
    if root.is_symlink() or manifest.is_symlink():
        raise ValueError("T05 evidence root and manifest must not be symlinks")
    raw = _read_t05_manifest(manifest)
    if hashlib.sha256(raw).hexdigest() != manifest_sha256:
        raise ValueError("T05 manifest bytes differ from the supplied sha256")
    result = replay(root)
    if _read_t05_manifest(manifest) != raw:
        raise ValueError("T05 manifest changed during replay")
    return {
        **result,
        "manifest_sha256": manifest_sha256,
        "assessment_verdict_status": "informational",
        "pass_criterion_bindings": [],
    }


def copy_examples(destination: Path) -> dict[str, str]:
    """Copy complete owned examples into a fresh directory and return local paths.

Resources are accessed using the Python 3.11-compatible Traversable interface;
no writable package directory or directory ``as_file`` support is required.
If a write fails, already written files remain for inspection.
"""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    inventory = {}

    def copy_tree(source, target, relative):
        for child in sorted(source.iterdir(), key=lambda entry: entry.name):
            output = target / child.name
            name = relative / child.name
            if child.is_dir():
                output.mkdir()
                copy_tree(child, output, name)
            elif child.is_file():
                raw = child.read_bytes()
                with output.open("xb") as handle:
                    handle.write(raw)
                inventory[name.as_posix()] = hashlib.sha256(raw).hexdigest()

    copy_tree(files("protstruct_review").joinpath("examples"), destination, Path())
    with (destination / "SHA256SUMS.json").open("x", encoding="utf-8") as handle:
        json.dump(inventory, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return {"pair": str(destination / "pair" / "pair-manifest.json"),
            "owned_success": str(destination / "owned-success" / "descriptor.json"),
            "owned_failed": str(destination / "owned-failed" / "descriptor.json")}
