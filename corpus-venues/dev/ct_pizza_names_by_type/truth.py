# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The number sold of each of the 32 pizzas, grouped by type. Each row of the data is one pizza
sold: the reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/pizzaplace.csv")
    .group_by("type", "name")
    .agg(pl.len().alias("sold"))
    .sort("type", "sold", descending=[False, True])
)

gt_tbl = (
    GT(df, rowname_col="name", groupname_col="type")
    .cols_label(sold="Pizzas sold")
    .fmt_integer("sold")
)
