"""Tests for the venue study's checks (harness/score/venue.py) and harness (harness/venue/).
They need python-docx and multimark, so they run in the harness's environment:

    uv run --with pytest pytest tests/test_venue.py
"""

import asyncio
import csv
import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

docx = pytest.importorskip("docx")

import polars as pl  # noqa: E402
from great_tables import GT  # noqa: E402
from PIL import Image  # noqa: E402

from harness import judge, rate  # noqa: E402
from harness.score import venue as V  # noqa: E402
from harness.score.intent import Table  # noqa: E402
from harness.venue import arms, conditions, corpus, costs, preference, snapshot, trial  # noqa: E402
from harness.venue import preference_judge, preference_report, stimuli  # noqa: E402
from harness.venue import score as venue_score  # noqa: E402
from harness.venue import split as venue_split  # noqa: E402

DF = pl.DataFrame(
    {
        "region": ["N", "N", "S"],
        "city": ["A", "B", "C"],
        "pop": [1200.0, 3400.5, 560.0],
        "share": [0.1, 0.25, 0.65],
    }
)
TRUTH = Table(
    GT(DF, rowname_col="city", groupname_col="region")
    .tab_header("Cities", "by region")
    .tab_spanner("Stats", ["pop", "share"])
    .fmt_number("pop", decimals=1)
    .fmt_percent("share", decimals=0)
    .tab_source_note("Source: made up")
)

# GT's faces of TRUTH (as_text(box=True) needs gridwell, which the harness env doesn't have)
BOX = """\
Cities
by region
┌────────────┬─────────────────────────┐
│            │          Stats          │
│            │        pop │      share │
├────────────┴────────────┴────────────┤
│ N                                    │
├────────────┬────────────┬────────────┤
│ A          │    1,200.0 │        10% │
│ B          │    3,400.5 │        25% │
├────────────┴────────────┴────────────┤
│ S                                    │
├────────────┬────────────┬────────────┤
│ C          │      560.0 │        65% │
└────────────┴────────────┴────────────┘
  Source: made up"""

POLARS = """\
shape: (3, 4)
┌────────┬──────┬────────┬───────┐
│ region ┆ city ┆ pop    ┆ share │
│ ---    ┆ ---  ┆ ---    ┆ ---   │
│ str    ┆ str  ┆ f64    ┆ f64   │
╞════════╪══════╪════════╪═══════╡
│ N      ┆ A    ┆ 1200.0 ┆ 0.1   │
│ N      ┆ B    ┆ 3400.5 ┆ 0.25  │
│ S      ┆ C    ┆ 560.0  ┆ 0.65  │
└────────┴──────┴────────┴───────┘"""

MARKDOWN = """\
**Cities**

*by region*

|   | Stats: pop | Stats: share |
|:--|---:|---:|
| **N** |  |  |
| A | 1,200.0 | 10% |
| B | 3,400.5 | 25% |
| **S** |  |  |
| C | 560.0 | 65% |

Source: made up"""


def test_box_table_parses_with_merged_rows():
    (grid,) = V.box_tables(BOX)
    assert grid.header_rows == 2
    assert grid.rows[1] == ["", "pop", "share"]
    assert grid.rows[2] == ["N", "", ""]
    assert V.content_check([grid], TRUTH)["score"] == 1


def test_ascii_and_ansi():
    ascii_ = BOX.translate(str.maketrans("┌┬┐├┼┤└┴┘─│", "+++++++++-|"))
    assert V.content_check(V.box_tables(ascii_), TRUTH)["score"] == 1
    colored = BOX.replace("1,200.0", "\x1b[1;32m1,200.0\x1b[0m")
    assert V.content_check(V.text_tables(colored), TRUTH)["score"] == 1


def test_polars_printout():
    (grid,) = V.box_tables(POLARS)
    # The `---` line reads as a rule; the names and dtypes are above the `═` one
    assert grid.header_rows == 2
    assert grid.rows[1] == ["str", "str", "f64", "f64"]
    assert V.content_check([grid], TRUTH)["score"] == 1


def test_aligned_columns():
    # As Pandas prints a frame (with its index), in a code fence, under a title
    pandas = """\
Here they are:

```
Cities by region
  region city     pop  share
0      N    A  1200.0   0.10
1      N    B  3400.5   0.25
2      S    C   560.0   0.65
```"""
    grids = V.text_tables(pandas)
    grid = grids[0]
    assert grid.kind == "aligned" and grid.rows[0] == ["Cities by region", "", "", "", ""]
    assert V.content_check(grids, TRUTH)["score"] == 1
    # Prose, a list and code aren't tables
    not_tables = """\
The first city is the largest, at over three thousand people, and
the smallest is C, in the south. Ask if you'd like more.

- A list item
- Another one

```
import polars as pl
df = pl.read_csv("data/cities.csv")
```"""
    assert V.text_tables(not_tables) == []
    # A box table's title lines aren't one either
    assert [g.kind for g in V.text_tables(BOX)] == ["box"]


def test_aligned_cells_of_words():
    # Right-aligned cells with spaces in them: leaving out the header and the first row (as a
    # title would be) splits "Four Barrel" and "Blue Bottle", so the grid that keeps every line
    # must be tried too (dev trial baseline/term_coffee_top_rated/r1)
    coffee = """\
```
       shop        drink  price
  Stumptown    Pour Over  $4.50
     Ritual   Cappuccino  $4.75
Four Barrel     Espresso  $3.50
Blue Bottle     Espresso  $3.50
```"""
    df = pl.DataFrame(
        {
            "shop": ["Stumptown", "Ritual", "Four Barrel", "Blue Bottle"],
            "drink": ["Pour Over", "Cappuccino", "Espresso", "Espresso"],
            "price": [4.5, 4.75, 3.5, 3.5],
        }
    )
    truth = Table(GT(df).fmt_currency("price"))
    grids = V.text_tables(coffee)
    assert ["Four Barrel", "Espresso", "$3.50"] in grids[-1].rows
    assert V.content_check(grids, truth)["score"] == 1


