# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The number of municipalities, and their 2021 population, by type: the reference cells, not a
style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/towny.csv")
    .group_by("csd_type")
    .agg(pl.len().alias("municipalities"), pl.col("population_2021").sum().alias("population"))
    .sort("population", descending=True)
)

gt_tbl = (
    GT(df, rowname_col="csd_type")
    .cols_label(municipalities="Municipalities", population="Population (2021)")
    .fmt_integer(["municipalities", "population"])
)
