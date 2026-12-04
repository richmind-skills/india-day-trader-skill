"""Defaults for local working data and archives."""

import os

SYNC_MARKERS = ("my drive", "google drive", "googledrive", "onedrive", "dropbox", "icloud")


def is_sync_folder(path):
    low = os.path.normpath(str(path)).lower().replace("\\", "/")
    return any(marker in low for marker in SYNC_MARKERS)


def ensure_local_working_dir(path, *, force_sync=False, env=None):
    """Refuse a working folder inside a synced drive unless explicitly forced."""
    env = os.environ if env is None else env
    forced = force_sync or str(env.get("TRADER_ALLOW_SYNC", "")).strip() == "1"
    if is_sync_folder(path) and not forced:
        raise ValueError(
            "working folder %s is inside a synced folder (Drive, OneDrive, Dropbox): keep trader-in on local disk"
            % path
        )
    return path


def working_directory(env=None, default="trader-in", *, allow_sync=False):
    env = os.environ if env is None else env
    folder = env.get("TRADER_IN") or default
    if not allow_sync:
        ensure_local_working_dir(folder, env=env)
    return folder


def archive_directory(env=None, default=None):
    env = os.environ if env is None else env
    return env.get("TRADER_ARCHIVE") or default


def work_path(relative):
    """Return a CLI default while preserving relative paths when no override is set."""
    folder = working_directory()
    if folder == "trader-in":
        return folder + "/" + relative
    return os.path.join(os.path.expanduser(folder), *relative.split("/"))
