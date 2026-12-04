"""Market data provenance construction and validation (REQ-DATA-01)."""

REQUIRED_PROVENANCE_FIELDS = (
    "source",
    "exchange",
    "symbol",
    "instrument_token",
    "exchange_timestamp",
    "retrieval_timestamp",
    "timezone",
    "interval",
    "adjustment_status",
)


def make_provenance(
    *,
    source=None,
    exchange=None,
    symbol=None,
    instrument_token=None,
    exchange_timestamp=None,
    retrieval_timestamp=None,
    timezone="Asia/Kolkata",
    interval=None,
    adjustment_status="unadjusted",
):
    """Build a provenance record without silently filling missing source or timestamps."""
    return {
        "source": source,
        "exchange": exchange,
        "symbol": symbol,
        "instrument_token": instrument_token,
        "exchange_timestamp": exchange_timestamp,
        "retrieval_timestamp": retrieval_timestamp,
        "timezone": timezone,
        "interval": interval,
        "adjustment_status": adjustment_status,
    }


def validate_provenance(record, *, required_fields=REQUIRED_PROVENANCE_FIELDS, allow_null_token=False):
    """Return (ok, missing_fields). Missing or empty fields are reported, never silently defaulted."""
    if not isinstance(record, dict):
        return False, list(required_fields)
    missing = []
    for field in required_fields:
        val = record.get(field)
        if field == "instrument_token" and allow_null_token and field in record:
            continue
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
    return len(missing) == 0, missing
