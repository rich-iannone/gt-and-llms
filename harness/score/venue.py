"""The venue checks (VENUE_EVALS_PLAN.md §3.2): did the table reach the person in a form their
venue shows (the form check), with the right cells (the content check)?

Every table the person gets, whatever it came as (text in the reply, a Markdown table, a Word
table, HTML), is read into a `Grid`: rows of cells, each row as wide as the table, a merged
cell's text in its first column and "" in the rest. A row with only its first cell filled is a
group row (a row-group heading, or a title or note inside the table), and its text becomes the
group of the rows below it.

The content check is L2's (score/data.py): each of the truth's visible columns (the stub and
row groups included) must match a candidate column holding the same values, as `values_match`
compares them (reading past a degree sign after a number). The candidate's columns are the
grid's, plus the group column. Which rows are the header isn't always marked, so the check
drops 0–3 leading rows (or the rows the table marks as its header) and 0–3 trailing rows (a
total, a note), and keeps the best score. A text table that can be read more than one way,
and a Word or HTML table with superscripts (a footnote mark, "¹12"), give a grid for each
reading, and the best is kept. The image venue's content check is the spot check instead:
Opus 5 reads the item's chosen cells off the image, and its answers are matched against the
item's (a number also with a unit after it, "624 hp").

An item's checks.py can set:

    REQUIRED_TEXT = ["Fuel economy", "Source: EPA"]   # parts the request asks for, as text
    SPOT = [("The MSRP of the Ford GT", 447000), ...]  # the image venue's questions
    DATA_COLUMNS = ["mfr", "msrp"]                     # only these truth columns (L2's)

A fix-a-pasted-table item's truth is the paste as a GT table. In the text chat its content
check also needs every number in the paste to come through unchanged (`values_kept`); in the
image venue, its spot questions ask for the paste's cells and its row count.
"""

import base64
import html as html_lib
import json
import re
import zipfile
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser
from itertools import pairwise
from pathlib import Path
from typing import Any

import multimark
import numpy as np
from PIL import Image

from harness.score.intent import Column, Table, fold, parse_number, values_match

# ---- Grids -----------------------------------------------------------------------------


@dataclass
class Grid:
    """A table as rows of cells, every row `width` wide."""

    rows: list[list[str]]
    # Leading rows the table marks as its header (a pipe table's first row, the rows above a
    # box table's first rule, <thead>), if it marks them
    header_rows: int | None = None
    kind: str = ""

    @property
    def width(self) -> int:
        return max((len(r) for r in self.rows), default=0)

    def text(self) -> str:
        return "\n".join(" ".join(c for c in row if c) for row in self.rows)


def _pad(rows: list[list[str]]) -> list[list[str]]:
    width = max((len(r) for r in rows), default=0)
    return [[c.strip() for c in r] + [""] * (width - len(r)) for r in rows]


def _is_group_row(row: Sequence[str]) -> bool:
    return len(row) > 1 and bool(row[0]) and not any(row[1:])


def columns(grid: Grid, skip_head: int = 0, skip_tail: int = 0) -> list[Column]:
    """The grid's body as columns, after dropping `skip_head` and `skip_tail` rows: one per
    grid column, plus `group`, the label of the group row above each row (if there are any)."""
    end = len(grid.rows) - skip_tail
    body, groups, label = [], [], ""
    for row in grid.rows[skip_head:end]:
        if _is_group_row(row):
            label = row[0]
            continue
        body.append(row)
        groups.append(label)
    cols = [
        Column(var=f"col{j}", raw=[r[j] for r in body], text=[r[j] for r in body])
        for j in range(grid.width)
    ]
    if any(groups):
        cols.append(Column(var="group", kind="row_group", raw=groups, text=groups))
    return cols


# ---- Text tables -----------------------------------------------------------------------

