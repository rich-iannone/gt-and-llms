# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The five highest-rated drinks (three at 4.9, two at 4.8; the sixth is 4.7): the reference cells,
not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/coffee_ratings.csv")
    .sort("rating", descending=True)
    .head(5)
    .select("shop", "drink", "price", "rating")
)

gt_tbl = (
    GT(df)
    .cols_label(shop="Shop", drink="Drink", price="Price", rating="Rating")
    .fmt_currency("price", decimals=2)
    .fmt_number("rating", decimals=1)
)
