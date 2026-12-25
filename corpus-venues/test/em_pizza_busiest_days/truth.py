# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The ten days with the most pizzas sold, with their revenue. Each row of the data is one pizza
sold; the 10th day sold 190, the 11th 188: the reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/pizzaplace.csv", try_parse_dates=True)
    .group_by("date")
    .agg(pl.len().alias("sold"), pl.col("price").sum().alias("revenue"))
    .sort("sold", descending=True)
    .head(10)
)

gt_tbl = (
    GT(df)
    .cols_label(date="Date", sold="Pizzas sold", revenue="Revenue")
    .fmt_date("date", date_style="day_m_year")
    .fmt_currency("revenue", decimals=2)
)
