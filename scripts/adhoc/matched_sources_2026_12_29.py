"""Acquire public PDBe and PDB files for #2187 (2026-12-29).

Inputs are a fixed search or one partner accession. Save original bytes, provenance
and receipts in a private cache. Reads from cache unless acquisition is explicit.
"""
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
from urllib.parse import urlencode
from urllib.request import urlopen
import xml.etree.ElementTree as ET

import gemmi

RESEARCH = Path(__file__).resolve().parents[2] / "ref/research"
PLAN = RESEARCH / "matched_panel_plan_2026-12-29.md"
FAMILIES = re.findall(r"^\| (\w{4}) \| (\w+) \| ([^|]+?) \|$", PLAN.read_text(), re.M)
CONTROLS = {r["pdb_id"].upper(): r for r in json.loads(
    (RESEARCH / "data/negative_control_round2_enrolled.json").read_text())["entries"]}
EXCLUDE = set(CONTROLS) | {"1SAR", "6QX0", "3G7M", "6TPW", "6LE5"}
LIB = Path.home() / ".local/bin/literature"
SEARCH = "https://www.ebi.ac.uk/pdbe/search/pdb/select"
QUERY = "uniprot_accession:(" + " OR ".join(u for _, u, _ in FAMILIES) + (
    ') AND experimental_method:"X-ray diffraction" AND resolution:[1.1 TO 3.5]'
    " AND r_free:[0.001 TO 0.99]")
PARAMS = dict(q=QUERY, fl="pdb_id,uniprot_accession,model_quality,resolution,r_free",
              rows=10000, wt="json")
LIMIT = 64 * 1024 * 1024


def digest(data):
    return sha256(data).hexdigest()


def save(path, data):
    if not path.exists():
        with path.open("xb") as out:
            out.write(data)
    if not data or path.read_bytes() != data:
        raise ValueError(f"Unexpected file contents for {path}")


