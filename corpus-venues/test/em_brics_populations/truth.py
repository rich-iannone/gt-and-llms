# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The BRICS countries' populations in 2000, 2010 and 2020: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

brics = ["Brazil", "Russian Federation", "India", "China", "South Africa"]
df = (
    pl.read_csv("data/countrypops.csv")
    .filter(pl.col("country_name").is_in(brics), pl.col("year").is_in([2000, 2010, 2020]))
    .with_columns(pl.col("year").cast(pl.String))
    .pivot(on="year", index="country_name", values="population")
    .sort("country_name")
)

gt_tbl = GT(df, rowname_col="country_name").fmt_integer(["2000", "2010", "2020"])
