# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""All 47 cars, grouped by country, with maker, model and price: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/gtcars.csv")
    .sort("ctry_origin", "mfr", "model")
    .select("ctry_origin", "mfr", "model", "msrp")
)

gt_tbl = (
    GT(df, groupname_col="ctry_origin")
    .cols_label(mfr="Maker", model="Model", msrp="Price")
    .fmt_currency("msrp", decimals=0)
)
