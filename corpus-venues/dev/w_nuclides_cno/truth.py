# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Every C, N and O isotope's mass number and mass excess (keV), grouped by element: the reference
cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/nuclides.csv", infer_schema_length=None)
    .filter(pl.col("element").is_in(["C", "N", "O"]))
    .with_columns((pl.col("z") + pl.col("n")).alias("mass_number"))
    .sort("z", "mass_number")
    .select("element", "mass_number", "mass_excess")
)

gt_tbl = (
    GT(df, groupname_col="element")
    .tab_header(title="Isotopes of C, N and O")
    .cols_label(mass_number="Mass number", mass_excess="Mass excess (keV)")
    .fmt_number("mass_excess", decimals=3)
)
