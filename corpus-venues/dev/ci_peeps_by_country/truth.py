# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each country's number of people and their average height and weight: the reference cells, not a
style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/peeps.csv")
    .group_by("country")
    .agg(
        pl.len().alias("people"),
        pl.col("height_cm").mean().alias("avg_height"),
        pl.col("weight_kg").mean().alias("avg_weight"),
    )
    .sort("country")
)

gt_tbl = (
    GT(df, rowname_col="country")
    .cols_label(people="People", avg_height="Average height (cm)", avg_weight="Average weight (kg)")
    .fmt_number(["avg_height", "avg_weight"], decimals=1)
)
