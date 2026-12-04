"""Explicit operational states and restart broker reconciliation (REQ-REC-01, REQ-REC-02)."""

OPERATIONAL_STATES = (
    "healthy",
    "feed_disconnected",
    "stale_data",
    "duplicate_signal",
    "process_restart",
    "partial_fill",
    "unconfirmed_order",
    "cancel_replace_race",
    "ledger_broker_mismatch",
)


def evaluate_operational_state(
    *,
    feed_connected=True,
    stale_data=False,
    duplicate_signal=False,
    restarted_unreconciled=False,
    partial_fill_pending=False,
    unconfirmed_order=False,
    cancel_replace_race=False,
    ledger_broker_mismatch=False,
):
    """Classify the runtime state explicitly; any non-healthy state blocks new entries while exits continue."""
    checks = [
        ("ledger_broker_mismatch", ledger_broker_mismatch, "local ledger disagrees with broker state"),
        ("feed_disconnected", not feed_connected, "market feed is disconnected"),
        ("stale_data", stale_data, "market data is stale"),
        ("unconfirmed_order", unconfirmed_order, "an order acknowledgement is still unconfirmed"),
        ("cancel_replace_race", cancel_replace_race, "a cancel/replace race is unresolved"),
        ("process_restart", restarted_unreconciled, "process restarted without completed reconciliation"),
        ("duplicate_signal", duplicate_signal, "duplicate signal detected and suppressed"),
        ("partial_fill", partial_fill_pending, "entry order has an open partial fill pending completion"),
    ]
    active = [(name, msg) for name, cond, msg in checks if cond]
    if not active:
        return {
            "state": "healthy",
            "active_states": [],
            "entries_allowed": True,
            "exits_allowed": True,
            "reasons": [],
        }
    return {
        "state": active[0][0],
        "active_states": [name for name, _ in active],
        "entries_allowed": False,
        "exits_allowed": True,
        "reasons": [msg for _, msg in active],
    }


def _norm_positions(items):
    out = {}
    for row in items or []:
        if not isinstance(row, dict):
            continue
        sym = str(row.get("symbol") or row.get("tradingsymbol") or "").upper()
        if not sym:
            continue
        exch = str(row.get("exchange") or "NSE").upper()
        prod = str(row.get("product") or "MIS").upper()
        qty = int(row.get("qty", row.get("quantity", row.get("shares", 0))) or 0)
        if qty == 0:
            continue
        out[(exch, sym, prod)] = qty
    return out


def _norm_open_orders(items):
    out = {}
    for row in items or []:
        if not isinstance(row, dict):
            continue
        status = str(row.get("status") or "OPEN").upper()
        if status in ("COMPLETE", "FILLED", "CANCELLED", "REJECTED"):
            continue
        sym = str(row.get("tradingsymbol") or row.get("symbol") or "").upper()
        if not sym:
            continue
        exch = str(row.get("exchange") or "NSE").upper()
        side = str(row.get("transaction_type") or row.get("side") or "").upper()
        otype = str(row.get("order_type") or "").upper()
        qty = int(row.get("remaining_qty", row.get("pending_quantity", row.get("quantity", row.get("qty", 0)))) or 0)
        key = (exch, sym, side, otype)
        out[key] = out.get(key, 0) + qty
    return out


def reconcile_broker_state(*, local_positions, broker_positions, local_orders=(), broker_orders=()):
    """Compare local live lane positions and orders with read-only broker snapshot (REQ-REC-02)."""
    mismatches = []
    lpos = _norm_positions(local_positions)
    bpos = _norm_positions(broker_positions)
    for key in sorted(set(lpos) | set(bpos)):
        lq = lpos.get(key, 0)
        bq = bpos.get(key, 0)
        if lq != bq:
            mismatches.append(
                "position mismatch for %s:%s (%s): local=%d, broker=%d"
                % (key[0], key[1], key[2], lq, bq)
            )

    lord = _norm_open_orders(local_orders)
    bord = _norm_open_orders(broker_orders)
    for key in sorted(set(lord) | set(bord)):
        lq = lord.get(key, 0)
        bq = bord.get(key, 0)
        if lq != bq:
            mismatches.append(
                "open order mismatch for %s:%s %s %s: local=%d, broker=%d"
                % (key[0], key[1], key[2], key[3], lq, bq)
            )

    return {
        "match": not mismatches,
        "mismatches": mismatches,
        "entries_allowed": not mismatches,
        "exits_allowed": True,
        "operational_state": evaluate_operational_state(ledger_broker_mismatch=bool(mismatches)),
    }
