# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The S&P 500's ten largest close-to-close gains of 2009: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/sp500.csv", try_parse_dates=True)
    .sort("date")
    .with_columns((pl.col("close") / pl.col("close").shift(1) - 1).alias("gain"))
    .filter(pl.col("date").dt.year() == 2009)
    .sort("gain", descending=True)
    .head(10)
    .select("date", "close", "gain")
)

gt_tbl = (
    GT(df)
    .tab_header(title="Best days of 2009")
    .cols_label(date="Date", close="Close", gain="Gain")
    .fmt_date("date", date_style="day_m_year")
    .fmt_number("close", decimals=2)
    .fmt_percent("gain", decimals=2)
)
