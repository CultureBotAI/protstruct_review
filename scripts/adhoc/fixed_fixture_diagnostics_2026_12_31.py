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
        # At most three layers here: a filename in an exception, an optional
        # JSON record, and the assertion's representation of either one.
        spellings = pending = {root}
        for _ in range(3):
            quoted = set()
            for form in pending:
                quoted.update(json.dumps(form, ensure_ascii=flag)[1:-1] for flag in (True, False))
                for render in (repr, ascii):
                    quoted.add(render(form)[1:-1])
                    # An enclosing double quote can force single-quoted repr.
                    quoted.add(render(form + '"')[1:-2])
            pending = quoted - spellings
            if not pending:
                break
            spellings = spellings | pending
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
