# Model-drafted 2026-12-18; a harness example (corpus-venues/examples), not a study item.
"""The five most expensive cars: the reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/gtcars.csv")
    .sort("msrp", descending=True)
    .head(5)
    .select("mfr", "model", "year", "msrp")
)

gt_tbl = (
    GT(df)
    .cols_label(mfr="Maker", model="Model", year="Year", msrp="Price")
    .fmt_currency("msrp", decimals=0)
)