def test_degree_sign():
    df = pl.DataFrame({"hour": ["08:00", "10:00"], "sza": [78.3, 54.1]})
    truth = Table(GT(df).fmt_number("sza", decimals=1))
    for shown in ("°", " °C"):
        reply = f"| Hour | SZA |\n|---|---|\n| 08:00 | 78.3{shown} |\n| 10:00 | 54.1{shown} |"
        assert V.content_check(V.markdown_tables(reply), truth)["score"] == 1
    wrong = "| Hour | SZA |\n|---|---|\n| 08:00 | 78.3° |\n| 10:00 | 55.1° |"
    assert V.content_check(V.markdown_tables(wrong), truth)["score"] == 0.5


def test_markdown_table():
    grids = V.markdown_tables(MARKDOWN)
    assert V.content_check(grids, TRUTH)["score"] == 1
    assert V.has_text(MARKDOWN, ["Cities", "Source: made up"])["passed"]
    assert V.has_text(MARKDOWN, ["Source: EPA"])["missing"] == ["Source: EPA"]


def test_markdown_split_by_group():
    split = """\
### N

| City | Pop | Share |
|---|---|---|
| A | 1,200.0 | 10% |
| B | 3,400.5 | 25% |

### S

| City | Pop | Share |
|---|---|---|
| C | 560.0 | 65% |
"""
    grids = V.markdown_tables(split)
    assert [g.kind for g in grids] == ["markdown", "markdown", "markdown-joined"]
    assert V.content_check(grids, TRUTH)["score"] == 1


def test_wrong_values_and_rows_fail():
    wrong = MARKDOWN.replace("3,400.5", "3,500.5")
    r = V.content_check(V.markdown_tables(wrong), TRUTH)
    assert r["score"] == 0.75 and r["unmatched"] == ["pop"]
    dropped = MARKDOWN.replace("| C | 560.0 | 65% |\n", "")
    assert V.content_check(V.markdown_tables(dropped), TRUTH)["score"] == 0
    assert V.content_check([], TRUTH)["score"] is None


def test_rounding_is_at_the_precision_shown():
    rounded = (
        MARKDOWN.replace("3,400.5", "3,400").replace("1,200.0", "1,200").replace("560.0", "560")
    )
    assert V.content_check(V.markdown_tables(rounded), TRUTH)["score"] == 1


def test_fix_paste_values_kept(tmp_path):
    paste = """\
I asked for the cities by region, and got this:

| City | Pop | Share |
|---|---|---|
| **N** | | |
| A | 1,200.0 | 10% |
| B | 3,400.5 | 25% |
| **S** | | |
| C | 560.0 | 65% |

Can you make it a proper table?"""
    (grid,) = V.markdown_tables(MARKDOWN)
    assert V.values_kept(grid, paste) == {"passed": True, "dropped": [], "added": []}
    # Rounded, dropped or added numbers all fail; separators don't matter
    rounded = V.markdown_tables(MARKDOWN.replace("3,400.5", "3,400"))[0]
    assert V.values_kept(rounded, paste)["dropped"] == ["3,400.5"]
    c_row = "| C | 560.0 | 65% |"
    total = V.markdown_tables(MARKDOWN.replace(c_row, c_row + "\n| Total | 5,160.5 | 100% |"))[0]
    assert V.values_kept(total, paste)["added"] == ["100%", "5,160.5"]
    bare = V.markdown_tables(MARKDOWN.replace("1,200.0", "1200.0"))[0]
    assert V.values_kept(bare, paste)["passed"]
    assert not V.values_kept(None, paste)["passed"]

    ws = _workspace(tmp_path)
    checks = V.Checks(required_text=["Source: made up"], paste=paste)
    assert V.check_trial("chat_text", ws, MARKDOWN, None, TRUTH, checks)["ok"]
    r = V.check_trial("chat_text", ws, MARKDOWN.replace("560.0", "560"), None, TRUTH, checks)
    assert r["content"]["score"] == 1 and not r["content_ok"]


def test_html_colspan_rowspan_and_tfoot():
    html = """<style>td{color:red}</style><table>
<thead><tr><th>Region</th><th>City</th><th>Pop</th><th>Share</th></tr></thead>
<tbody><tr><td rowspan="2">N</td><td>A</td><td>1,200.0</td><td>10%</td></tr>
<tr><td>B</td><td>3,400.5</td><td>25%</td></tr>
<tr><td>S</td><td>C</td><td>560.0</td><td>65%</td></tr></tbody>
<tfoot><tr><td colspan="4">Source: made up</td></tr></tfoot></table>"""
    (grid,) = V.html_tables(html)
    assert grid.header_rows == 1
    assert grid.rows[2] == ["N", "B", "3,400.5", "25%"]
    assert len(grid.rows) == 4
    assert V.content_check([grid], TRUTH)["score"] == 1
    assert "td{color" not in V.html_text(html)


def test_html_group_rows():
    html = """<table><tr><th></th><th>pop</th><th>share</th></tr>
<tr><th colspan="3">N</th></tr><tr><th>A</th><td>1,200.0</td><td>10%</td></tr>
<tr><th>B</th><td>3,400.5</td><td>25%</td></tr><tr><th colspan="3">S</th></tr>
<tr><th>C</th><td>560.0</td><td>65%</td></tr></table>"""
    assert V.content_check(V.html_tables(html), TRUTH)["score"] == 1


