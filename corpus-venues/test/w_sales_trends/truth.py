# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each region's sales this quarter and year-on-year growth: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/sales_trends.csv")
    .sort("yoy_growth", descending=True)
    .select("region", "current_quarter", "yoy_growth")
)

gt_tbl = (
    GT(df, rowname_col="region")
    .tab_header(title="Regional sales")
    .cols_label(current_quarter="Sales this quarter", yoy_growth="Growth on a year earlier")
    .fmt_currency("current_quarter", decimals=0)
    .fmt_percent("yoy_growth", decimals=1)
)
