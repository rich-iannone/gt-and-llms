# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each maker's number of models and lowest and highest price: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/gtcars.csv")
    .group_by("mfr")
    .agg(
        pl.len().alias("models"),
        pl.col("msrp").min().alias("lowest"),
        pl.col("msrp").max().alias("highest"),
    )
    .sort("mfr")
)

gt_tbl = (
    GT(df, rowname_col="mfr")
    .tab_header(title="Price range by maker")
    .cols_label(models="Models", lowest="Lowest price", highest="Highest price")
    .fmt_currency(["lowest", "highest"], decimals=0)
)