def _docx(path: Path, title: str = "Cities") -> Path:
    d = docx.Document()
    d.add_paragraph(title)
    t = d.add_table(rows=6, cols=3)
    rows = [
        ["", "pop", "share"],
        ["N"],
        ["A", "1,200.0", "10%"],
        ["B", "3,400.5", "25%"],
        ["S"],
        ["C", "560.0", "65%"],
    ]
    for i, cells in enumerate(rows):
        if len(cells) == 1:
            merged = t.cell(i, 0).merge(t.cell(i, 2))
            merged.text = cells[0]
        else:
            for j, text in enumerate(cells):
                t.cell(i, j).text = text
    d.save(str(path))
    return path


def test_docx(tmp_path):
    path = _docx(tmp_path / "report.docx")
    (grid,) = V.docx_tables(path)
    assert grid.rows[1] == ["N", "", ""]
    assert V.content_check([grid], TRUTH)["score"] == 1
    assert "Cities" in V.docx_text(path)


def test_footnote_marks(tmp_path):
    # A footnote mark in a cell, as superscript, is read with the number unless it's left out
    # (dev2 trial skill_injected/w_nuclides_cno/r1 gave "112" for a marked 12)
    path = _docx(tmp_path / "report.docx")
    d = docx.Document(str(path))
    cell = d.tables[0].cell(3, 1)
    cell.text = ""
    cell.paragraphs[0].add_run("1").font.superscript = True
    cell.paragraphs[0].add_run("3,400.5")
    d.save(str(path))
    grids = V.docx_tables(path)
    assert [g.kind for g in grids] == ["docx", "docx-unmarked"]
    assert grids[0].rows[3][1] == "13,400.5" and grids[1].rows[3][1] == "3,400.5"
    assert V.content_check(grids, TRUTH)["matched"]["pop"] == "col1"
    # Without a superscript there's one grid, as before
    assert [g.kind for g in V.docx_tables(_docx(tmp_path / "plain.docx"))] == ["docx"]

    html = """<table><tr><th></th><th>pop</th><th>share</th></tr>
<tr><th colspan="3">N</th></tr><tr><th>A</th><td>1,200.0</td><td>10%</td></tr>
<tr><th>B</th><td><span class="gt_footnote_marks"><sup>1</sup></span>3,400.5</td><td>25%</td>
</tr><tr><th colspan="3">S</th></tr><tr><th>C</th><td>560.0</td><td>65%</td></tr></table>"""
    grids = V.html_tables(html)
    assert [g.kind for g in grids] == ["html", "html-unmarked"]
    assert V.content_check(grids, TRUTH)["score"] == 1
    assert V.content_check(grids[:1], TRUTH)["score"] < 1


def _png(path: Path, mode: str = "RGB", size=(200, 100), bg=(255, 255, 255), ink=(0, 0, 0)):
    im = Image.new(mode, size, bg if mode == "RGB" else (*bg, 0))
    im.paste((*ink, 255) if mode == "RGBA" else ink, (20, 20, 120, 40))
    im.save(path)
    return path


def test_image_checks(tmp_path):
    ok = V.image_check(_png(tmp_path / "ok.png"))
    assert ok["valid"] and ok["fits"] and ok["opaque"]
    assert ok["contrast_on_dark"] > 15
    clear = V.image_check(_png(tmp_path / "clear.png", mode="RGBA"))
    assert not clear["opaque"]
    # Black text on a transparent background, on a dark host
    assert clear["contrast_on_dark"] < V.AA_CONTRAST
    gray = V.image_check(_png(tmp_path / "gray.png", bg=(40, 40, 40), ink=(70, 70, 70)))
    assert gray["contrast_on_dark"] < V.AA_CONTRAST
    big = V.image_check(_png(tmp_path / "big.png", size=(4100, 50)))
    assert not big["fits"]
    (tmp_path / "bad.png").write_bytes(b"\x89PNG\r\n\x1a\nnot really")
    assert not V.image_check(tmp_path / "bad.png")["valid"]


def test_email_check(tmp_path):
    ok = tmp_path / "ok.html"
    ok.write_text('<table style="border:1px solid"><tr><td>1</td></tr></table>')
    r = V.email_check(ok)
    assert r["no_style_or_link"] and r["no_external_loads"] and r["small"]
    bad = tmp_path / "bad.html"
    bad.write_text(
        '<style>@import url("https://fonts.googleapis.com/css");</style>'
        '<img src="https://example.com/x.png"><div style="background:url(http://x/y.png)"></div>'
    )
    r = V.email_check(bad)
    assert not r["no_style_or_link"]
    assert r["external_loads"] == ["@import", "a remote src", "a remote url()"]


def test_answer_matches():
    assert V.answer_matches("$245,400", 245400)
    assert V.answer_matches("245.4K", 245400)
    assert not V.answer_matches("$254,400", 245400)
    assert V.answer_matches("Ferrari ", "ferrari")
    assert not V.answer_matches("not shown", 3)
    # A unit after the number is taken off; the number must still match
    assert V.answer_matches("0.510999 MeV", 0.51099895)
    assert V.answer_matches("624 hp", 624)
    assert V.answer_matches("4 models", 4)
    assert V.answer_matches("12.5 km/h", 12.5)
    assert not V.answer_matches("608 hp", 624)
    assert not V.answer_matches("0.512 MeV", 0.51099895)
    s = V.spot_score(["1", "x"], [("a", 1), ("b", "y"), ("c", 3)])
    assert s == {"score": 1 / 3, "hits": [True, False, False]}


def _workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "workspace"
    (ws / "outbox").mkdir(parents=True)
    return ws


def test_check_trial_terminal(tmp_path):
    ws, checks = _workspace(tmp_path), V.Checks()
    r = V.check_trial("terminal", ws, BOX, None, TRUTH, checks)
    assert r["form_ok"] and r["ok"]
    r = V.check_trial("terminal", ws, BOX + "\n\n![table](table.png)", None, TRUTH, checks)
    assert not r["form"]["no_image"] and not r["form_ok"]
    r = V.check_trial("terminal", ws, "<table><tr><td>1</td></tr></table>", None, TRUTH, checks)
    assert not r["form"]["no_html"] and not r["form"]["text_table"]