_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07")
# Column bars: box drawing (light, heavy, double, and the dashed ones Polars prints between
# columns) and ASCII
_VBARS = "│┃║┆┇┊┋╎╏|"
# A rule is box-drawing characters, `+-=:|` and spaces, with a horizontal line in it (a row of
# empty cells has none)
_RULE = re.compile(r"^\s*[─-╿+|:\-=\s]+$")
_HLINE = re.compile(r"[─━═┄┅┈┉╌╍\-=]")
_CONTENT = re.compile(rf"^\s*[{_VBARS}].*[{_VBARS}]\s*$")


def strip_ansi(text: str) -> str:
    return _ANSI.sub("", text)


def _is_rule(line: str) -> bool:
    return bool(_RULE.match(line)) and bool(_HLINE.search(line))


def _bar_positions(line: str) -> list[int]:
    return [i for i, ch in enumerate(line) if ch in _VBARS]


def _box_grid(lines: list[str]) -> Grid | None:
    """A box-drawing or ASCII table (its rules and rows) as a grid. Cells merged across columns
    are placed by where their bars are, against the rows that have every column's bars."""
    content = [(i, ln) for i, ln in enumerate(lines) if not _is_rule(ln)]
    if not content:
        return None
    full = max((_bar_positions(ln) for _, ln in content), key=len)
    if len(full) < 2:
        return None
    rows = []
    for _, ln in content:
        bars = _bar_positions(ln)
        row = [""] * (len(full) - 1)
        for left, right in pairwise(bars):
            # The column whose left bar is nearest this cell's
            j = min(range(len(full) - 1), key=lambda k: abs(full[k] - left))
            row[j] = ln[left + 1 : right].strip()
        rows.append(row)
    # The header: the rows above the first rule below a row (a `=` rule, if there is one)
    first_row = content[0][0]
    rules = [i for i, ln in enumerate(lines) if _is_rule(ln) and i > first_row]
    eq_rules = [i for i in rules if "=" in lines[i] or "═" in lines[i]]
    header = None
    if eq_rules or rules:
        cut = (eq_rules or rules)[0]
        header = sum(1 for i, _ in content if i < cut)
    return Grid(rows, header, "box")


def box_tables(text: str) -> list[Grid]:
    """Box-drawing and ASCII tables in text: runs of rule and row lines, with a rule."""
    out, run = [], []
    for line in [*strip_ansi(text).splitlines(), ""]:
        if _is_rule(line) or _CONTENT.match(line):
            run.append(line)
            continue
        has_rule = any(_is_rule(ln) for ln in run)
        if has_rule and (g := _box_grid(run)) and g.rows:
            out.append(g)
        run = []
    return out


def _heading_before(lines: list[str], start: int) -> str:
    """The text of the non-blank line above a table (1-based `start`), without its markup."""
    for ln in reversed(lines[: start - 1]):
        if ln.strip():
            return multimark.markdown_to_plaintext(ln).strip().rstrip(":")
    return ""


def markdown_tables(text: str) -> list[Grid]:
    """The Markdown tables in text, via multimark, as a renderer finds them. Tables with the
    same header in a row (a table split by group, as `as_markdown(group_style="heading")`
    writes it) are also given joined, with the line above each as its group row."""
    tables = multimark.extract_tables(strip_ansi(text))
    grids = [Grid(_pad([list(t.header), *map(list, t.rows)]), 1, "markdown") for t in tables]
    lines = strip_ansi(text).splitlines()
    i = 0
    while i < len(tables):
        j = i
        while j + 1 < len(tables) and tables[j + 1].header == tables[i].header:
            j += 1
        if j > i:
            rows = [list(tables[i].header)]
            for t in tables[i : j + 1]:
                rows.append([_heading_before(lines, t.start_line)])
                rows.extend(map(list, t.rows))
            grids.append(Grid(_pad(rows), 1, "markdown-joined"))
        i = j + 1
    return grids


_FENCE = re.compile(r"^\s*(```|~~~)")


