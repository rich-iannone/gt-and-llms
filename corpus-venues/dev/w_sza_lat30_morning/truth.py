# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The solar zenith angle at 30°N at 08:00 and 10:00 true solar time, by month: the reference cells,
not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/sza.csv", schema_overrides={"tst": pl.String})
    .filter(pl.col("latitude") == 30, pl.col("tst").is_in(["0800", "1000"]))
    .pivot(on="tst", index="month", values="sza")
    .select("month", "0800", "1000")
)

gt_tbl = (
    GT(df, rowname_col="month")
    .tab_header(title="Morning sun at 30°N")
    .cols_label({"0800": "8:00", "1000": "10:00"})
    .fmt_number(["0800", "1000"], decimals=1)
)
