# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Four particles' mass energy equivalents in MeV, with their uncertainties: the reference cells,
not a style target."""

import polars as pl
from great_tables import GT

particles = ["electron", "muon", "proton", "neutron"]
df = (
    pl.read_csv("data/constants.csv")
    .filter(pl.col("name").is_in([f"{p} mass energy equivalent in MeV" for p in particles]))
    .with_columns(pl.col("name").str.replace(" mass energy equivalent in MeV", ""))
    .sort("value")
    .select("name", "value", "uncert")
)

gt_tbl = (
    GT(df, rowname_col="name")
    .cols_label(value="Mass energy equivalent (MeV)", uncert="Uncertainty")
    .fmt_scientific("uncert", decimals=1)
)
