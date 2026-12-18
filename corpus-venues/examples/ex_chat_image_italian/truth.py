# Model-drafted 2026-12-18; a harness example (corpus-venues/examples), not a study item.
"""The Italian cars by maker: the reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/gtcars.csv")
    .filter(pl.col("ctry_origin") == "Italy")
    .sort("mfr", "msrp")
    .select("mfr", "model", "hp", "msrp")
)

gt_tbl = (
    GT(df, rowname_col="model", groupname_col="mfr")
    .tab_header(title="Italian cars")
    .cols_label(hp="Horsepower", msrp="Price")
    .fmt_integer("hp")
    .fmt_currency("msrp", decimals=0)
)
