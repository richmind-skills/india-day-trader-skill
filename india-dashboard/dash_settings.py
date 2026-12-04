"""Compatibility wrapper around india_core.settings, india_core.secrets, and india_core.paths."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from india_core.market import IST  # noqa: E402,F401
from india_core.paths import SYNC_MARKERS, is_sync_folder  # noqa: E402,F401
from india_core.secrets import (  # noqa: E402,F401
    SECRET_ENV,
    mask,
    mask_text,
    scan_text_for_secrets,
    secret_status,
    secret_values,
)
from india_core.settings import (  # noqa: E402,F401
    DEFAULTS,
    LOOPBACK,
    SettingsError,
    expand,
    file_info,
    load,
    now_ist,
    read_json,
)