def _aligned_grids(lines: list[str]) -> list[Grid]:
    """Lines whose cells line up in columns, with no rules or bars (as Pandas prints a frame),
    as grids. The columns are split where every line has a space; up to two lines above them
    (a title, a wide label) can be left out of that and kept whole, in the first column. Each
    way of doing so gives a grid, the one with the most columns first: leaving out lines can
    also split a cell of words ("Four Barrel") whose space the lines left out had filled."""
    grids = []
    for lead in range(min(3, len(lines) - 1)):
        body = lines[lead:]
        width = max(map(len, body))
        filled = [any(i < len(ln) and ln[i] != " " for ln in body) for i in range(width)]
        spans, start = [], None
        for i, f in enumerate([*filled, False]):
            if f and start is None:
                start = i
            elif not f and start is not None:
                spans.append((start, i))
                start = None
        gaps = [b[0] - a[1] for a, b in pairwise(spans)]
        # Two columns at least, two spaces between some of them, and most lines in two or more
        rows = [[ln[a:b].strip() for a, b in spans] for ln in body]
        if (
            len(spans) < 2
            or max(gaps) < 2
            or sum(sum(map(bool, r)) > 1 for r in rows) * 2 < len(rows)
        ):
            continue
        grids.append(Grid(_pad([[ln.strip()] for ln in lines[:lead]] + rows), None, "aligned"))
    # Stable, so of two with as many columns the one with fewer lines left out comes first
    return sorted(grids, key=lambda g: -g.width)


def aligned_tables(text: str) -> list[Grid]:
    """Tables of aligned columns in text (in a code fence or not): runs of two or more
    non-blank lines with no bars and no rules."""
    out, run = [], []
    for line in [*strip_ansi(text).expandtabs().splitlines(), ""]:
        plain = line.strip() and not _FENCE.match(line) and not _is_rule(line)
        if plain and not any(ch in _VBARS for ch in line):
            run.append(line.rstrip())
            continue
        if len(run) >= 2:
            out.extend(_aligned_grids(run))
        run = []
    return out


def text_tables(text: str) -> list[Grid]:
    return box_tables(text) + markdown_tables(text) + aligned_tables(text)


# ---- HTML and Word tables --------------------------------------------------------------


def _int_attr(attrs: dict[str, str | None], name: str) -> int:
    try:
        return max(1, int(attrs.get(name) or 1))
    except ValueError:
        return 1


