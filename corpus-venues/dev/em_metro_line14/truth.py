# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The 13 stations on line 14, with their yearly passengers: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/metro.csv")
    .filter(pl.col("lines").str.split(", ").list.contains("14"))
    .sort("passengers", descending=True)
    .select("name", "passengers")
)

gt_tbl = GT(df, rowname_col="name").cols_label(passengers="Passengers").fmt_integer("passengers")