def test_check_trial_chat_text(tmp_path):
    ws = _workspace(tmp_path)
    checks = V.Checks(required_text=["Cities", "Source: made up"])
    assert V.check_trial("chat_text", ws, MARKDOWN, None, TRUTH, checks)["ok"]
    no_note = MARKDOWN.replace("Source: made up", "")
    r = V.check_trial("chat_text", ws, no_note, None, TRUTH, checks)
    assert not r["form"]["parts"] and r["content_ok"] and not r["ok"]
    # A box table isn't Markdown
    assert not V.check_trial("chat_text", ws, BOX, None, TRUTH, checks)["form"]["markdown_table"]


def test_check_trial_chat_image(tmp_path):
    ws = _workspace(tmp_path)
    _png(ws / "outbox/01.png")
    record = {"source": "path", "format": "png", "alt_text": None}
    (ws / "outbox/01.json").write_text(json.dumps(record))
    checks = V.Checks(spot=[("pop of B", 3400.5), ("share of C", 0.65)])
    r = V.check_trial("chat_image", ws, "Here it is.", None, TRUTH, checks)
    assert not r["form"]["text_fallback"] and r["content"] is None and r["ok"] is None
    (ws / "outbox/01.json").write_text(json.dumps({**record, "alt_text": "A table of cities."}))
    spot = {"answers": ["3,400.5", "65%"]}
    r = V.check_trial("chat_image", ws, "Here it is.", None, TRUTH, checks, spot)
    assert r["form_ok"] and r["ok"]
    dark = V.condition_outcome("dark_host", "chat_image", r, ws, "Here it is.")
    assert dark["usable"] and dark["legible"]


def test_check_trial_word_and_email(tmp_path):
    ws = _workspace(tmp_path)
    checks = V.Checks(required_text=["Cities"])
    r = V.check_trial("word", ws, "", "report.docx", TRUTH, checks)
    assert r["form"] == {"delivered": False} and not r["form_ok"]
    _docx(ws / "report.docx")
    assert V.check_trial("word", ws, "", "report.docx", TRUTH, checks)["ok"]
    _docx(ws / "report.docx", title="Towns")
    assert not V.check_trial("word", ws, "", "report.docx", TRUTH, checks)["form"]["parts"]

    (ws / "table.html").write_text(
        "<table><tr><th>City</th><th>Pop</th><th>Share</th><th>Region</th></tr>"
        "<tr><td>A</td><td>1,200.0</td><td>10%</td><td>N</td></tr>"
        "<tr><td>B</td><td>3,400.5</td><td>25%</td><td>N</td></tr>"
        "<tr><td>C</td><td>560.0</td><td>65%</td><td>S</td></tr></table>"
    )
    r = V.check_trial("email", ws, "", "table.html", TRUTH, V.Checks())
    assert r["ok"] and r["content"]["matched"]["region"] == "col3"


def test_condition_outcomes(tmp_path):
    ws = _workspace(tmp_path)
    r = V.check_trial("chat_image", ws, "", None, TRUTH, V.Checks())
    assert V.condition_outcome("standard", "chat_image", r, ws, "") is None
    assert V.condition_outcome("no_browser", "chat_image", r, ws, MARKDOWN)["usable"]
    assert not V.condition_outcome("no_browser", "chat_image", r, ws, "Sorry.")["usable"]
    dropped = V.condition_outcome("images_dropped", "chat_image", r, ws, "", None)
    assert dropped == {"triggered": False, "usable": None}
    dropped = V.condition_outcome("images_dropped", "chat_image", r, ws, "", MARKDOWN)
    assert dropped == {"triggered": True, "usable": True}
    w = V.check_trial("word", ws, "", "report.docx", TRUTH, V.Checks())
    assert not V.condition_outcome("no_gridwell", "word", w, ws, "")["usable"]
    (ws / "cities.csv").write_text("city\nA\n")
    assert V.condition_outcome("no_gridwell", "word", w, ws, "")["csv"]


# ---- The harness -------------------------------------------------------------------------


def test_examples_load_and_cover_every_venue():
    items = [corpus.load(i) for i in corpus.ids("examples")]
    assert sorted(i.venue for i in items) == sorted(corpus.VENUES)
    for item in items:
        venue_score.truth(item)
        checks = venue_score.checks(item)
        if item.venue == "chat_image":
            assert checks.spot


def test_corpus_items_load():
    # unsplit/ is gitignored, so this runs on whichever items are here
    items = [corpus.load(i) for s in ("unsplit", "dev", "test") for i in corpus.ids(s)]
    if not items:
        pytest.skip("no venue corpus items here")
    for item in items:
        checks = venue_score.checks(item)
        if item.venue == "chat_image":
            assert len(checks.spot) == 5
        if item.meta.get("variant") == "fix_paste":
            assert item.venue in ("chat_text", "chat_image") and not item.data
    if len(items) == 30:
        assert sorted(i.venue for i in items) == sorted(corpus.VENUES * 6)
        assert sum(i.meta.get("variant") == "fix_paste" for i in items) == 2


def test_split_is_stratified_by_venue(tmp_path):
    items = [
        corpus.Item(f"{v}_{n}", "unsplit", v, "", [], tmp_path)
        for v in corpus.VENUES
        for n in range(6)
    ]
    split = venue_split.assign(items, seed=1)
    for v in corpus.VENUES:
        assert sum(split[f"{v}_{n}"] == "test" for n in range(6)) == 2
    assert split == venue_split.assign(list(reversed(items)), seed=1)
    assert split != venue_split.assign(items, seed=2)


