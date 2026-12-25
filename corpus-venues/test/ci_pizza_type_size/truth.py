# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Pizzas sold by type (rows) and size (S, M, L columns). Each row of the data is one pizza sold:
the reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/pizzaplace.csv")
    .filter(pl.col("size").is_in(["S", "M", "L"]))
    .group_by("type", "size")
    .agg(pl.len().alias("sold"))
    .pivot(on="size", index="type", values="sold")
    .sort("type")
    .select("type", "S", "M", "L")
)

gt_tbl = (
    GT(df, rowname_col="type")
    .cols_label(S="Small", M="Medium", L="Large")
    .fmt_integer(["S", "M", "L"])
)
