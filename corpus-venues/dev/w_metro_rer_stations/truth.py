# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The 26 stations with an RER connection (one, Rosny-Bois Perrier, has no passenger count): the
reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/metro.csv")
    .filter(pl.col("connect_rer").is_not_null())
    .sort("passengers", descending=True, nulls_last=True)
    .select("name", "lines", "connect_rer", "passengers")
)

gt_tbl = (
    GT(df, rowname_col="name")
    .tab_header(title="Metro and RER interchanges")
    .cols_label(lines="Metro lines", connect_rer="RER lines", passengers="Passengers")
    .fmt_integer("passengers")
    .sub_missing("passengers")
)
