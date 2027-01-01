"""Read synthetic test checkpoints independently for #2188/#2201/#2202, 2026-12-31.

Return the report, a compact diagnostic summary and any failed reads.
No study files are read. The caller redacts the test directory before logging.
"""
import json


def redact(value, root):
    """Replace fixture paths in decoded fields before JSON can escape them."""
    if isinstance(value, dict):
        return {redact(k, root): redact(v, root) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item, root) for item in value]
    if isinstance(value, str):
        # unittest can quote a JSON message again. The surrounding message
        # can also force single quotes even when repr(root) uses double quotes.
        forms = {root, json.dumps(root, ensure_ascii=False)[1:-1], json.dumps(root)[1:-1]}
        spellings = set(forms)
        for form in forms:
            for render in (repr, ascii):
                spellings.add(render(form)[1:-1])
                spellings.add(render(form + '"')[1:-2])
        for spelling in sorted(spellings, key=len, reverse=True):
            value = value.replace(spelling, "<fixture>")
    return value


def read_object(path, errors):
    try:
        data = json.loads(path.read_bytes())
        if not isinstance(data, dict):
            raise TypeError("expected an object")
        return data
    except (OSError, ValueError, TypeError) as exc:
        errors[path.name] = type(exc).__name__
        return {}


def checkpoint(path):
    errors = {}
    report = read_object(path / "report.json", errors)
    detail = read_object(path / "diagnostics.json", errors)
    if any(k not in report for k in ("stage", "status")):
        errors.setdefault("report.json", "incomplete")
    fits = report.get("fits", {})
    original = fits.get("original", {}) if isinstance(fits, dict) else None
    if not isinstance(original, dict):
        errors.setdefault("report.json", "malformed fit")
        original = {}
    summary = {"stage": report.get("stage"), "status": report.get("status"),
               "original": original.get("fit_k_b_ks_bs"),
               "reproduces": original.get("reproduces_candidate"),
               "failure": detail.get("failure", ""), "unreadable": errors}
    return report, summary
