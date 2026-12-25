# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each endpoint's requests, errors and errors per 1,000 requests: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/api_latency.csv")
    .with_columns((pl.col("errors") / pl.col("requests") * 1000).alias("per_1000"))
    .sort("per_1000", descending=True)
    .select("endpoint", "method", "requests", "errors", "per_1000")
)

gt_tbl = (
    GT(df)
    .tab_header(title="API error rates")
    .cols_label(
        endpoint="Endpoint",
        method="Method",
        requests="Requests",
        errors="Errors",
        per_1000="Errors per 1,000 requests",
    )
    .fmt_integer(["requests", "errors"])
    .fmt_number("per_1000", decimals=2)
)
