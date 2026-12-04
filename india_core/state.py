"""Atomic state persistence, advisory file locking, and idempotent order intent IDs."""

from contextlib import contextmanager
import copy
import hashlib
import json
import os
import threading
import time
import uuid

KITE_FIELDS = (
    "variety", "exchange", "tradingsymbol", "transaction_type", "quantity", "product",
    "order_type", "price", "validity", "validity_ttl", "disclosed_quantity", "trigger_price",
    "iceberg_legs", "iceberg_quantity", "tag",
)
GTT_FIELDS = (
    "exchange", "tradingsymbol", "transaction_type", "product", "trigger_type",
    "trigger_value", "quantity", "limit_price", "upper_trigger_value", "upper_quantity",
    "upper_limit_price", "lower_trigger_value", "lower_quantity", "lower_limit_price",
)

_THREAD_LOCKS = {}
_THREAD_LOCKS_GUARD = threading.Lock()


def _path_lock(path):
    key = os.path.normcase(os.path.abspath(path))
    with _THREAD_LOCKS_GUARD:
        lock = _THREAD_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _THREAD_LOCKS[key] = lock
        return lock


@contextmanager
def locked_file(path, *, timeout=10.0, stale_seconds=30.0):
    """Serialize read-modify-write cycles across threads and processes."""
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tlock = _path_lock(abs_path)
    lock_path = abs_path + ".lock"
    with tlock:
        deadline = time.monotonic() + timeout
        fd = None
        while True:
            try:
                fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, ("%d\n" % os.getpid()).encode("ascii"))
                os.close(fd)
                fd = None
                break
            except FileExistsError:
                try:
                    age = time.time() - os.path.getmtime(lock_path)
                    if age > stale_seconds:
                        os.unlink(lock_path)
                        continue
                except OSError:
                    pass
                if time.monotonic() >= deadline:
                    raise TimeoutError("timed out waiting for lock on %s" % path)
                time.sleep(0.01)
            except BaseException:
                if fd is not None:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                raise
        try:
            yield
        finally:
            try:
                os.unlink(lock_path)
            except OSError:
                pass


def atomic_write_text(path, text):
    """Write text using a unique temporary file, fsync, and os.replace; clean up on error."""
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = "%s.tmp-%d-%d-%s" % (abs_path, os.getpid(), threading.get_ident(), uuid.uuid4().hex[:8])
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp, abs_path)
    except BaseException:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_write_json(path, data):
    atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def json_revision(document):
    """Hash a JSON document independently of whitespace and key order."""
    if document is None:
        return None
    blob = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(blob.encode("ascii")).hexdigest()


def append_jsonl(path, record):
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with locked_file(path):
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line)
            fh.flush()


def update_json_state(path, updater, default=None):
    """Atomically read, transform, and write a JSON state file under a lock."""
    with locked_file(path):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                current = json.load(fh)
        else:
            current = copy.deepcopy(default if default is not None else {})
        updated, result = updater(current)
        atomic_write_json(path, updated)
        return updated, result


def exit_core(order):
    ep = order.get("exit_plan") if isinstance(order.get("exit_plan"), dict) else None
    if not ep:
        return None
    core = {}
    for leg in ("stop_leg", "target_leg"):
        if isinstance(ep.get(leg), dict):
            core[leg] = {k: ep[leg][k] for k in KITE_FIELDS if ep[leg].get(k) is not None}
    if isinstance(ep.get("gtt"), dict):
        core["gtt"] = {k: ep["gtt"][k] for k in GTT_FIELDS if ep["gtt"].get(k) is not None}
    return core or None


def order_fingerprint(order):
    """Canonical SHA-256 prefix identifying an order and its exit legs."""
    core = {k: order[k] for k in KITE_FIELDS if k in order and order[k] is not None}
    ex = exit_core(order)
    if ex:
        core["exit_plan"] = ex
    blob = json.dumps(core, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def make_intent_id(date_str, sequence, fp):
    """Deterministic unique intent ID combining date, sequence, and fingerprint."""
    day = str(date_str or "")[:10] or "undated"
    return "%s-%03d-%s" % (day, int(sequence), str(fp))


def ensure_order_intent_ids(orders, date_str):
    out = []
    for idx, order in enumerate(orders, 1):
        if isinstance(order, dict):
            copy_o = dict(order)
            if not copy_o.get("intent_id"):
                copy_o["intent_id"] = make_intent_id(date_str, idx, order_fingerprint(copy_o))
            out.append(copy_o)
        else:
            out.append(order)
    return out


def has_intent_status(state, intent_id, status):
    if not intent_id or not isinstance(state, dict):
        return False
    return any(
        rec.get("intent_id") == intent_id and rec.get("status") == status
        for rec in state.get("orders", [])
        if isinstance(rec, dict)
    )


def has_fill_id(portfolio, fill_id):
    if not fill_id or not isinstance(portfolio, dict):
        return False
    return fill_id in (portfolio.get("applied_fills") or [])
