"""Rate a calibration sample in the browser (plan §6): one table (or pair) at a time, with its
request, data summary and the rubric, and inputs for each score. Every answer is saved into
the sample's ratings.csv as it's given, so you can stop and come back.

    uv run harness/rate.py calibration/pilot
    uv run harness/rate.py calibration/pilot-pairs --port 8766
    uv run harness/rate.py calibration/preference

A sample is of tables (a 1-5 score per dimension), of pairs (a verdict), or, like the venue
study's preference sample (harness/venue/stimuli.py), of pairs with both: a verdict and each
side's scores (A_clarity, B_clarity, ...). A pair's two images are always drawn at the same
scale, and side by side when the pair also has scores.

It serves only what rate.html shows, the renders in tables/ and ratings.csv; never key.json.
The page is at http://127.0.0.1:<port>/ and only on this machine. Keys: 1-5 score the selected
dimension and move to the next one; A, B and T give a pair's verdict; N or → is the next table,
P or ← the previous, U the next one not done; Tab leaves the notes box.
"""

import argparse
import csv
import html
import json
import os
import re
import sys
import tempfile
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SECTION = re.compile(r"<section><h2>(\w+)</h2>(.*?)</section>", re.S)
RUBRIC = re.compile(r"<summary>Rubric</summary><pre>(.*?)</pre>", re.S)
PNG = re.compile(r"/tables/(\w+\.png)")
SCORES = {"", "1", "2", "3", "4", "5"}
VERDICTS = {"", "A", "B", "tie"}


