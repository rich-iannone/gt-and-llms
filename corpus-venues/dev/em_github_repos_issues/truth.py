# Model-drafted 2026-12-18 for the venue study (VENUE_EVALS_PLAN.md §3.3); Rich reviews it.
"""Each repository's language, stars and open and closed issues: the reference cells, not a style
target."""

import polars as pl
from great_tables import GT

df = (
    pl.read_csv("data/github_repos.csv")
    .sort("stars", descending=True)
    .select("repo", "language", "stars", "issues_open", "issues_closed")
)

gt_tbl = (
    GT(df, rowname_col="repo")
    .cols_label(
        language="Language", stars="Stars", issues_open="Open issues", issues_closed="Closed issues"
    )
    .fmt_integer(["stars", "issues_open", "issues_closed"])
)
