"""Create a sample historical price CSV so the batch pipeline has input.

This makes synthetic-but-realistic daily candles OFFLINE, so you're never
blocked waiting on a data source. To use REAL data instead, just replace
data/prices_history.csv with a download from any exchange that has the same
columns: date, open, high, low, close, volume.

    python make_sample_data.py
"""
import csv
import random
from datetime import date, timedelta

import config

DAYS = 90
START_PRICE = 60000.0


def generate():
    random.seed(42)  # fixed seed => the same data every run, easy to reason about
    rows = []
    price = START_PRICE
    start = date.today() - timedelta(days=DAYS)
    for i in range(DAYS):
        day = start + timedelta(days=i)
        open_ = price
        close = round(open_ * (1 + random.uniform(-0.03, 0.03)), 2)
        high = round(max(open_, close) * (1 + random.uniform(0, 0.015)), 2)
        low = round(min(open_, close) * (1 - random.uniform(0, 0.015)), 2)
        volume = round(random.uniform(1000, 5000), 2)
        rows.append({
            "date": day.isoformat(),
            "open": round(open_, 2),
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        })
        price = close  # tomorrow opens where today closed
    return rows


def main():
    rows = generate()
    with open(config.HISTORY_CSV, "w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["date", "open", "high", "low", "close", "volume"]
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} daily candles to {config.HISTORY_CSV}")


if __name__ == "__main__":
    main()