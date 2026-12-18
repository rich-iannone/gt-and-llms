# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The 43 films of 2023 and 2024, grouped by year, with director and running time: the reference
cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/films.csv")
    .filter(pl.col("year") >= 2023)
    .sort("year", "title")
    .select("year", "title", "director", "run_time")
)

gt_tbl = GT(df, rowname_col="title", groupname_col="year").cols_label(
    director="Director", run_time="Running time"
)
