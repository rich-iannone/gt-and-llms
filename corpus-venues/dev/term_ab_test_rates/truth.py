# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each A/B test variant's users, conversion rate and revenue per user: the reference cells, not a
style target."""

import polars as pl
from great_tables import GT

df = pl.read_csv("data/ab_test_results.csv").select(
    "variant",
    "users",
    (pl.col("conversions") / pl.col("users")).alias("conversion_rate"),
    (pl.col("revenue") / pl.col("users")).alias("revenue_per_user"),
)

gt_tbl = (
    GT(df, rowname_col="variant")
    .cols_label(
        users="Users", conversion_rate="Conversion rate", revenue_per_user="Revenue per user"
    )
    .fmt_integer("users")
    .fmt_percent("conversion_rate", decimals=2)
    .fmt_currency("revenue_per_user", decimals=2)
)