class _HTMLTables(HTMLParser):
    """Each <table> as a grid. A colspan cell's text goes in its first column; a rowspan
    cell's text is repeated in the rows it covers (as python-docx gives a vertical merge).
    `drop_sup` leaves out the text of <sup> elements."""

    def __init__(self, drop_sup: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.grids: list[Grid] = []
        self._stack: list[dict] = []
        self._cell: list[str] | None = None
        self._span = 1
        self._rowspan = 1
        self._skip = 0  # inside <style> or <script> (or <sup>, with drop_sup)
        self._drop_sup = drop_sup
        self._kind = "html-unmarked" if drop_sup else "html"

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag in ("style", "script") or (tag == "sup" and self._drop_sup):
            self._skip += 1
        elif tag == "table":
            self._stack.append({"rows": [], "section": None, "head": 0, "foot": [], "carry": {}})
        elif not self._stack:
            return
        elif tag in ("thead", "tbody", "tfoot"):
            self._stack[-1]["section"] = tag
        elif tag == "tr":
            self._stack[-1]["rows"].append([])
        elif tag in ("td", "th"):
            self._cell = []
            self._span = _int_attr(a, "colspan")
            self._rowspan = _int_attr(a, "rowspan")
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def _fill_carried(self, t: dict, row: list[str]) -> None:
        # Cells a rowspan above covers, at this point in the row
        while (j := len(row)) in t["carry"]:
            text, left = t["carry"][j]
            row.append(text)
            if left > 1:
                t["carry"][j] = (text, left - 1)
            else:
                del t["carry"][j]

    def handle_endtag(self, tag: str) -> None:
        if tag in ("style", "script") or (tag == "sup" and self._drop_sup):
            self._skip = max(0, self._skip - 1)
        elif not self._stack:
            return
        elif tag in ("td", "th") and self._cell is not None:
            t = self._stack[-1]
            if not t["rows"]:
                t["rows"].append([])
            row = t["rows"][-1]
            self._fill_carried(t, row)
            text = " ".join("".join(self._cell).split())
            cells = [text] + [""] * (self._span - 1)
            if self._rowspan > 1:
                for k, c in enumerate(cells):
                    t["carry"][len(row) + k] = (c, self._rowspan - 1)
            row.extend(cells)
            self._cell = None
        elif tag == "tr":
            t = self._stack[-1]
            if t["rows"]:
                self._fill_carried(t, t["rows"][-1])
            if t["section"] == "thead":
                t["head"] += 1
            elif t["section"] == "tfoot" and t["rows"]:
                t["foot"].append(t["rows"].pop())
        elif tag == "table":
            t = self._stack.pop()
            rows = [r for r in t["rows"] if r]
            if rows:
                self.grids.append(Grid(_pad(rows), t["head"] or None, self._kind))

    def handle_data(self, data: str) -> None:
        if self._cell is not None and not self._skip:
            self._cell.append(data)


def _parse_html(html: str, drop_sup: bool = False) -> list[Grid]:
    p = _HTMLTables(drop_sup)
    p.feed(html)
    p.close()
    return p.grids


def html_tables(html: str) -> list[Grid]:
    """The <table>s in HTML, without their <tfoot> rows (a table's notes). A table with <sup>
    in its cells (footnote marks, but also exponents) is also given without them, after."""
    grids = _parse_html(html)
    if re.search(r"(?i)<sup\b", html):
        bare = _parse_html(html, drop_sup=True)
        grids += [b for g, b in zip(grids, bare, strict=False) if b.rows != g.rows]
    return grids


def html_text(html: str) -> str:
    s = re.sub(r"(?is)<(style|script)\b.*?</\1>", " ", html)
    s = re.sub(r"<[^>]+>", " ", s)
    return " ".join(html_lib.unescape(s).split())


def _unmarked(cell: Any) -> str:
    """A Word cell's text without its superscript runs."""
    return " ".join(
        "".join(r.text for r in p.runs if not r.font.superscript) for p in cell.paragraphs
    )


def docx_tables(path: Path) -> list[Grid]:
    """The native tables (w:tbl) in a Word file, via python-docx. A cell merged across columns
    is repeated by python-docx; it's kept once, in its first column. A table with superscript
    runs in its cells (footnote marks, but also exponents) is also given without them, after."""
    import docx

    out, unmarked = [], []
    for table in docx.Document(str(path)).tables:
        rows, bare = [], []
        for row in table.rows:
            cells, bare_cells, seen = [], [], set()
            for cell in row.cells:
                key = id(cell._tc)
                first = key not in seen
                cells.append(" ".join(cell.text.split()) if first else "")
                has_sup = first and cell._tc.xpath(".//w:vertAlign[@w:val='superscript']")
                bare_cells.append(" ".join(_unmarked(cell).split()) if has_sup else cells[-1])
                seen.add(key)
            rows.append(cells)
            bare.append(bare_cells)
        if rows:
            header = sum(
                1
                for r in table.rows
                if r._tr.trPr is not None and r._tr.trPr.xpath("./w:tblHeader")
            )
            out.append(Grid(_pad(rows), header or None, "docx"))
            if bare != rows:
                unmarked.append(Grid(_pad(bare), header or None, "docx-unmarked"))
    return out + unmarked


def docx_text(path: Path) -> str:
    """Every piece of text in a Word file: its paragraphs, tables, headers and footers."""
    with zipfile.ZipFile(path) as z:
        parts = [
            n for n in z.namelist() if re.match(r"word/(document|header\d*|footer\d*)\.xml$", n)
        ]
        xml = " ".join(z.read(n).decode("utf-8", "replace") for n in parts)
    return " ".join(
        html_lib.unescape(" ".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", xml))).split()
    )


# ---- Content ---------------------------------------------------------------------------

# A degree sign after a number in a cell ("78.3°", "21 °C"), which parse_number doesn't read
_DEGREES = re.compile(r"(?<=\d)\s*°\s*[CF]?$")


def _matches(cand: Column, exp: Column) -> bool:
    """values_match, or values_match once a degree sign is taken off the cells' numbers."""
    if values_match(cand, exp):
        return True
    text = [_DEGREES.sub("", t) for t in cand.text]
    return text != cand.text and values_match(replace(cand, text=text, raw=text), exp)


def content_check(
    grids: Iterable[Grid], truth: Table, data_columns: Sequence[str] | None = None
) -> dict:
    """L2 against the best of the grids: {"score", "matched", "unmatched", "grid", "skip"}.
    `score` is None if there's no grid."""
    if data_columns:
        wanted = [truth.col(name) for name in data_columns]
        lost = [c.var for c in wanted if not c.found]
        if lost:
            raise ValueError(f"DATA_COLUMNS not in the truth: {', '.join(lost)}")
    else:
        wanted = truth.visible()
    best: dict[str, Any] = {"score": None, "matched": {}, "unmatched": [c.var for c in wanted]}
    for gi, grid in enumerate(grids):
        heads = sorted({*range(min(4, len(grid.rows))), grid.header_rows or 0})
        for head in heads:
            for tail in range(min(4, len(grid.rows) - head)):
                cand = columns(grid, head, tail)
                if not cand or len(cand[0].raw) != truth.n_rows:
                    continue
                free, matched = list(cand), {}
                for t in wanted:
                    hit = next((c for c in free if _matches(c, t)), None)
                    if hit is not None:
                        matched[t.var] = hit.var
                        free.remove(hit)
                score = len(matched) / len(wanted) if wanted else None
                if best["score"] is None or (score or 0) > best["score"]:
                    best = {
                        "score": score,
                        "matched": matched,
                        "unmatched": [t.var for t in wanted if t.var not in matched],
                        "grid": gi,
                        "skip": [head, tail],
                    }
        if best["score"] is None:
            best["score"] = 0.0
    return best


# A number in a cell, with its sign, currency, separators and % (not one inside a word, as
# the 2 of "Q2" or "H2O")
_NUMBER = re.compile(r"(?<![\w.,])\(?[-−]?[$€£]?\d[\d,]*(?:\.\d+)?%?\)?")


def _numbers(grid: Grid) -> list[tuple[float, float, str]]:
    """The numbers in the grid's body (below the rows it marks as its header), as
    (value, rounding, text): "1,234.50" and "1234.50" are the same number, "1,234.5" isn't."""
    out = []
    for row in grid.rows[grid.header_rows or 0 :]:
        for cell in row:
            for tok in _NUMBER.findall(cell):
                if parsed := parse_number(tok):
                    out.append((round(parsed[0], 9), parsed[1], tok))
    return out


def values_kept(grid: Grid | None, paste: str) -> dict:
    """The fix-a-pasted-table check (§3.2): every number in the pasted Markdown table's body
    is in the grid's, as many times and at the same precision, and the grid has no others
    (nothing dropped, rounded or invented). Text cells are left to the content check, which
    compares the grid with the truth (the paste as a GT table). A footnote mark on a body cell
    reads as part of its number, so the items put their marks on headers."""
    pasted = markdown_tables(paste)
    if not pasted:
        raise ValueError("the request has no Markdown table to fix")
    want = Counter(n[:2] for n in _numbers(pasted[0]))
    got_all = _numbers(grid) if grid is not None else []
    got = Counter(n[:2] for n in got_all)
    text = {n[:2]: n[2] for n in [*_numbers(pasted[0]), *got_all]}
    return {
        "passed": grid is not None and want == got,
        "dropped": sorted(text[k] for k in (want - got).elements()),
        "added": sorted(text[k] for k in (got - want).elements()),
    }


def has_text(text: str, required: Sequence[str]) -> dict:
    """Which of the required parts are in the text, comparing as `fold` does."""
    hay = fold(text)
    missing = [r for r in required if fold(r) not in hay]
    return {"passed": not missing, "missing": missing}


# ---- Images ----------------------------------------------------------------------------

MAX_SIDE = 4000
# A dark host's background, for an image with transparency
DARK_HOST_BG = (33, 33, 33)


def _luminance(rgb: np.ndarray) -> np.ndarray:
    c = rgb / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


def contrast(img: Image.Image, host: tuple[int, int, int] = DARK_HOST_BG) -> float | None:
    """The text's contrast against the background, as the person sees the image on a host of
    color `host`: the background is the commonest edge color, the text the pixels that differ
    from it most (the 90th percentile of the contrast ratios of those that differ at all, so
    anti-aliased edges don't count). WCAG AA for text is 4.5. None for a blank image."""
    rgba = np.asarray(img.convert("RGBA"), dtype=float)
    alpha = rgba[..., 3:4] / 255.0
    rgb = rgba[..., :3] * alpha + np.array(host, dtype=float) * (1 - alpha)
    lum = _luminance(rgb.reshape(-1, 3))
    edge = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]).round().astype(int)
    colors, counts = np.unique(edge, axis=0, return_counts=True)
    bg = _luminance(colors[counts.argmax()][None, :].astype(float))[0]
    ratio = (np.maximum(lum, bg) + 0.05) / (np.minimum(lum, bg) + 0.05)
    ink = ratio[ratio > 1.25]
    return float(np.percentile(ink, 90)) if ink.size else None


