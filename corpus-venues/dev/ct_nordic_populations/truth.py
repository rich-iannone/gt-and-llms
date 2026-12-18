# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The five Nordic countries' populations in 1960, 1990 and 2020: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

nordic = ["Denmark", "Finland", "Iceland", "Norway", "Sweden"]
df = (
    pl.read_csv("data/countrypops.csv")
    .filter(pl.col("country_name").is_in(nordic), pl.col("year").is_in([1960, 1990, 2020]))
    .with_columns(pl.col("year").cast(pl.String))
    .pivot(on="year", index="country_name", values="population")
    .sort("country_name")
)

gt_tbl = (
    GT(df, rowname_col="country_name")
    .fmt_integer(["1960", "1990", "2020"])
    .tab_source_note("Source: World Bank")
)
