"""Permission gate for automated data sources (REQ-BRD-02)."""

import json
import os

_DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_sources.json")
ALLOWED_STATUSES = {"approved"}


class SourcePermissionError(ValueError):
    pass


def load_source_registry(path=None):
    target = path or _DEFAULT_PATH
    with open(target, encoding="utf-8") as fh:
        doc = json.load(fh)
    if not isinstance(doc, dict) or not isinstance(doc.get("sources"), dict):
        raise SourcePermissionError("invalid data source registry at %s" % target)
    return doc


def check_source_permission(source_id, *, mode="scheduled", registry=None, registry_path=None):
    """Gate scheduled and evaluation paths against the dated permission registry.

    Returns the source metadata dict when permitted; raises SourcePermissionError if unknown,
    prohibited, or pending terms review when mode is 'scheduled' or 'evaluation'.
    """
    reg = registry if registry is not None else load_source_registry(registry_path)
    sources = reg.get("sources") or {}
    entry = sources.get(source_id)
    if entry is None:
        if mode in ("scheduled", "evaluation"):
            raise SourcePermissionError(
                "data source %r is unknown in data_sources.json; blocked from %s path" % (source_id, mode)
            )
        return {"status": "unknown", "attribution": str(source_id)}
    status = str(entry.get("status") or "unknown").strip().lower()
    if mode in ("scheduled", "evaluation") and status not in ALLOWED_STATUSES:
        raise SourcePermissionError(
            "data source %r has status %r (checked %s); blocked from %s path until approved"
            % (source_id, status, entry.get("checked_on") or "undated", mode)
        )
    return dict(entry, id=source_id)