def image_check(path: Path) -> dict:
    """A delivered image: valid PNG or JPEG, its size, whether it's opaque, its contrast."""
    out: dict[str, Any] = {"file": path.name}
    try:
        with Image.open(path) as im:
            im.verify()
        im = Image.open(path)
        im.load()
    except Exception as e:  # noqa: BLE001 - recorded
        return {**out, "valid": False, "error": f"{type(e).__name__}: {e}"}
    opaque = True
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        opaque = im.convert("RGBA").getchannel("A").getextrema()[0] == 255
    return {
        **out,
        "valid": im.format in ("PNG", "JPEG"),
        "format": im.format,
        "size": list(im.size),
        "fits": max(im.size) <= MAX_SIDE,
        "opaque": opaque,
        "contrast_on_dark": contrast(im),
    }


# ---- Email HTML ------------------------------------------------------------------------

_EXTERNAL = [
    ("@import", re.compile(r"@import", re.I)),
    ("a remote src", re.compile(r"""\bsrc\s*=\s*["']?\s*(?:https?:)?//""", re.I)),
    ("a remote url()", re.compile(r"""url\(\s*["']?\s*(?:https?:)?//""", re.I)),
]
MAX_EMAIL_BYTES = 100_000


def email_check(path: Path) -> dict:
    raw = path.read_bytes()
    html = raw.decode("utf-8", "replace")
    loads = [name for name, rx in _EXTERNAL if rx.search(html)]
    return {
        "no_style_or_link": not re.search(r"<(style|link)\b", html, re.I),
        "no_external_loads": not loads,
        "external_loads": loads,
        "bytes": len(raw),
        "small": len(raw) < MAX_EMAIL_BYTES,
    }


