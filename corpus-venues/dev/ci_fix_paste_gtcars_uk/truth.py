# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The pasted table as a GT table: its groups (bold rows), its units line (a source note) and its
footnote (on the horsepower label). The values are the data's, as the paste shows them: the
reference cells, not a style target."""

import polars as pl
from great_tables import GT, loc

df = (
    pl.read_csv("data/gtcars.csv")
    .filter(pl.col("ctry_origin") == "United Kingdom")
    .sort("mfr", "msrp")
    .select("mfr", "model", "hp", "msrp")
)

gt_tbl = (
    GT(df, rowname_col="model", groupname_col="mfr")
    .tab_stubhead("Model")
    .cols_label(hp="Horsepower", msrp="Price")
    .fmt_integer("hp")
    .fmt_currency("msrp", decimals=0)
    .tab_footnote("Peak horsepower.", locations=loc.column_labels("hp"))
    .tab_source_note("Prices are base MSRP, in US dollars.")
)
