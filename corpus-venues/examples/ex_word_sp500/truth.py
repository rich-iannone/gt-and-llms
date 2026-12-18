# Model-drafted 2026-12-18; a harness example (corpus-venues/examples), not a study item.
"""The S&P 500's last five trading days of 2015: the reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/sp500.csv")
    .sort("date", descending=True)
    .head(5)
    .select("date", "open", "close", "volume")
)

gt_tbl = (
    GT(df)
    .tab_header(title="S&P 500, end of 2015")
    .fmt_date("date", date_style="day_m_year")
    .fmt_number(["open", "close"], decimals=2)
    .fmt_integer("volume")
)
