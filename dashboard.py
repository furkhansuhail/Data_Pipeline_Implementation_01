"""Phase 0 dashboard -- the shared 'display' end of every pipeline.

It reads from the SQLite store and never cares which pipeline filled it.
Write it once here; reuse it for all three phases.

Run it with:

    streamlit run dashboard.py
"""
import pandas as pd
import streamlit as st

import config
import store

st.set_page_config(page_title="Pipeline Lab", layout="wide")

# Make sure the tables exist even on a totally fresh checkout.
store.init_db()

st.title("Pipeline Lab")
st.caption(
    f"Tracking {config.SYMBOL} — data written by whichever pipeline is running."
)

# A simple manual refresh. (We'll make this auto-refresh in later phases once
# data is actually streaming in.)
if st.button("Refresh"):
    st.rerun()

rows = store.read_observations(limit=500, symbol=config.SYMBOL)

if not rows:
    st.info("No data yet. Run `python store.py` to seed a row, then hit Refresh.")
    st.stop()

# Shape the rows into a tidy time series.
df = pd.DataFrame(rows)
df["ts"] = pd.to_datetime(df["ts"])
df = df.sort_values("ts")

latest = df.iloc[-1]
st.metric(
    label=f"Latest {config.SYMBOL} price",
    value=f"${latest['price']:,.2f}",
)

st.subheader("Price over time")
st.line_chart(df.set_index("ts")[["price"]])

st.subheader("Recent observations")
st.dataframe(
    df.sort_values("ts", ascending=False)[
        ["ts", "source", "symbol", "price", "ingested_at"]
    ],
    use_container_width=True,
    hide_index=True,
)