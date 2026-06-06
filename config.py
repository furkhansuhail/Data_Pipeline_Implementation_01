"""Central configuration for the pipeline lab.

Every tunable lives here so you change behaviour in ONE place instead of
hunting through scripts. The phase scripts and the dashboard all import this.
"""
from pathlib import Path

# Project root = the folder this file sits in. Using this means the database
# is found no matter which directory you run the scripts from.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Where the SQLite store lives. Created automatically on first run.
DB_PATH = DATA_DIR / "pipeline.db"

# The asset we track through all three pipelines.
SYMBOL = "BTC-USD"

# --- Micro-batch (Phase 2): how often the loop wakes up, in seconds.
# This is your latency dial: smaller = fresher data, more overhead.
POLL_INTERVAL_SECONDS = 10

# --- Sources for later phases (placeholders you'll wire up as you go) ---
# Phase 1 (batch): a downloaded CSV of historical prices.
HISTORY_CSV = DATA_DIR / "prices_history.csv"
# Phase 2 (micro-batch): REST endpoint polled on the timer above.
REST_URL = f"https://api.coinbase.com/v2/prices/{SYMBOL}/spot"
# Phase 3 (streaming): live websocket feed.
WS_URL = "wss://ws-feed.exchange.coinbase.com"