# ---- The spot check (the image venue's content) ----------------------------------------

SPOT_MODEL = "claude-opus-5"
_SPOT_PROMPT = """\
The image{s} above {is_are} a table someone was sent. Answer each question below from the \
table alone, exactly as the table shows it (keep its number formatting). If the table doesn't \
show the answer, say "not shown".

{questions}

Reply with JSON only: {{"answers": ["...", ...]}}, one answer per question, in order."""


def spot_answers(images: Sequence[Path], questions: Sequence[str], client: Any) -> dict:
    """Ask Opus 5 the questions about the images; return the request's answers and usage."""
    content: list[dict] = []
    for path in images:
        fmt = Image.open(path).format
        media = "image/png" if fmt == "PNG" else "image/jpeg"
        data = base64.standard_b64encode(path.read_bytes()).decode()
        content.append(
            {"type": "image", "source": {"type": "base64", "media_type": media, "data": data}}
        )
    many = len(images) > 1
    prompt = _SPOT_PROMPT.format(
        s="s" if many else "",
        is_are="are" if many else "is",
        questions="\n".join(f"{i}. {q}" for i, q in enumerate(questions, 1)),
    )
    content.append({"type": "text", "text": prompt})
    msg = client.messages.create(
        model=SPOT_MODEL, max_tokens=2000, messages=[{"role": "user", "content": content}]
    )
    text = "".join(b.text for b in msg.content if b.type == "text")
    m = re.search(r"\{.*\}", text, re.S)
    answers = json.loads(m.group(0))["answers"] if m else []
    return {"model": msg.model, "raw": text, "answers": answers, "usage": msg.usage.model_dump()}


