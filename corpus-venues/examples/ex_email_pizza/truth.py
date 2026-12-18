# Model-drafted 2026-12-18; a harness example (corpus-venues/examples), not a study item.
"""Pizzas sold and revenue by type: the reference cells, not a style target. Each row of the
data is one pizza sold."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/pizzaplace.csv")
    .group_by("type")
    .agg(pl.len().alias("sold"), pl.col("price").sum().alias("revenue"))
    .sort("type")
)

gt_tbl = (
    GT(df, rowname_col="type")
    .cols_label(sold="Pizzas sold", revenue="Revenue")
    .fmt_integer("sold")
    .fmt_currency("revenue", decimals=2)
)