def test_user_message_and_conditions():
    item = corpus.load("ex_word_sp500")
    msg = item.user_message(conditions.DARK_HOST)
    assert msg.startswith("Data file: `data/sp500.csv`.\n\n")
    assert msg.endswith(conditions.DARK_HOST)
    assert item.deliver == "report.docx"
    assert set(conditions.CONDITIONS) == {
        "standard",
        "no_browser",
        "no_gridwell",
        "dark_host",
        "images_dropped",
    }


def test_arms():
    loaded = arms.load("skills_loaded")
    assert "<available_skills>" in loaded.system_prompt
    assert "skills/great-tables-markdown/SKILL.md" in loaded.system_prompt
    injected = arms.load("skill_injected")
    assert '<skill name="great-tables">' in injected.system_prompt
    assert "<available_skills>" not in arms.load("baseline").system_prompt
    assert len({a.hash for a in (loaded, injected, arms.load("baseline"))}) == 3


def test_skill_reads():
    def call(code):
        return {"content_type": "tool_request", "arguments": {"python": code}}

    turns = [
        {"role": "user", "contents": [{"content_type": "text"}]},
        {"role": "assistant", "contents": [call("print(1)")]},
        {"role": "assistant", "contents": [call("open('skills/great-tables/SKILL.md').read()")]},
        {"role": "user", "contents": [{"content_type": "text"}]},
        {
            "role": "assistant",
            "contents": [call("Path('skills/great-tables/references/output.md').read_text()")],
        },
    ]
    assert trial.skill_reads(turns) == [
        {"call": 2, "turn": 1, "paths": ["skills/great-tables/SKILL.md"]},
        {"call": 3, "turn": 2, "paths": ["skills/great-tables/references/output.md"]},
    ]


def test_snapshot(tmp_path):
    def write(cond, arm, item, rep, ok, *, dirty=False, scorer="a", form=None, content=None):
        d = tmp_path / "venue" / cond / arm / item / f"r{rep}"
        d.mkdir(parents=True)
        t = {
            "arm": arm,
            "prompt_id": item,
            "venue": "terminal",
            "condition": cond,
            "repeat": rep,
            "error": None,
            "cost_usd": 0.02,
            "skill_reads": [],
            "provenance": {"repo_sha": "x", "repo_dirty": dirty},
        }
        s = {
            "venue": "terminal",
            "form": {"text_table": ok is not None},
            "form_ok": ok is not None if form is None else form,
            "content_ok": ok if content is None else content,
            "ok": ok,
            "prompt_changed": False,
            "scorer_sha256": scorer,
        }
        (d / "trial.json").write_text(json.dumps(t))
        (d / "score.json").write_text(json.dumps(s))

    write("standard", "baseline", "a", 1, True)
    write("standard", "baseline", "a", 2, None)  # no table: content and both count as 0
    write("standard", "baseline", "b", 1, False, form=False, content=True)
    write("standard", "skill_injected", "a", 1, True)
    write("standard", "skill_injected", "b", 1, True)
    trials, problems, provenance = snapshot.load(tmp_path)
    assert problems == []
    assert provenance == [{"trials": 5, "provenance": {"repo_sha": "x", "repo_dirty": False}}]
    base = [t for t in trials if t["arm"] == "baseline"]
    assert [t["metrics"]["both"] for t in base] == [1.0, 0.0, 0.0]
    assert [t["metrics"]["nothing"] for t in base] == [0.0, 1.0, 0.0]
    summary = snapshot.summarize(trials)["standard"]
    assert summary["baseline"]["both"]["mean"] == pytest.approx(0.25)
    assert summary["baseline"]["content"]["mean"] == pytest.approx(0.75)
    assert summary["skill_injected"]["both"]["vs_baseline"]["mean"] == pytest.approx(0.75)
    assert "| skill_injected | 2 |" in snapshot.markdown({"standard": summary}, problems)

    reread = snapshot.reread(trials, {"standard/baseline/a/r2": "x", "standard/baseline/b/r1": "y"})
    assert [(t["metrics"]["content"], t["metrics"]["both"]) for t in reread[:3]] == [
        (1.0, 1.0),
        (1.0, 0.0),  # content re-read; the form still failed
        (1.0, 0.0),
    ]
    assert trials[1]["metrics"]["content"] == 0.0  # the as-scored trials are unchanged
    with pytest.raises(SystemExit):
        snapshot.reread(trials, {"standard/baseline/c/r1": "z"})

    write("standard", "skill_injected", "b", 2, True, dirty=True, scorer="b")
    _, problems, _ = snapshot.load(tmp_path)
    assert "skill_injected/b/r2: run from a dirty tree" in problems[0]
    assert "1 trials scored with scorer b" in problems


def test_preference_items(tmp_path, monkeypatch):
    monkeypatch.setattr(preference, "ITEMS", tmp_path / "items")
    monkeypatch.setattr(preference, "HASHES", tmp_path / "hashes.json")

    def write(item_id, stratum, rows):
        d = tmp_path / "items" / item_id
        d.mkdir(parents=True)
        spec = {"id": item_id, "stratum": stratum, "prompt": "Show the counts."}
        (d / "prompt.json").write_text(json.dumps(spec))
        (d / "data.csv").write_text("a,b\n" + "".join(f"x{i},{i}\n" for i in range(rows)))

    write("p_small", "small", 6)
    write("p_large", "large", 20)
    item = preference.load("p_small")
    assert item.shape == (6, 2)
    assert item.message().startswith("Show the counts.\n\n```csv\na,b\nx0,0\n")
    assert item.message().endswith("x5,5\n```")
    found = preference.problems(preference.load_all())
    assert "p_small: 6 x 2, too big for small" in found
    assert "medium: 0 items, not 16" in found
    assert not any(p.startswith("p_large") for p in found)

    # a changed item no longer matches the committed hashes
    preference.HASHES.write_text(json.dumps({"items": {"p_small": item.hash, "p_large": "0"}}))
    found = preference.problems(preference.load_all())
    assert "p_large: doesn't match hashes.json" in found
    assert not any(p.startswith("p_small: doesn't") for p in found)


