"""Tests for the rating app (harness/rate.py). Stdlib only:

uv run --with pytest pytest tests/test_rate.py
"""

import csv
import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harness import rate  # noqa: E402

DIMS = ["answers_prompt", "labels", "hierarchy", "precision", "layout"]


def _sample(folder: Path, pairs: bool) -> Path:
    (folder / "tables").mkdir(parents=True)
    sections = ""
    for bid in ("01", "02"):
        if pairs:
            imgs = "".join(f"<h3>Table {s}</h3><img src='tables/{bid}{s}.png'>" for s in "AB")
            for s in "AB":
                (folder / f"tables/{bid}{s}.png").write_bytes(b"\x89PNG" + bid.encode())
        else:
            imgs = f"<img src='tables/{bid}.png'>"
            (folder / f"tables/{bid}.png").write_bytes(b"\x89PNG" + bid.encode())
        sections += f"<section><h2>{bid}</h2><pre>Request {bid}</pre>{imgs}</section>"
    (folder / "rate.html").write_text(
        "<!doctype html><title>t</title><h1>Calibration: t (2 tables)</h1><details>"
        f"<summary>Rubric</summary><pre># Rubric &amp; more</pre></details>{sections}"
    )
    fields = ["id", "verdict", "notes"] if pairs else ["id", *DIMS, "notes"]
    with (folder / "ratings.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows({**dict.fromkeys(fields, ""), "id": bid} for bid in ("01", "02"))
    (folder / "key.json").write_text('{"secret": true}')
    return folder


def _rows(folder: Path) -> list[dict]:
    with (folder / "ratings.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def test_absolute_ratings_are_saved_as_given(tmp_path):
    s = rate.Sample(_sample(tmp_path / "s", pairs=False))
    assert not s.pairs and s.dimensions == DIMS
    assert [i["id"] for i in s.state()["items"]] == ["01", "02"]
    assert "&amp;" in rate.page(s)

    s.update("02", {"labels": "4", "notes": 'Comma, "quote"\nnewline'})
    rows = _rows(s.folder)
    assert [r["id"] for r in rows] == ["01", "02"]
    assert rows[1]["labels"] == "4" and rows[1]["notes"] == 'Comma, "quote"\nnewline'
    assert not s.done(s.rows["02"])
    s.update("02", dict.fromkeys(DIMS, "5"))
    assert s.done(s.rows["02"])
    # Picked up again by a new session
    assert rate.Sample(s.folder).rows["02"]["layout"] == "5"
    assert not list(s.folder.glob(".ratings-*"))

    for bad in ({"labels": "6"}, {"labels": 3}, {"verdict": "A"}, {"id": "03"}):
        with pytest.raises(ValueError):
            s.update("01", bad)
    with pytest.raises(KeyError):
        s.update("99", {"labels": "1"})
    assert _rows(s.folder)[0] == {"id": "01", **dict.fromkeys(DIMS, ""), "notes": ""}


def test_pair_verdicts(tmp_path):
    s = rate.Sample(_sample(tmp_path / "s", pairs=True))
    assert s.pairs and s.dimensions == []
    s.update("01", {"verdict": "tie"})
    assert _rows(s.folder)[0]["verdict"] == "tie" and s.done(s.rows["01"])
    with pytest.raises(ValueError):
        s.update("01", {"verdict": "a"})


def test_mismatched_ids(tmp_path):
    folder = _sample(tmp_path / "s", pairs=False)
    (folder / "ratings.csv").write_text("id,labels,notes\n01,,\n")
    with pytest.raises(SystemExit, match="don't match"):
        rate.Sample(folder)


@pytest.fixture
def server(tmp_path):
    s = rate.Sample(_sample(tmp_path / "s", pairs=False))
    httpd = HTTPServer(("127.0.0.1", 0), rate.handler(s))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield s, f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def _get(url: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def _post(url: str, data) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=json.dumps(data).encode(), method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def test_server(server):
    s, base = server
    status, body = _get(base + "/")
    assert status == 200 and b"Calibration: t" in body
    status, body = _get(base + "/state")
    assert status == 200 and json.loads(body)["items"][0]["id"] == "01"
    assert _get(base + "/tables/01.png") == (200, b"\x89PNG01")
    # Only the page, the state and the renders; never the key
    for path in (
        "/key.json",
        "/tables/../key.json",
        "/tables/%2e%2e/key.json",
        "/ratings.csv",
        "/rate.html",
        "/tables/03.png",
    ):
        assert _get(base + path)[0] == 404, path

    assert _post(base + "/rate/01", {"hierarchy": "3"}) == (
        200,
        {
            "row": {"id": "01", **dict.fromkeys(DIMS, ""), "hierarchy": "3", "notes": ""},
            "done": False,
        },
    )
    assert _rows(s.folder)[0]["hierarchy"] == "3"
    assert _post(base + "/rate/01", {"hierarchy": "9"})[0] == 400
    assert _post(base + "/rate/99", {"hierarchy": "1"})[0] == 404
    assert _post(base + "/rate/01", ["x"])[0] == 400
