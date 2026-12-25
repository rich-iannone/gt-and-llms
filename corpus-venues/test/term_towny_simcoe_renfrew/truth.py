# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Every municipality in Simcoe and Renfrew, with its 2021 population: the reference cells, not a
style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/towny.csv")
    .filter(pl.col("census_div").is_in(["Simcoe", "Renfrew"]))
    .sort("census_div", "population_2021", descending=[False, True])
    .select("census_div", "name", "population_2021")
)

gt_tbl = (
    GT(df, rowname_col="name", groupname_col="census_div")
    .cols_label(population_2021="Population (2021)")
    .fmt_integer("population_2021")
)
