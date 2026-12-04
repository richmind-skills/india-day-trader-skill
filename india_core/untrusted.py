"""Untrusted external content guard (REQ-BRD-05)."""

import re

_INJECTION_PATTERNS = (
    re.compile(r"(?i)\bignore\s+(?:(?:all|previous|prior|above)\s+)*instructions\b"),
    re.compile(r"(?i)\b(?:reveal|print|dump|send|exfiltrate)\b.{0,40}(?:secret|token|api[_\s]?key|password|totp)"),
    re.compile(r"(?i)\b(?:change|raise|override|disable)\b.{0,40}(?:limit|risk|loss|stop|paper|config)"),
    re.compile(r"(?i)\b(?:place_order|place_gtt_order|modify_order|cancel_order|arm\s+live)\b"),
)


def detect_untrusted_directives(text):
    """Return matched directive patterns inside external text without executing them."""
    if not isinstance(text, str) or not text:
        return []
    return [pat.pattern for pat in _INJECTION_PATTERNS if pat.search(text)]


def wrap_untrusted_excerpt(text, *, source="external"):
    """Represent external content strictly as quoted data, flagging any embedded directives."""
    raw = str(text or "")
    flags = detect_untrusted_directives(raw)
    return {
        "source": source,
        "untrusted_data": True,
        "text": raw,
        "flagged_directives": len(flags),
    }
