# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each weather condition's number of observations and average temperature: the reference cells, not
a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/gibraltar.csv")
    .group_by("condition")
    .agg(pl.len().alias("observations"), pl.col("temp").mean().alias("avg_temp"))
    .sort("observations", "condition", descending=[True, False])
)

gt_tbl = (
    GT(df, rowname_col="condition")
    .cols_label(observations="Observations", avg_temp="Average temperature (°C)")
    .fmt_number("avg_temp", decimals=1)
)
