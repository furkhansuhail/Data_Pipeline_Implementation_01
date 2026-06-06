"""Shared processing step -- the 'process' box from the diagram.

This is the ONE function all three pipelines reuse. Each pipeline parses its
own source (CSV rows, a REST response, a websocket message) into a list of
"raw readings" -- plain dicts with keys: symbol, ts, price. This function then
does the actual cleaning that every pipeline needs:

  - drops rows whose price is missing, non-numeric, or non-positive
  - normalizes every timestamp to a consistent ISO-8601 UTC string
  - drops duplicate timestamps within the same chunk
  - rounds the price and tags each row with its `source`

It returns clean observation dicts ready for store.insert_observations().

Keeping this logic shared is the whole point of the project: the pipelines
differ only in how they FEED data in, not in how they process it.
"""
from datetime import date, datetime, timezone


def _normalize_ts(value):
    """Return value as an ISO-8601 string in UTC, accepting dates or datetimes.

    '2026-03-08'              -> '2026-03-08T00:00:00+00:00'
    '2026-03-08T12:30:00Z'    -> '2026-03-08T12:30:00+00:00'
    """
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            # Fall back to a plain date (e.g. '2026-03-08') at midnight.
            dt = datetime.combine(date.fromisoformat(text), datetime.min.time())
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def clean_readings(raw_readings, source):
    """Turn raw price readings into validated observation rows ready to store.

    raw_readings: list of dicts with keys symbol, ts, price.
    source:       which pipeline produced them ('batch', 'micro_batch', ...).
    """
    clean = []
    seen_ts = set()
    for r in raw_readings:
        # 1. price must be a positive number, or we drop the row.
        try:
            price = float(r.get("price"))
        except (TypeError, ValueError):
            continue
        if price <= 0:
            continue

        # 2. normalize the timestamp and drop duplicates within this chunk.
        ts = _normalize_ts(r["ts"])
        if ts in seen_ts:
            continue
        seen_ts.add(ts)

        clean.append({
            "source": source,
            "symbol": r.get("symbol", "UNKNOWN"),
            "ts": ts,
            "price": round(price, 2),
        })
    return clean