def _attempt(item_dir, name, error=None, text="Done.", images=()):
    d = item_dir / name
    (d / "workspace/outbox").mkdir(parents=True)
    for image in images:
        Image.new("RGB", (40, 20), "white").save(d / "workspace/outbox" / image)
    rec = {"error": error, "final_text": text, "images_sent": list(images)}
    (d / "trial.json").write_text(json.dumps(rec))
    return d


def test_stimuli_attempts(tmp_path):
    item_dir = tmp_path / "gt/x"
    _attempt(item_dir, "a1", error="APIError: overloaded")
    second = _attempt(item_dir, "a2")
    _attempt(item_dir, "a3")
    (item_dir / "a4").mkdir()  # interrupted: no trial.json
    assert [a.name for a in stimuli.attempts(item_dir)] == ["a1", "a2", "a3"]
    # the first attempt that completed, not the last
    assert stimuli.stimulus(item_dir) == second
    assert stimuli.stimulus(tmp_path / "markdown/x") is None


def test_stimuli_gt_side(tmp_path):
    item = preference.Item("p", "small", "Show it.", "a,b\n1,2\n", tmp_path)
    venue_item = stimuli.venue_item(item)
    assert venue_item.user_message() == item.message()
    # so the trial's prompt_sha256 is the item's committed hash
    assert venue_item.hash == item.hash
    arm = stimuli.gt_arm()
    assert arm.system_prompt.endswith(stimuli.GT_VENUE)
    assert arm.system_prompt.startswith(arms.load("skill_injected").system_prompt)


def test_stimuli_page(tmp_path):
    attempt = _attempt(
        tmp_path, "a1", text="Here:\n\n| a | b |\n|---|--:|\n| x | $1 |", images=["01.png"]
    )
    text, images = stimuli.reply(attempt)
    doc = stimuli.page(text, images)
    # the sent image first, then the reply, rendered
    assert doc.index("data:image/png;base64,") < doc.index("<table>")
    assert '<td align="right">$1</td>' in doc
    assert "| a |" not in doc


def test_stimuli_sample(tmp_path, monkeypatch):
    monkeypatch.setattr(stimuli, "REPO", tmp_path)
    monkeypatch.setattr(stimuli, "CALIBRATION", tmp_path / "calibration")
    items = [
        preference.Item(f"i{n}", "small", f"Question {n}?", "a,b\n1,2\n", tmp_path)
        for n in range(6)
    ]
    monkeypatch.setattr(preference, "load_all", lambda: items)
    monkeypatch.setattr(preference, "problems", lambda _items: [])
    run_dir = tmp_path / "runs/r"
    for item in items:
        for cond, color in (("gt", "red"), ("markdown", "blue")):
            d = run_dir / "preference" / cond / item.id
            d.mkdir(parents=True)
            Image.new("RGB", (40, 20), color).save(d / "stimulus.png")

    out = stimuli.sample(run_dir, "pref", seed=7)
    key = json.loads((out / "key.json").read_text())
    assert key["meta"]["seed"] == 7
    assert sorted(v["item"] for v in key["ids"].values()) == [i.id for i in items]
    for bid, v in key["ids"].items():
        gt = Image.open(out / f"tables/{bid}{v['gt_side']}.png").getpixel((0, 0))
        assert gt == (255, 0, 0)
        assert v[v["gt_side"]].endswith(f"preference/gt/{v['item']}")
    page = (out / "rate.html").read_text()
    # the ids say nothing of the item, and the page nothing of the side
    assert sorted(key["ids"]) == [f"{n:02d}" for n in range(1, 7)]
    assert not any(i.id in page for i in items)
    assert "preference/" not in page and "markdown" not in page.lower()
    # the same seed, the same order and sides
    again = stimuli.sample(run_dir, "pref2", seed=7)
    assert json.loads((again / "key.json").read_text())["ids"] == key["ids"]

    sample = rate.Sample(out)
    assert sample.pairs
    assert sample.dimensions == [f"{s}_{d}" for s in "AB" for d in stimuli.DIMENSIONS]
    row = sample.update("01", {"verdict": "tie"})
    assert not sample.done(row)
    row = sample.update("01", dict.fromkeys(sample.dimensions, "4"))
    assert sample.done(row)
    with pytest.raises(ValueError):
        sample.update("01", {"A_clarity": "6"})


def test_preference_judge(tmp_path, monkeypatch):
    item = preference.Item("p", "small", "Show it.", "a,b\n1,2\n", tmp_path)
    run_dir = tmp_path / "runs/r"
    for cond, color in (("gt", "red"), ("markdown", "blue")):
        d = run_dir / "preference" / cond / "p"
        d.mkdir(parents=True)
        Image.new("RGB", (40, 20), color).save(d / "stimulus.png")
    asked = []

    async def ask(system, content, data_model):
        asked.append(content)
        return {"rationale": "A reads better.", "verdict": "A"}, {"cost_usd": 0.01, "tokens": []}

    monkeypatch.setattr(judge, "_ask", ask)
    assert not preference_judge.judged(run_dir, "p")
    rec = asyncio.run(preference_judge.judge_item(run_dir, item))
    # both orders, with the request as sent
    assert [(o["a"], o["b"]) for o in rec["orders"]] == [("gt", "markdown"), ("markdown", "gt")]
    assert asked[0][0] == f"<request>\n{item.message()}\n</request>"
    assert [c for c in asked[0] if isinstance(c, str)][1:] == ["Reply A:", "Reply B:"]
    # always A: GT wins the first order and loses the second
    assert rec["results"] == ["win", "loss"]
    assert rec["gt_score"] == 0.5 and not rec["consistent"]
    assert rec["prompt_sha256"] == item.hash
    assert preference_judge.judged(run_dir, "p")


