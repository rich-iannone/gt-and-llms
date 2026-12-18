# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each location's number of roles and average total compensation: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/tech_salaries.csv")
    .group_by("location")
    .agg(pl.len().alias("roles"), pl.col("total_comp").mean().alias("avg_total_comp"))
    .sort("avg_total_comp", descending=True)
)

gt_tbl = (
    GT(df, rowname_col="location")
    .tab_header(title="Total compensation by location")
    .cols_label(roles="Roles", avg_total_comp="Average total compensation")
    .fmt_currency("avg_total_comp", decimals=0)
)
