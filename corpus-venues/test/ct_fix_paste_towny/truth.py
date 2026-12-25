# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""The pasted table as a GT table: its groups (bold rows), its units line (a source note) and its
footnote (on the population label). The values are the data's, as the paste shows them: the
reference cells, not a style target."""

import polars as pl
from great_tables import GT, loc

divisions = ["Essex", "Middlesex", "Niagara", "Waterloo"]
df = (
    pl.read_csv("data/towny.csv")
    .filter(pl.col("census_div").is_in(divisions))
    .sort("population_2021", descending=True)
    .group_by("census_div", maintain_order=True)
    .head(3)
    .sort("census_div", maintain_order=True)
    .select("census_div", "name", "population_2021", "land_area_km2")
)

gt_tbl = (
    GT(df, rowname_col="name", groupname_col="census_div")
    .tab_stubhead("Municipality")
    .cols_label(population_2021="Population", land_area_km2="Land area")
    .fmt_integer("population_2021")
    .fmt_number("land_area_km2", decimals=2)
    .tab_footnote(
        "Population counts from the 2021 Census of Population.",
        locations=loc.column_labels("population_2021"),
    )
    .tab_source_note("Land area in km².")
)
