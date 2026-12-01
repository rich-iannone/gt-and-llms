---
name: great-tables
description: Build publication-quality display tables in Python with Great Tables (GT). Use when asked to make, format, style or save a table from a Polars or Pandas DataFrame.
---

# Great Tables

A display table is for a reader, not a dataframe dump. Do what the request asks first; the
advice below fills the gaps it leaves. Don't add columns, rows, colors or notes it didn't ask
for unless they make the requested table easier to read.

## Workflow

1. Read the request and look at the data (`df.head()`, dtypes, nulls).
2. Prepare the data in Polars or Pandas: filter, aggregate, sort, rank, compute, and put the
   columns in display order. GT displays; it doesn't reshape. Check every number the table will
   claim (what is a count counting? does a total add up?).
3. Build the GT in one chain, save, then look at the render and fix what you see.

For more, read these files when you need them (with `print(open(path).read())`):

- `skill/references/api.md`: every GT method by task, with its arguments.
- `skill/references/examples.md`: complete scripts for common kinds of table (ranking, grouped
  summary with totals, values by year, measurements with uncertainties, flagged rows, dates
  and missing values).

```python
import polars as pl
from great_tables import GT, loc, style, md, html, vals

gt_tbl = (
    GT(df, rowname_col="name", groupname_col="region")
    .tab_header(title="Population of the largest towns", subtitle="Ontario, 1996 to 2021")
    .tab_stubhead(label="Town")
    .tab_spanner(label="Population", columns=["pop_1996", "pop_2021"])
    .cols_label(pop_1996="1996", pop_2021="2021", growth="Change", density="Density ({{km^-2}})")
    .fmt_integer(columns=["pop_1996", "pop_2021"])
    .fmt_percent(columns="growth", decimals=1, force_sign=True)
    .fmt_number(columns="density", decimals=1)
    .sub_missing(missing_text="—")
    .tab_source_note("Source: Statistics Canada census")
)
gt_tbl.gtsave("table.png")
```

## What a good table has

- **A title** (and a subtitle for scope: place, period, units, filter). Short; no orphans.
- **A stub** when rows have names: `rowname_col=`. Give it a header with
  `tab_stubhead(label=...)` that names what the rows are. Use `groupname_col=` for a natural
  grouping instead of a repeated column.
- **Human labels** for every column via `cols_label()`: no `snake_case`, no raw codes. Put
  units in the label, not in every cell; GT's units notation works in labels: `"{{m s^-1}}"`,
  `"{{kg m^-3}}"`, `"{{µmol L^-1}}"`. Expand raw codes in the data (`"M"` → `"Manual"`) or
  explain them in a source note.
- **Spanners** (`tab_spanner(label=..., columns=...)`) over columns that share a label, so the
  column labels underneath can be short (`"1996"`, `"2021"` under `"Population"`).
- **Formatting** on every numeric, date and missing value:
  - `fmt_number(decimals=)`, `fmt_integer()`, `fmt_currency(currency="USD")`,
    `fmt_percent()`, `fmt_scientific()`, `fmt_date(date_style=)`, `fmt_datetime()`.
  - Decimals fit the measurement: enough that values differ, no false precision. A value with
    an uncertainty takes the uncertainty's decimals.
  - Don't let compact formats erase differences (`compact=True` turning 1.4B and 1.6B into
    "1B" and "2B").
  - Years and IDs aren't quantities: leave them unformatted or use
    `fmt_integer(use_seps=False)`. Don't blanket-format with `cs.numeric()` if it would catch
    them.
  - Missing values print as `None` unless you call `sub_missing()` (em dash by default).
- **Footnotes and source notes**: `tab_footnote(footnote, locations=loc.body(...))` for a
  remark about particular cells or stub labels, `tab_source_note(...)` for the source and
  definitions. Notes must agree with the values shown; don't state a finding you haven't
  checked.
- **Chemistry**: `fmt_chem()` subscripts formula columns (`"NO3"`, `"2 NO2 -> N2O4"`); in a
  column label use `"{{%NO2%}}"`; in a title use `html("NO<sub>3</sub>")`. `fmt_units()`
  renders units text in cells (`"m s^-1"`).

## Layout

- Numbers are right-aligned (GT does it); don't center them with `cols_align()`. Center only
  short categorical values or ranges.
- Keep the table compact: no line breaks in the stub or column labels, no wide empty columns.
  Shorten long labels (abbreviate, move detail to a footnote). A rank or `#` column should be
  narrow: `cols_width({"rank": "40px"})`. Use `cols_width()` (px) to even out the space
  between value columns when the render shows gaps; don't set `table_width="100%"`.
- Highlight sparingly. `data_color(columns=, palette=["white", "#2E7D32"], domain=[lo, hi])`
  for a measure the reader compares across rows; `tab_style(style.text(weight="bold"),
  loc.body(columns="x", rows=pl.col("x") > 10))` to flag rows the request singles out, and
  say what the highlight means in a note. A default look (or `opt_stylize()`) beats heavy
  custom theming.

## API notes for this version

- `fmt_*`, `cols_label`, `data_color`, `tab_spanner` and `loc.*` all take the **original**
  column names, also after relabeling. Methods are on the GT, not on lists:
  `gt_tbl.fmt_number(columns=["a", "b"])`.
- `rows=` takes a list of row indices, a list of stub labels, a Polars expression
  (`pl.col("p99") > 1000`), or a function of the frame that returns a boolean Series
  (Pandas: `lambda d: d["x"] > 1`, not a list).
- `loc.spanner_labels(ids=["Population"])` needs a **list** of spanner ids. There is no
  `row_labels` location; the stub is `loc.stub()`, row group headings `loc.row_groups()`.
- `tab_spanner(label=..., columns=...)` can't span the stub or the group column (they're left
  out silently), and `cols_move(after=)` can't name them. Their place is set by
  `GT(rowname_col=, groupname_col=)`. If a column must sit under a spanner, keep it as an
  ordinary column.
- `cols_merge(columns=["value", "unc"], pattern="{0} ± {1}")`: placeholders are **0-based**
  over `columns`. Format the columns first; the merge uses the formatted text. For the common
  cases there are `cols_merge_uncert("value", "unc")` (±, drops it when missing),
  `cols_merge_range("lo", "hi")` (en dash) and `cols_merge_n_pct("n", "pct")`.
- `summary_rows(fns=...)` and `grand_summary_rows(fns=...)` take no `columns=`; choose columns
  inside `fns=`. With Polars data, `fns` values are expressions
  (`{"Total": pl.col("sales").sum()}`); with Pandas, functions returning a Series by column
  (`lambda d: d[["sales"]].sum()`). `fmt=` takes a `vals` formatter (`fmt=vals.fmt_integer`),
  not a GT method. Pass `missing_text="—"`; the default is `---`.
- `fmt_percent()` multiplies by 100; for values already in percent use
  `scale_values=False`.
- `fmt_icon()` takes the icon name from the cell's text (`height=`, `fill_color=`); there is no
  mapping argument, so map values to icon names in the data first.
- `gtsave("table.png")` has no driver option; call it on the GT (`gt_tbl.gtsave(...)`).
- Only import from `great_tables` (`GT`, `loc`, `style`, `md`, `html`, `vals`), never from its
  private `_modules`.

## Before you reply

Look at the render and check: title; stub header; every label human; units shown once; every
number formatted, missing values dashed; numbers right-aligned; no wrapped labels or wide empty
columns; highlights explained; every part of the request present.
