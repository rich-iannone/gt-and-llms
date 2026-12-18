# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each shop's number of drinks, average rating and total votes: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/coffee_ratings.csv")
    .group_by("shop")
    .agg(
        pl.len().alias("drinks"),
        pl.col("rating").mean().alias("avg_rating"),
        pl.col("votes").sum().alias("votes"),
    )
    .sort("shop")
)

gt_tbl = (
    GT(df, rowname_col="shop")
    .cols_label(drinks="Drinks", avg_rating="Average rating", votes="Votes")
    .fmt_number("avg_rating", decimals=2)
    .fmt_integer("votes")
)
