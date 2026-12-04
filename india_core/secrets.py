"""Secrets loading, path validation, content scanning, and log masking.

Secrets are read only from environment variables or a user-profile file outside the
repository and outside synced folders. Secret values are never logged or returned in status.
"""

import os
import re

from india_core.paths import is_sync_folder

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET_ENV = ("KITE_API_KEY", "KITE_API_SECRET", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")
_SECRET_KEY = re.compile(
    r"(token|secret|password|passwd|totp|api_?key|enctoken|account_?no|account_?number|demat|client_?id|\bpan\b)",
    re.I,
)
_SAFE_KEY_SUFFIXES = ("_env", "_file", "_dir", "_path", "_count", "_len", "_status")

_SECRET_PATTERNS = (
    ("telegram bot token", re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{30,}\b")),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("google api key", re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}\b")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/=]{16,}\b", re.I)),
    (
        "credential assignment",
        re.compile(
            r"(?i)\b(?:KITE_API_KEY|KITE_API_SECRET|TELEGRAM_BOT_TOKEN|TELEGRAM_CHAT_ID|ENCTOKEN|API_SECRET|"
            r"ACCESS_TOKEN|PASSWORD|TOTP)\s*[:=]\s*[\"']?([A-Za-z0-9_\-.:/+=]{6,})[\"']?"
        ),
    ),
    (
        "account identifier",
        re.compile(
            r"(?i)\b(?:account_?(?:no|number|num|id)|account|demat_?(?:id|no|number)|client_?id|bo_?id)\s*[:=]\s*"
            r"[\"']?((?=[A-Z0-9\-]*\d)[A-Z0-9\-]{6,20})[\"']?"
        ),
    ),
    ("cdsl bo id", re.compile(r"\b(?:120|130)\d{13}\b")),
    ("pan identifier", re.compile(r"(?i)\bpan\s*[:=]\s*[\"']?([A-Z]{5}\d{4}[A-Z])[\"']?")),
)


def _inside(child, parent):
    child_n = os.path.normcase(os.path.abspath(child))
    parent_n = os.path.normcase(os.path.abspath(parent))
    return child_n == parent_n or child_n.startswith(parent_n.rstrip("\\/") + os.sep)


def default_secrets_file(env=None):
    env = os.environ if env is None else env
    home = env.get("USERPROFILE") or env.get("HOME") or os.path.expanduser("~")
    return os.path.normpath(os.path.join(home, ".india-trader", "secrets.env"))


def default_token_file(env=None):
    env = os.environ if env is None else env
    base = env.get("LOCALAPPDATA") or env.get("XDG_DATA_HOME") or os.path.expanduser("~")
    return os.path.normpath(os.path.join(base, "india-trader", "kite_token.json"))


def validate_secrets_path(path, *, root=ROOT):
    """Refuse a secrets file inside the repository or a synced folder."""
    abs_path = os.path.normpath(os.path.abspath(path))
    if _inside(abs_path, root):
        raise ValueError("secrets file %s is inside the repository: keep secrets in user profile or env" % path)
    if is_sync_folder(abs_path):
        raise ValueError("secrets file %s is inside a synced folder (Drive, OneDrive, Dropbox): keep it local" % path)
    return abs_path


def _parse_env_file(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            key, val = s.split("=", 1)
            key = key.strip()
            val = val.strip().strip("\"'")
            if key in SECRET_ENV and val:
                out[key] = val
    return out


def load_secrets(env=None, secrets_file=None, *, root=ROOT):
    """Load optional secrets from environment variables, then user-profile secrets.env."""
    env = os.environ if env is None else env
    values = {}
    candidate = secrets_file or default_secrets_file(env)
    if candidate and os.path.exists(candidate):
        validate_secrets_path(candidate, root=root)
        values.update(_parse_env_file(candidate))
    for name in SECRET_ENV:
        if env.get(name):
            values[name] = env[name]
    return values


def secret_status(env=None, secrets_file=None, *, root=ROOT):
    """Which optional secrets are set, by name only. Never the value."""
    loaded = load_secrets(env=env, secrets_file=secrets_file, root=root)
    return {name: bool(loaded.get(name)) for name in SECRET_ENV}


def secret_values(env=None, secrets_file=None, *, root=ROOT):
    loaded = load_secrets(env=env, secrets_file=secrets_file, root=root)
    return [loaded[name] for name in SECRET_ENV if loaded.get(name) and len(loaded[name]) >= 4]


def _mask_token(val):
    if len(val) <= 4:
        return "***masked***"
    return val[:2] + "***masked***" + val[-2:]


def scan_text_for_secrets(text, extra_secrets=()):
    """Return [(label, masked_match)] for any secret value or credential/account pattern in text."""
    findings = []
    if not text:
        return findings
    for secret in extra_secrets:
        if secret and len(secret) >= 4 and secret in text:
            findings.append(("configured secret", "***masked***"))
    for label, pattern in _SECRET_PATTERNS:
        for m in pattern.finditer(text):
            val = m.group(1) if m.lastindex else m.group(0)
            findings.append((label, _mask_token(val)))
    return findings


def mask_text(text, secrets=()):
    """Mask known secrets and credential/account patterns in log or report text."""
    if not isinstance(text, str):
        return text
    out = text
    for s in secrets:
        if s and len(s) >= 4 and s in out:
            out = out.replace(s, "***masked***")
    for _, pattern in _SECRET_PATTERNS:
        def _repl(m):
            if m.lastindex:
                whole = m.group(0)
                val = m.group(1)
                return whole.replace(val, "***masked***")
            return "***masked***"
        out = pattern.sub(_repl, out)
    return out


def mask(obj, secrets=()):
    """A copy with secret-looking keys blanked and any known secret/account pattern removed from strings."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            ks = str(k)
            low = ks.lower()
            is_meta = any(low.endswith(suf) for suf in _SAFE_KEY_SUFFIXES)
            if _SECRET_KEY.search(ks) and not is_meta and not isinstance(v, (dict, list, bool)) and v not in (None, ""):
                out[k] = "***masked***"
            else:
                out[k] = mask(v, secrets)
        return out
    if isinstance(obj, list):
        return [mask(v, secrets) for v in obj]
    if isinstance(obj, str):
        return mask_text(obj, secrets)
    return obj