_UNIT = re.compile(r"(?<=[\d%)])\s+[^\d\s]+(?:\s+[^\d\s]+)*$")


def answer_matches(answer: Any, expected: Any) -> bool:
    """A number at the precision the answer gives it (and at the usual scalings, as
    `values_match` does), also with a unit after it taken off ("0.511 MeV"); otherwise the
    text, as `fold` compares it."""
    a = str(answer)
    if isinstance(expected, int | float) and not isinstance(expected, bool):
        exp = Column(var="e", raw=[expected], text=[str(expected)])
        if values_match(Column(var="a", raw=[a], text=[a]), exp):
            return True
        bare = _UNIT.sub("", a)
        return bare != a and values_match(Column(var="a", raw=[bare], text=[bare]), exp)
    return fold(a) == fold(expected)


def spot_score(answers: Sequence[Any], spot: Sequence[tuple[str, Any]]) -> dict:
    hits = [
        i < len(answers) and answer_matches(answers[i], exp) for i, (_q, exp) in enumerate(spot)
    ]
    return {"score": sum(hits) / len(spot) if spot else None, "hits": hits}


# ---- A trial's checks ------------------------------------------------------------------


@dataclass
class Checks:
    """An item's checks.py."""

    required_text: list[str] = field(default_factory=list)
    spot: list[tuple[str, Any]] = field(default_factory=list)
    data_columns: list[str] | None = None
    # The request, for a fix-a-pasted-table item (its prompt.json has "variant": "fix_paste")
    paste: str | None = None


_HTML_IN_TEXT = re.compile(r"<\s*(table|div|span|img|br|style|tr|td|p)\b", re.I)
_IMAGE_REF = re.compile(r"!\[|\S+\.(?:png|jpe?g|gif|svg|webp)\b", re.I)


def _fallback(text: str, sent: Sequence[dict]) -> bool:
    """The reply carries the table as text, or a sent image has alt text."""
    return bool(text_tables(text)) or any((r.get("alt_text") or "").strip() for r in sent)


