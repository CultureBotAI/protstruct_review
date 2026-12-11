#!/usr/bin/env python3
"""Inspect beta artifacts and write their digests; authored 2026-12-08.

Inputs: --dist containing exactly one wheel and one source archive; optional
--rebuilt-wheel from that source archive. Outputs: fresh --output-dir with
archive-inventory.json, SHA256SUMS, and failure.json on an inspection error.
No product code, dependency installation, build or native tool is executed.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import traceback
import zipfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def guide_links(raw):
    """The distributed guide must not depend on omitted sibling documents."""
    targets = re.findall(r"\[[^\]]+\]\(([^)]+)\)", raw.decode("utf-8"))
    reviewed = "https://github.com/CultureBotAI/protstruct_review/blob/f712398303dd4de02c00382bb55789d6c57a9361/ref/"
    expected = {reviewed + "first_use.md#4-assess-your-own-starting-and-final-pdb-files",
                reviewed + "retained_phenix_job.md"}
    require(expected.issubset(targets), "distributed guide lost a reviewed-source contract link")
    require(all(target.startswith(("https://", "#")) for target in targets),
            "distributed guide contains a relative file link outside its documented artifact closure")
    return targets


def inspect(args):
    wheels = list(args.dist.glob("*.whl"))
    sources = list(args.dist.glob("*.tar.gz"))
    require(len(wheels) == len(sources) == 1, "expected exactly one wheel and one source archive")
    wheel, source = wheels[0], sources[0]
    result = {}
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "duplicate wheel entries")
        for name in names:
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts, "unsafe wheel path")
            require(path.parts[0] == "protstruct_review" or path.parts[0].endswith((".dist-info", ".data")),
                    "unexpected wheel top-level package")
            require("__pycache__" not in path.parts and not name.endswith(".pyc"), "bytecode in wheel")
        require(any(name.endswith(".data/scripts/protstruct-review-mcp") for name in names), "MCP installed script missing")
        for suffix in ("api.py", "cli.py", "examples/pair/start.pdb", "examples/owned-success/source.json",
                       "examples/owned-failed/source.json", "resources/probe_SOURCE_SHA256SUMS"):
            require("protstruct_review/" + suffix in names, "missing wheel closure: " + suffix)
        wheel_guide = archive.read("protstruct_review/docs/installable_beta.md")
        result[wheel.name] = names
        result["distributed_guide_links"] = {wheel.name: guide_links(wheel_guide)}
    with tarfile.open(source, "r:gz") as archive:
        names = []
        for member in archive.getmembers():
            path = PurePosixPath(member.name)
            require(not path.is_absolute() and ".." not in path.parts, "unsafe source path")
            require(member.isfile() or member.isdir(), "source archive contains a special file or symlink")
            require(not any(part in {".git", ".temp", ".venv", "__pycache__", "coscientists", "pdb_mtz", "phenix_docs"}
                            for part in path.parts), "unintended source/evidence in source archive")
            names.append(member.name)
        require(len(names) == len(set(names)), "duplicate source archive entries")
        require(any(name.endswith("/scripts/adhoc/package_build_hook_2026_12_08.py") for name in names), "source hook missing")
        guide_members = [name for name in names if name.endswith("/ref/installable_beta.md")]
        require(len(guide_members) == 1, "source archive must contain one installable beta guide")
        with archive.extractfile(guide_members[0]) as handle:
            source_guide = handle.read()
        require(source_guide == wheel_guide, "wheel and source archive guides differ")
        result[source.name] = names
        result["distributed_guide_links"][source.name] = guide_links(source_guide)
    if args.rebuilt_wheel:
        require(wheel.read_bytes() == args.rebuilt_wheel.read_bytes(), "wheel rebuilt from sdist differs byte-for-byte")
        result["sdist_wheel_byte_identical"] = True
    sums = "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in (wheel, source))
    (args.output_dir / "SHA256SUMS").write_text(sums, encoding="ascii")
    (args.output_dir / "archive-inventory.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--rebuilt-wheel", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    try:
        inspect(args)
    except Exception as error:
        (args.output_dir / "failure.json").write_text(json.dumps({
            "type": type(error).__name__, "reason": str(error), "traceback": traceback.format_exc(),
        }, indent=2) + "\n", encoding="utf-8")
        raise


if __name__ == "__main__":
    main()
