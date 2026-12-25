# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The number of cars and average price by body style, grouped by country: the reference cells, not
a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/gtcars.csv")
    .group_by("ctry_origin", "bdy_style")
    .agg(pl.len().alias("cars"), pl.col("msrp").mean().alias("avg_price"))
    .sort("ctry_origin", "bdy_style")
)

gt_tbl = (
    GT(df, rowname_col="bdy_style", groupname_col="ctry_origin")
    .cols_label(cars="Cars", avg_price="Average price")
    .fmt_currency("avg_price", decimals=0)
)