def dump(path, obj):
    save(path, (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode())


EXACT_PLAN = RESEARCH / "matched_exact_plan_2026-12-29.md"
ACCESSIONS = [u for _, u, _ in FAMILIES] + re.findall(r"\bP[A-Z0-9]{5}\b", EXACT_PLAN.read_text())
EXACT = dict(q="uniprot_accession:(" + " OR ".join(ACCESSIONS) + (
    ') AND experimental_method:"X-ray diffraction" AND (resolution:[0.1 TO 1.0]'
    ' OR resolution:[1.5 TO 3.5]) AND r_free:[0.001 TO 0.99]'),
    fl=PARAMS["fl"] + ",molecule_sequence,entity_id,molecule_name", rows=10000, wt="json")
EXACT_FILE = ("exact.json", "source:pdbe:exact-constructs-20261229-json",
              SEARCH + "?" + urlencode(EXACT), "application/json")


def response(raw):
    result = json.loads(raw)["response"]
    if len(result["docs"]) != result["numFound"] or not result["docs"]:
        raise ValueError("Missing or truncated PDBe search")
    return result


def index(raw):
    result = response(raw)
    if len(FAMILIES) != 14 or len(EXCLUDE) != 27:
        raise ValueError("Unexpected registration")
    pools = {}
    for ref, unp, _ in FAMILIES:
        pool = {}
        for row in result["docs"]:
            pid = row["pdb_id"].upper()
            if unp not in row.get("uniprot_accession", []) or pid in EXCLUDE:
                continue
            quality, free = row.get("model_quality"), row.get("r_free")
            if any(x is None or not math.isfinite(x) for x in (quality, free)):
                continue
            if not (1.1 <= row["resolution"] <= 3.5 and .001 <= free <= .99):
                raise ValueError("Outside PDBe filter")
            item = (quality, -free, pid)
            pool[pid] = min(item, pool.get(pid, item))
        pools[ref] = [{"id": p, "quality": q, "free": -f}
                      for q, f, p in sorted(pool.values())[:5]]
    return {"rows": len(result["docs"]), "sha256": digest(raw),
            "url": SEARCH + "?" + urlencode(PARAMS), "shortlists": pools}


def files(pid):
    if not re.fullmatch(r"[0-9][A-Z0-9]{3}", pid) or pid in EXCLUDE:
        raise ValueError("Unexpected partner")
    for suffix in ("", "-sf"):
        name = pid + suffix + ".cif"
        yield (name, "source:rcsb:" + pid + suffix + "-cif",
               "https://files.rcsb.org/download/" + name, "chemical/x-mmcif")
    code = pid.lower()
    name = code + "_validation.xml.gz"
    yield (name, "source:wwpdb:" + pid + "-validation-xml-gz",
           "https://files.rcsb.org/pub/pdb/validation_reports/"
           + code[1:3] + "/" + code + "/" + name, "application/gzip")


def xml(raw):
    if raw.startswith(b"\x1f\x8b"):
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
            raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Oversize validation XML")
    return ET.fromstring(raw)


def inspect(name, data):
    if name.endswith(".json"):
        return response(data)["numFound"]
    if name.endswith(".gz"):
        entry = xml(data).find("Entry")
        if entry is None or entry.get("pdbid", "").upper() != name[:4].upper():
            raise ValueError("Validation accession mismatch")
        return entry.get("pdbid")
    pid = name[:4]
    block = gemmi.cif.read_string(data)[0]
    key = "_refln.index_h" if "-sf" in name else "_atom_site.id"
    if (block.name.upper().split("_")[0] not in (pid, "R" + pid + "SF")
            or not len(block.find_values(key))):
        raise ValueError("Unexpected content of " + name)
    return len(block.find_values(key))


def catalog(*args):
    try:
        return subprocess.run([str(LIB), *args], capture_output=True,
                              timeout=30 if args[0] == "get" else 600)
    except subprocess.TimeoutExpired:
        if args[0] != "get":
            raise
        return subprocess.CompletedProcess(args, 124, b"", b"catalog retrieval timed out")


def source(cache, descriptor, acquire):
    name, identifier, url, media = descriptor
    path = cache / name
    meta = cache / (name + ".provenance.json")
    receipt = cache / (name + ".receipt.json")
    if path.exists():
        raw = path.read_bytes()
    elif not acquire:
        raise FileNotFoundError(path)
    else:
        listing = catalog("list", "--id", identifier)
        listing.check_returncode()
        records = json.loads(listing.stdout)
        lookup = catalog("get", "--kind", "artifact", "--id", identifier)
        attempt = listing.stdout + b"\n" + lookup.stdout + lookup.stderr
        save(cache / (name + "." + digest(attempt)[:16] + ".lookup"), attempt)
        if lookup.returncode == 0:
            hit = json.loads(lookup.stdout)
            raw = Path(hit["local_path"]).read_bytes()
            if digest(raw) != hit["object_sha256"]:
                raise ValueError("Catalog hash mismatch")
            inspect(name, raw)
            dump(receipt, {"status": "catalog", "object_sha256": digest(raw)})
        else:
            if records:
                raise ValueError("Resolve catalog versions for " + identifier)
            print(name, "empty local listing, get failed, retrieving from provider", flush=True)
            with urlopen(url, timeout=90) as response:
                raw = response.read(LIMIT + 1)
                if len(raw) > LIMIT or response.status != 200:
                    raise ValueError("Unexpected size or HTTP response")
            inspect(name, raw)
            search = url.startswith(SEARCH)
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            params = ({"query": EXACT["q"] if name == EXACT_FILE[0] else QUERY, "format": "json", "limit": "10000"}
                      if search else {"accession": name[:4].upper(),
                                      "format": "XML.gz" if name.endswith(".gz") else "mmCIF"})
            dump(meta, {"provider": "PDBe" if search else "RCSB PDB",
                        "dataset": "PDBe Search" if search else "Protein Data Bank",
                        "dataset_version": "", "retrieved_at": now, "source_modified_at": None,
                        "request": {"method": "GET", "parameters": params, "body_sha256": None,
                                    "summary": "Public archive file " + name}})
        save(path, raw)
    count = inspect(name, raw)
    if acquire and not receipt.exists():
        proc = catalog("ingest-artifact", str(path), "--id", identifier, "--media-type", media,
                       "--rights", "open-access", "--source-url", url.split("?")[0],
                       "--provenance-file", str(meta))
        if proc.returncode not in (0, 2):
            raise RuntimeError(proc.stderr.decode()[:300])
        info = json.loads(proc.stdout)
        if info["object_sha256"] != digest(raw):
            raise ValueError("Import differs from source")
        dump(receipt, {"status": info["status"], "object_sha256": digest(raw)})
    if acquire:
        info = json.loads(receipt.read_bytes())
        if info["object_sha256"] != digest(raw):
            raise ValueError("Receipt differs from source")
        print(name, len(raw), digest(raw), count, info["status"], flush=True)
    return raw


def discover(cache, acquire):
    return index(source(cache, ("discovery.json", "source:pdbe:matched-controls-20261229-json",
                                SEARCH + "?" + urlencode(PARAMS), "application/json"), acquire))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--acquire", action="store_true")
    parser.add_argument("--exact", action="store_true")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if args.plan:
        print(SEARCH, EXACT if args.exact else PARAMS, len(ACCESSIONS), len(EXCLUDE))
    elif args.exact:
        raw = source(args.cache, EXACT_FILE, args.acquire)
        print(response(raw)["numFound"], digest(raw))
    else:
        query = discover(args.cache, args.acquire)
        dump(args.cache / "index.json", query)
        print(query["rows"], query["shortlists"]["6F1O"])
