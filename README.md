# Pipeline Lab

A tiny learning project that builds **batch**, **micro-batch**, and **streaming**
data pipelines — all on your laptop, all in plain Python, no clusters or cloud.

The core idea: all three pipelines share the same backbone
(ingest → process → store → display). Only the *front end* — how data feeds in —
changes between them. So they share `store.py`, `transform.py`, and the
dashboard, and differ only in their own script.

## File layout

```
pipeline-lab/
├── README.md            this file
├── requirements.txt     libraries to install
├── config.py            all settings in one place
│
├── store.py             shared: SQLite read/write + watermark helper
├── transform.py         shared: the processing function (added in Phase 1)
├── dashboard.py         Phase 0: Streamlit display
│
├── batch.py             Phase 1: read CSV → transform → store
├── micro_batch.py       Phase 2: timer loop → poll → transform → store
├── streaming.py         Phase 3: websocket → transform → store
│
└── data/
    ├── prices_history.csv   batch input (downloaded in Phase 1)
    └── pipeline.db          the SQLite store (created automatically)
```

Files marked "shared" are written once and reused by all three pipelines.
Phase scripts are added as you go.

## Setup (once)

```bash
cd pipeline-lab
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Phase 0 — prove the destination works

This phase builds the "store + display" half. We seed one fake row and make
sure it shows up on the dashboard.

```bash
# 1. Create the database and insert one seed row.
python store.py

# 2. Launch the dashboard (opens in your browser).
streamlit run dashboard.py
```

You should see: a price metric of **$65,000.00**, a price-over-time chart with
a single point, and a table with one row whose `source` is `seed`.

That's Phase 0 done — the store and dashboard now work and will be reused
unchanged by every pipeline that follows.

## Phase 1 — the batch pipeline

This is your first complete pipeline: read a whole file at rest, process it in
bulk, and load the result. It introduces two files:

- `transform.py` — the shared processing function (validate, normalize, dedup).
  All three pipelines reuse this.
- `batch.py` — the batch pipeline itself.

```bash
# 1. Create some input data (synthetic daily candles, offline).
python make_sample_data.py

# 2. Run the batch pipeline: read CSV -> clean -> load into the store.
python batch.py

# 3. Look at it in the dashboard.
streamlit run dashboard.py
```

You should see ~90 rows tagged `batch` and a 90-day price line on the chart.

Things worth noticing:

- `batch.py` runs once and exits — that "run and finish" is what makes it batch.
- It does a **full refresh**: re-running deletes its old rows first, so you
  never get duplicates. Run it twice and the total stays the same.
- It uses the day's **closing price** as that day's observation. Swap real data
  in by replacing `data/prices_history.csv` (same columns).

## Phase 2 — the micro-batch pipeline

A timer loop that polls a recent-candles endpoint, keeps only bars newer than
the last one it saw (the **watermark**), cleans them with the *same*
`transform.py`, and appends them. It runs forever instead of once.

```bash
python micro_batch.py --demo      # watch the loop with offline fake data
python micro_batch.py             # run it against live exchange data
python micro_batch.py --once      # a single poll, then exit
# Ctrl+C to stop the loop. Open dashboard.py in another terminal to watch rows arrive.
```

The thing to watch in the output: every poll fetches the same overlapping
bars, but most polls report "0 new (watermark held)" and only the genuinely
new bar gets added. That gap is the watermark preventing duplicates.

What makes this micro-batch and not batch:

- It **loops on a timer** (`POLL_INTERVAL_SECONDS` in `config.py`) instead of
  running once. That interval is your latency dial.
- Each cycle processes a small *chunk* of new data, not the whole history.
- The **watermark** (`get_watermark`/`set_watermark` in `store.py`) is the
  bookmark that makes "only what's new since last time" possible.

`--demo` fabricates data offline so you're never blocked; drop the flag to hit
the live endpoint (needs internet, and `requests` from requirements.txt).

## Next phase

- **Phase 3 — streaming:** add `streaming.py` — connect to a live websocket and
  process each event the instant it arrives, instead of polling on a timer.
