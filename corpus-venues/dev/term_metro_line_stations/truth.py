# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The number of stations on each of the 16 Metro lines (3bis and 7bis included): the reference
cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/metro.csv")
    .with_columns(pl.col("lines").str.split(", "))
    .explode("lines")
    .group_by("lines")
    .agg(pl.len().alias("stations"))
    .sort("lines")
)

gt_tbl = GT(df, rowname_col="lines").cols_label(stations="Stations")