class Sample:
    """A calibration folder: its items from rate.html and its ratings.csv."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.csv = folder / "ratings.csv"
        page = (folder / "rate.html").read_text()
        self.title = html.unescape(re.search(r"<h1>(.*?)</h1>", page)[1])
        self.rubric = RUBRIC.search(page)[1]
        self.items = {bid: body for bid, body in SECTION.findall(page)}
        with self.csv.open(newline="") as f:
            reader = csv.DictReader(f)
            self.fields = list(reader.fieldnames or [])
            self.rows = {row["id"]: row for row in reader}
        self.pairs = "verdict" in self.fields
        self.dimensions = [f for f in self.fields if f not in ("id", "notes", "verdict")]
        if set(self.rows) != set(self.items):
            raise SystemExit(f"{folder}: ratings.csv's ids don't match rate.html's")
        self.lock = threading.Lock()

    def done(self, row: dict) -> bool:
        if self.pairs and row["verdict"] not in ("A", "B", "tie"):
            return False
        return all(row[d] in SCORES - {""} for d in self.dimensions)

    def update(self, bid: str, changes: dict) -> dict:
        if bid not in self.rows:
            raise KeyError(bid)
        allowed = {"notes": None, "verdict": VERDICTS} if self.pairs else {"notes": None}
        allowed |= {d: SCORES for d in self.dimensions}
        for field, value in changes.items():
            if field not in allowed or not isinstance(value, str):
                raise ValueError(f"can't set {field!r}")
            if allowed[field] is not None and value not in allowed[field]:
                raise ValueError(f"{field} can't be {value!r}")
        with self.lock:
            self.rows[bid].update(changes)
            self.write()
        return self.rows[bid]

    def write(self) -> None:
        # Written whole, then swapped in, so a crash never leaves half a file
        fd, tmp = tempfile.mkstemp(dir=self.folder, prefix=".ratings-", suffix=".csv")
        with os.fdopen(fd, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=self.fields)
            w.writeheader()
            w.writerows(self.rows.values())
        os.replace(tmp, self.csv)

    def state(self) -> dict:
        return {
            "title": self.title,
            "pairs": self.pairs,
            "dimensions": self.dimensions,
            "items": [
                {"id": bid, "html": self.items[bid], "row": self.rows[bid]} for bid in self.rows
            ],
            "csv": str(self.csv),
        }


def handler(sample: Sample) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def send(self, status: int, body: bytes, kind: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def json(self, status: int, data) -> None:
            self.send(status, json.dumps(data).encode(), "application/json")

        def do_GET(self) -> None:
            path = self.path.split("?")[0]
            if path == "/":
                self.send(HTTPStatus.OK, page(sample).encode(), "text/html; charset=utf-8")
            elif path == "/state":
                self.json(HTTPStatus.OK, sample.state())
            elif (m := PNG.fullmatch(path)) and (file := sample.folder / "tables" / m[1]).is_file():
                self.send(HTTPStatus.OK, file.read_bytes(), "image/png")
            else:
                self.send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")

        def do_POST(self) -> None:
            m = re.fullmatch(r"/rate/(\w+)", self.path)
            try:
                if not m:
                    raise KeyError(self.path)
                length = int(self.headers.get("Content-Length", 0))
                changes = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(changes, dict):
                    raise ValueError("expected an object")
                row = sample.update(m[1], changes)
            except KeyError:
                self.json(HTTPStatus.NOT_FOUND, {"error": "no such table"})
            except ValueError as e:
                self.json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            else:
                self.json(HTTPStatus.OK, {"row": row, "done": sample.done(row)})

        def log_message(self, *args) -> None:
            pass

    return Handler


def page(sample: Sample) -> str:
    return PAGE.replace("{{title}}", html.escape(sample.title)).replace("{{rubric}}", sample.rubric)


PAGE = """<!doctype html><meta charset='utf-8'><title>{{title}}</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;display:flex;height:100vh}
main{flex:1;overflow:auto;padding:1em 2em}
aside{width:380px;border-left:1px solid #ddd;overflow:auto;padding:1em;background:#fafafa}
pre{white-space:pre-wrap;background:#f3f3f3;padding:.8em;font-size:13px}
img{max-width:100%;border:1px solid #ddd;display:block}
.pair.side{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:1em}
nav{display:flex;flex-wrap:wrap;gap:3px;margin:.5em 0}
nav button{width:2.4em;padding:2px;border:1px solid #bbb;background:#fff;cursor:pointer}
nav button.done{background:#c8e6c9}nav button.cur{outline:2px solid #1565c0}
.dim{margin:.6em 0;padding:.4em;border-radius:4px}.dim.sel{background:#e3f2fd}
.dim b{display:block;margin-bottom:.2em}
.opts button{width:2.6em;height:2em;margin-right:3px;border:1px solid #999;background:#fff;
 cursor:pointer;font-size:15px}
.opts button.on{background:#1565c0;color:#fff;border-color:#1565c0}
.opts button.wide{width:auto;padding:0 .6em}
.pair img{max-width:none}
textarea{width:100%;height:6em;box-sizing:border-box}
#status{font-size:13px;color:#555;min-height:1.2em}
.bar{display:flex;gap:.5em;margin:.8em 0}
.keys{font-size:12px;color:#666}
#finished{background:#c8e6c9;padding:.6em;border-radius:4px;display:none}
</style>
<main>
  <h1 style="margin-top:0">{{title}}</h1>
  <h2 id="heading"></h2>
  <div id="item"></div>
</main>
<aside>
  <div id="progress"></div>
  <nav id="nav"></nav>
  <div id="finished"></div>
  <div id="inputs"></div>
  <b>Notes</b><textarea id="notes"></textarea>
  <div id="status"></div>
  <div class="bar">
    <button id="prev">← Previous</button><button id="next">Next →</button>
    <button id="undone">Next not done</button>
  </div>
  <label id="sidewrap" style="display:none"><input type="checkbox" id="side"> Pair side by side</label>
  <p class="keys" id="keys"></p>
  <details><summary>Rubric</summary><pre>{{rubric}}</pre></details>
</aside>
<script>
let S, cur = 0, sel = 0;
const $ = id => document.getElementById(id);
const done = r => (!S.pairs || ["A","B","tie"].includes(r.verdict))
  && S.dimensions.every(d => /^[1-5]$/.test(r[d]));
// A pair with scores too: "tie" is shown as no preference, and the pair is side by side
const both = () => S.pairs && S.dimensions.length > 0;

async function save(changes) {
  const it = S.items[cur];
  Object.assign(it.row, changes);
  $("status").textContent = "Saving…";
  const res = await fetch("/rate/" + it.id, {method: "POST", body: JSON.stringify(changes)});
  const out = await res.json();
  if (!res.ok) { $("status").textContent = "Not saved: " + out.error; return; }
  it.row = out.row;
  $("status").textContent = "Saved " + it.id;
  sidebar();
}

function show(i) {
  cur = (i + S.items.length) % S.items.length; sel = 0;
  const it = S.items[cur];
  $("heading").textContent = (S.pairs ? "Pair " : "Table ") + it.id;
  $("item").innerHTML = it.html.replaceAll("src='tables/", "src='/tables/");
  if (S.pairs) {
    const wrap = document.createElement("div");
    wrap.className = "pair" + ($("side").checked ? " side" : "");
    $("item").querySelectorAll("h3").forEach(h => {
      const img = h.nextElementSibling, d = document.createElement("div");
      d.append(h, img); wrap.append(d);
    });
    // Each table's heading and image, moved after the request
    $("item").append(wrap);
    scale(wrap);
  }
  $("notes").value = it.row.notes || "";
  $("status").textContent = "";
  document.querySelector("main").scrollTop = 0;
  sidebar();
}

// Both of a pair's images at one scale: the wider fits its column, and neither is enlarged
function scale(wrap) {
  const imgs = [...wrap.querySelectorAll("img")];
  const fit = () => {
    if (!imgs.every(i => i.complete && i.naturalWidth)) return;
    const col = wrap.firstElementChild.clientWidth;
    const k = Math.min(1, col / Math.max(...imgs.map(i => i.naturalWidth)));
    imgs.forEach(i => { i.style.width = i.naturalWidth * k + "px"; });
  };
  imgs.forEach(i => i.addEventListener("load", fit));
  fit();
}
window.addEventListener("resize", () => {
  const wrap = document.querySelector(".pair");
  if (wrap) scale(wrap);
});

function sidebar() {
  const it = S.items[cur], n = S.items.filter(x => done(x.row)).length;
  $("progress").innerHTML = `<b>${n} of ${S.items.length} done</b>`;
  $("nav").innerHTML = "";
  S.items.forEach((x, i) => {
    const b = document.createElement("button");
    b.textContent = x.id;
    b.className = (done(x.row) ? "done " : "") + (i === cur ? "cur" : "");
    b.onclick = () => show(i);
    $("nav").append(b);
  });
  const fin = $("finished");
  fin.style.display = n === S.items.length ? "block" : "none";
  fin.textContent = `All done. The ratings are in ${S.csv}`;
  $("inputs").innerHTML = "";
  const input = (d, values, k) => {
    const div = document.createElement("div");
    div.className = "dim" + (k === sel ? " sel" : "");
    div.innerHTML = `<b>${d.replace("_", " ")}</b>`;
    const opts = document.createElement("div"); opts.className = "opts";
    values.forEach(v => {
      const b = document.createElement("button");
      b.textContent = v === "tie" && both() ? "no preference" : v;
      b.className = (it.row[d] === v ? "on " : "") + (b.textContent.length > 3 ? "wide" : "");
      b.onclick = () => { if (k >= 0) sel = k; save({[d]: it.row[d] === v ? "" : v}); };
      opts.append(b);
    });
    div.append(opts);
    if (k >= 0) div.onclick = e => {
      if (e.target === div || e.target.tagName === "B") { sel = k; sidebar(); }
    };
    $("inputs").append(div);
  };
  if (S.pairs) input("verdict", ["A","B","tie"], -1);
  S.dimensions.forEach((d, k) => input(d, ["1","2","3","4","5"], k));
}

function nextUndone() {
  for (let k = 1; k <= S.items.length; k++) {
    const i = (cur + k) % S.items.length;
    if (!done(S.items[i].row)) return show(i);
  }
}

document.addEventListener("keydown", e => {
  if (e.target.tagName === "TEXTAREA" || e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key.toLowerCase();
  if (S.dimensions.length && /^[1-5]$/.test(k)) {
    save({[S.dimensions[sel]]: k}); sel = Math.min(sel + 1, S.dimensions.length - 1); sidebar();
  } else if (S.pairs && ["a","b","t"].includes(k)) {
    save({verdict: k === "t" ? "tie" : k.toUpperCase()});
  } else if (S.dimensions.length && (k === "arrowdown" || k === "arrowup")) {
    sel = Math.max(0, Math.min(S.dimensions.length - 1, sel + (k === "arrowdown" ? 1 : -1)));
    sidebar();
  } else if (k === "n" || k === "arrowright") show(cur + 1);
  else if (k === "p" || k === "arrowleft") show(cur - 1);
  else if (k === "u") nextUndone();
  else return;
  e.preventDefault();
});

$("notes").addEventListener("change", () => save({notes: $("notes").value}));
$("prev").onclick = () => show(cur - 1);
$("next").onclick = () => show(cur + 1);
$("undone").onclick = nextUndone;
$("side").onchange = () => show(cur);

fetch("/state").then(r => r.json()).then(s => {
  S = s;
  $("sidewrap").style.display = S.pairs ? "block" : "none";
  $("side").checked = both();
  $("keys").textContent = "Keys: " + [
    S.pairs && (both() ? "A, B, T (no preference) give the verdict"
      : "A, B, T (tie) give the verdict"),
    S.dimensions.length && "1–5 score the highlighted dimension and move down · "
      + "↑/↓ choose a dimension",
    "N/→ next · P/← previous · U next not done",
  ].filter(Boolean).join(" · ");
  const first = S.items.findIndex(x => !done(x.row));
  show(first < 0 ? 0 : first);
});
</script>
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("dir", type=Path, help="a calibration sample: calibration/<name>")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser")
    args = parser.parse_args()
    folder = args.dir.resolve()
    if not (folder / "rate.html").is_file() or not (folder / "ratings.csv").is_file():
        raise SystemExit(f"{args.dir} isn't a calibration sample (no rate.html and ratings.csv)")
    sample = Sample(folder)
    server = HTTPServer(("127.0.0.1", args.port), handler(sample))
    url = f"http://127.0.0.1:{args.port}/"
    n = sum(sample.done(r) for r in sample.rows.values())
    print(f"{sample.title}: {n} of {len(sample.rows)} done. Rating at {url} (Ctrl-C to stop)")
    print(f"Answers are saved to {sample.csv} as you go.")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    n = sum(sample.done(r) for r in sample.rows.values())
    print(f"\n{n} of {len(sample.rows)} done.", file=sys.stderr)


if __name__ == "__main__":
    main()