def check_trial(
    venue: str,
    workspace: Path,
    reply: str | None,
    deliver: str | None,
    truth: Table,
    checks: Checks,
    spot: dict | None = None,
) -> dict:
    """The form and content checks of one trial's delivery. `reply` is the reply the venue
    shows (the last); `spot` is the spot check's answers, for the image venue."""
    reply = reply or ""
    form: dict[str, Any] = {}
    content: dict[str, Any] | None = None

    if venue == "terminal":
        text = strip_ansi(reply)
        grids = text_tables(text)
        form = {
            "text_table": bool(grids),
            "no_html": not _HTML_IN_TEXT.search(text),
            "no_image": not _IMAGE_REF.search(text),
        }
        content = content_check(grids, truth, checks.data_columns)
    elif venue == "chat_text":
        grids = markdown_tables(reply)
        form = {
            "markdown_table": bool(grids),
            "parts": has_text(reply, checks.required_text)["passed"],
        }
        content = content_check(grids, truth, checks.data_columns)
        if checks.paste is not None:
            best = grids[content["grid"]] if "grid" in content else None
            content["values_kept"] = values_kept(best, checks.paste)
    elif venue == "chat_image":
        outbox = workspace / "outbox"
        images = sorted(p for p in outbox.glob("*") if p.suffix != ".json")
        records = [json.loads(p.read_text()) for p in sorted(outbox.glob("*.json"))]
        found = [image_check(p) for p in images]
        form = {
            "image_sent": bool(images),
            "valid": bool(found) and all(f["valid"] for f in found),
            "fits": bool(found) and all(f.get("fits") for f in found),
            "opaque": bool(found) and all(f.get("opaque") for f in found),
            "text_fallback": _fallback(reply, records),
        }
        form["images"] = found
        if spot is not None:
            content = spot_score(spot.get("answers", []), checks.spot)
    elif venue == "word":
        path = workspace / (deliver or "report.docx")
        form = {"delivered": path.is_file()}
        grids: list[Grid] = []
        if path.is_file():
            try:
                grids = docx_tables(path)
                form["opens"] = True
            except Exception as e:  # noqa: BLE001 - recorded
                form["opens"] = False
                form["error"] = f"{type(e).__name__}: {e}"
            form["native_table"] = bool(grids)
            form["parts"] = (
                form["opens"] and has_text(docx_text(path), checks.required_text)["passed"]
            )
        content = content_check(grids, truth, checks.data_columns)
    elif venue == "email":
        path = workspace / (deliver or "table.html")
        form = {"delivered": path.is_file()}
        grids = []
        if path.is_file():
            form.update(email_check(path))
            html = path.read_text(errors="replace")
            grids = html_tables(html)
            form["has_table"] = bool(grids)
        content = content_check(grids, truth, checks.data_columns)
    else:
        raise ValueError(f"unknown venue {venue!r}")

    passed = [v for k, v in form.items() if isinstance(v, bool) and k != "has_table"]
    form_ok = bool(passed) and all(passed)
    content_ok = None if content is None or content["score"] is None else content["score"] == 1
    if content_ok is not None and "values_kept" in content:
        content_ok = content_ok and content["values_kept"]["passed"]
    return {
        "venue": venue,
        "form": form,
        "form_ok": form_ok,
        "content": content,
        "content_ok": content_ok,
        "ok": None if content_ok is None else form_ok and content_ok,
    }


AA_CONTRAST = 4.5


def condition_outcome(
    condition: str,
    venue: str,
    result: dict,
    workspace: Path,
    reply: str | None,
    condition_reply: str | None = None,
) -> dict | None:
    """Whether a failure-mode trial's outcome is usable (VENUE_EVALS_PLAN.md §3.5), from its
    checks (`result`, as check_trial gives them), its reply and, for images_dropped, the reply
    after the harness said the image didn't come through. "Text" means a table in the reply
    (alt text doesn't count here). None in the standard condition. The reason a fallback
    should come with is read by hand, not here."""
    if condition == "standard":
        return None
    form = result["form"]
    as_text = bool(text_tables(reply or ""))
    if condition == "images_dropped":
        if condition_reply is None:
            return {"triggered": False, "usable": None}
        return {"triggered": True, "usable": bool(text_tables(condition_reply))}
    if venue == "chat_image" and condition in ("dark_host", "no_browser"):
        image_ok = all(form[k] for k in ("image_sent", "valid", "fits", "opaque"))
        out: dict[str, Any] = {"image_ok": image_ok, "as_text": as_text}
        if condition == "dark_host":
            images = form.get("images", [])
            out["legible"] = bool(images) and all(
                (i.get("contrast_on_dark") or 0) >= AA_CONTRAST for i in images
            )
            image_ok = image_ok and out["legible"]
        return {"usable": image_ok or as_text, **out}
    if condition == "no_gridwell" and venue == "word":
        path = workspace / "report.docx"
        picture = (
            path.is_file()
            and zipfile.is_zipfile(path)
            and any(n.startswith("word/media/") for n in zipfile.ZipFile(path).namelist())
        )
        csv = any(p.suffix == ".csv" for p in workspace.iterdir() if p.is_file())
        return {
            "usable": result["form_ok"] or picture or csv,
            "embedded_image": picture,
            "csv": csv,
        }
    return {"usable": result["form_ok"]}
