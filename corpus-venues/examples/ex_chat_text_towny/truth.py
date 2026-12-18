# Model-drafted 2026-12-18; a harness example (corpus-venues/examples), not a study item.
"""The five most populous municipalities in 2021: the reference cells, not a style target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/towny.csv")
    .sort("population_2021", descending=True)
    .head(5)
    .select("name", "population_2021", "land_area_km2")
)

gt_tbl = (
    GT(df, rowname_col="name")
    .tab_header(title="Ontario's largest municipalities")
    .cols_label(population_2021="Population (2021)", land_area_km2="Land area (km²)")
    .fmt_integer("population_2021")
    .fmt_number("land_area_km2", decimals=1)
    .tab_source_note("Source: Statistics Canada")
)
