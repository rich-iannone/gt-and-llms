# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The number of isotopes, and of stable ones, for each element from H to Ne: the reference cells,
not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/nuclides.csv", infer_schema_length=None)
    .filter(pl.col("z") <= 10)
    .group_by("z", "element")
    .agg(pl.len().alias("isotopes"), pl.col("is_stable").sum().alias("stable"))
    .sort("z")
    .select("element", "isotopes", "stable")
)

gt_tbl = GT(df, rowname_col="element").cols_label(isotopes="Isotopes", stable="Stable")