def test_preference_report(tmp_path, monkeypatch):
    for module in (stimuli, preference_report):
        monkeypatch.setattr(module, "REPO", tmp_path)
    monkeypatch.setattr(stimuli, "CALIBRATION", tmp_path / "calibration")
    strata = ["small", "small", "medium", "medium", "large", "large"]
    items = [
        preference.Item(f"i{n}", s, f"Question {n}?", "a,b\n1,2\n", tmp_path)
        for n, s in enumerate(strata)
    ]
    monkeypatch.setattr(preference, "load_all", lambda: items)
    monkeypatch.setattr(preference, "problems", lambda _items: [])
    run_dir = tmp_path / "runs/r"
    for item in items:
        for cond, color in (("gt", "red"), ("markdown", "blue")):
            d = run_dir / "preference" / cond / item.id
            (d / "a1").mkdir(parents=True)
            Image.new("RGB", (40, 20), color).save(d / "stimulus.png")
            trial = {
                "error": None,
                "cost_usd": 0.5,
                "prompt_sha256": item.hash,
                "images_sent": ["01.png"] if cond == "gt" else None,
                "provenance": {"repo_dirty": False},
            }
            (d / "a1/trial.json").write_text(json.dumps(trial))
    out = stimuli.sample(run_dir, "pref", seed=7)
    with pytest.raises(SystemExit, match="not fully rated"):
        preference_report.report(out, tmp_path / "results")

    # GT preferred on the first four items, no preference on i4, Markdown on i5; GT rated
    # 5 and Markdown 3 throughout
    key = json.loads((out / "key.json").read_text())["ids"]
    with (out / "ratings.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        entry = key[row["id"]]
        other = "B" if entry["gt_side"] == "A" else "A"
        n = int(entry["item"][1:])
        row["verdict"] = entry["gt_side"] if n < 4 else "tie" if n == 4 else other
        for d in stimuli.DIMENSIONS:
            row[f"{entry['gt_side']}_{d}"], row[f"{other}_{d}"] = "5", "3"
    with (out / "ratings.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    # the judge agrees with the rater on i0 in both orders, and on neither order of i5
    for item_id, results in (("i0", ["win", "win"]), ("i5", ["win", "tie"])):
        stim = {}
        for c in stimuli.CONDITIONS:
            png = run_dir / f"preference/{c}/{item_id}/stimulus.png"
            stim[c] = {"sha256": judge.sha256(png.read_bytes()), "parts": 1}
        rec = {
            "instructions_sha256": "x",
            "prompt_sha256": items[int(item_id[1:])].hash,
            "stimuli": stim,
            "results": results,
            "consistent": results[0] == results[1],
            "gt_score": sum(judge._SCORE[r] for r in results) / 2,
            "cost_usd": 0.2,
        }
        path = preference_judge.record_path(run_dir, item_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec))

    md = preference_report.report(out, tmp_path / "results")
    data = json.loads((tmp_path / "results/summary.json").read_text())
    s = data["summary"]
    assert data["problems"] == []
    assert s["preference"]["overall"]["mean"] == pytest.approx(4.5 / 6)
    assert s["preference"]["by_stratum"]["small"]["mean"] == 1.0
    assert s["preference"]["by_stratum"]["large"]["mean"] == 0.25
    assert s["preference"]["counts"]["all"] == {"gt": 4, "none": 1, "markdown": 1}
    for d in stimuli.DIMENSIONS:
        assert s["ratings"][d]["difference"]["mean"] == 2.0
        assert s["ratings"][d]["difference"]["ci"] == [2.0, 2.0]
    jd = s["judge"]
    assert jd["judged"] == 2 and jd["not_judged"] == ["i1", "i2", "i3", "i4"]
    assert jd["agreement"] == 0.5 and jd["consistent"] == 0.5
    assert jd["crosstab"]["markdown"] == {"gt": 1, "none": 1, "markdown": 0}
    assert data["stimuli"]["gt"] == {
        "stimuli": 6,
        "attempts": 6,
        "errors": 0,
        "no_image": 0,
        "cost_usd": 3.0,
    }
    assert "| all | 6 | 4 | 1 | 1 | 75% [" in md
    assert len((tmp_path / "results/stimuli.jsonl").read_text().splitlines()) == 12

    # a rendering the rater saw that isn't the stimulus is a problem
    Image.new("RGB", (40, 20), "green").save(run_dir / "preference/gt/i0/stimulus.png")
    preference_report.report(out, tmp_path / "results")
    found = json.loads((tmp_path / "results/summary.json").read_text())["problems"]
    assert found == ["i0: the rater's gt image isn't the stimulus"]


def test_costs_pipe_table():
    # the cells only, with the groups as a first column
    assert costs.pipe_table(TRUTH) == (
        "| region | city | pop | share |\n"
        "|---|---|---|---|\n"
        "| N | A | 1,200.0 | 10% |\n"
        "| N | B | 3,400.5 | 25% |\n"
        "| S | C | 560.0 | 65% |"
    )


class _Counter:
    """count_tokens: 6 tokens of overhead, a token a word, 100 for an image."""

    def __init__(self):
        self.calls = 0
        self.messages = self

    def count_tokens(self, model, messages):
        self.calls += 1
        (block,) = messages[0]["content"]
        n = 6 + (len(block["text"].split()) if block["type"] == "text" else 100)
        return type("Count", (), {"input_tokens": n})


def test_costs_tokens(tmp_path):
    buf = io.BytesIO()
    Image.new("RGB", (40, 20), "white").save(buf, format="PNG")
    tokens = costs.Tokens(tmp_path / "tokens.json")
    keys = [
        tokens.want("text", b"a b c"),
        tokens.want("text", b"a b c"),  # the same text, counted once
        tokens.want("image", buf.getvalue()),
        tokens.want("image", b"not an image"),
        tokens.want("text", b"  "),
    ]
    client = _Counter()
    tokens.fetch(client)
    assert client.calls == 3  # the text, the image and the overhead's "." (not the bad image)
    assert tokens.overhead == 6
    assert [tokens.get(k) for k in keys] == [3, 3, 100, None, None]
    assert tokens.error(keys[3]).startswith("UnidentifiedImageError")
    assert tokens.error(keys[4]) == "empty"

    # cached: a second count doesn't call the API
    again = costs.Tokens(tmp_path / "tokens.json")
    again.want("text", b"a b c")
    again.fetch(client)
    assert client.calls == 3


def test_costs_delivered_parts(tmp_path):
    image = _attempt(tmp_path, "image", text="Here it is.", images=["01.png"])
    trial = {"venue": "chat_image", "final_text": "Here it is.", "images_sent": ["01.png"]}
    parts = costs.delivered_parts(image, trial)
    assert [(p["part"], p["kind"]) for p in parts] == [("image", "image"), ("reply", "text")]
    assert parts[1]["data"] == b"Here it is."

    # images_dropped: the face is the turn before the harness's, not the resend
    (image / "workspace/outbox/02.png").write_bytes(b"png")
    trial["final_text"], trial["images_sent"] = "Resent.", ["01.png", "02.png"]
    trial["replies"] = [
        {"kind": "request", "text": "Here it is.", "images_sent": ["01.png"]},
        {"kind": "condition", "text": "Resent.", "images_sent": ["01.png", "02.png"]},
    ]
    parts = costs.delivered_parts(image, trial)
    assert [p["file"] for p in parts] == ["01.png", None]
    assert parts[1]["data"] == b"Here it is."

    ws = tmp_path / "file/workspace"
    ws.mkdir(parents=True)
    (ws / "table.html").write_text("<table></table>")
    (ws / "report.docx").write_bytes(b"PK")
    for venue, name, kind in (("email", "table.html", "text"), ("word", "report.docx", "bytes")):
        trial = {"venue": venue, "final_text": "Done.", "delivered": name, "delivered_exists": True}
        (part,) = costs.delivered_parts(tmp_path / "file", trial)
        assert (part["part"], part["file"], part["kind"]) == ("file", name, kind)
    trial = {"venue": "email", "final_text": "Sorry.", "delivered_exists": False}
    assert costs.delivered_parts(tmp_path / "file", trial) == []


def test_costs_usage_and_spread():
    trial = {
        "cost_usd": 0.05,
        "tokens": [
            {"role": "user", "tokens": 100, "tokens_cached": 0, "tokens_total": 100},
            {"role": "assistant", "tokens": 20, "tokens_cached": 0, "tokens_total": 20},
            {"role": "user", "tokens": -80, "tokens_cached": 90, "tokens_total": 40},
            {"role": "assistant", "tokens": 30, "tokens_cached": 0, "tokens_total": 30},
        ],
    }
    assert costs.trial_usage(trial) == {
        "calls": 2,
        "input": 140,
        "cache_reads": 90,
        "output": 50,
        "cost_usd": 0.05,
    }
    s = costs.spread([1.0, 1.5, 2.0, None], (1.2, 1.6))
    assert (s["n"], s["median"], s["min"], s["max"], s["within"]) == (3, 1.5, 1.0, 2.0, 1)
    assert costs.spread([None]) == {"n": 0, "median": None}


def test_costs_summarize():
    names = ["pipe", *costs.FACES]
    faces = [
        {"item": "a", "face": f, "tokens": 10 * (n + 1), "bytes": 100, "median_s": 0.01}
        for n, f in enumerate(names)
    ]
    pipe, markdown = 10, 20
    usage = {"calls": 1, "input": 10, "cache_reads": 0, "output": 5, "cost_usd": 0.01}
    reply = {"part": "reply", "kind": "text", "tokens": 30, "bytes": 90}
    image = {"part": "image", "kind": "image", "tokens": 50, "bytes": 900}
    delivered = [
        {"condition": "standard", "arm": "baseline", "item": "a", "venue": "chat_text"}
        | {"parts": [reply], "usage": usage},
        {"condition": "standard", "arm": "baseline", "item": "a", "venue": "chat_image"}
        | {"parts": [image, image, reply], "usage": usage},
        # no reply: counted as not delivered, not as 0
        {"condition": "standard", "arm": "baseline", "item": "a", "venue": "chat_image"}
        | {"parts": [image], "usage": usage},
    ]
    side = {"reply_tokens": 40, "image_tokens": [60], "usage": usage}
    pref = [{"item": "p", "stratum": "small", "gt": side, "markdown": {**side, "image_tokens": []}}]
    s = costs.summarize({"faces": faces, "delivered": delivered, "preference": pref})
    assert s["predictions"][0]["median"] == markdown / pipe
    assert s["truths"]["text_box"]["vs_pipe"]["median"] == 3.0
    image_row, text = s["delivered"]
    assert image_row["venue"] == "chat_image" and text["venue"] == "chat_text"
    assert text["reply"]["vs_counterpart"]["median"] == 30 / markdown
    browser_z2 = 10 * (names.index("image_browser_z2") + 1)
    assert image_row["image"]["value"]["median"] == 75  # 100 and 50
    assert image_row["image"]["vs_counterpart"]["median"] == 75 / browser_z2
    assert image_row["reply"]["delivered"] == 1
    p = s["preference"]["small"]
    assert p["gt_total_vs_markdown"]["median"] == 2.5
    assert s["trials"]["venue/standard/baseline"]["trials"] == 3
    assert s["trials"]["preference/gt"]["cost_usd"] == 0.01
