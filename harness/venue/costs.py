"""The face costs (VENUE_EVALS_PLAN.md §5, Q3): what each face costs in Claude tokens and in
render time, for each venue item's truth and for each face an agent delivered.

    uv run harness/venue/costs.py render runs/costs-<date>    # every truth as every face, timed
    uv run harness/venue/costs.py report runs/costs-<date>    # count the tokens, write results/

render runs GT in the venue env, as check_items.py does: each of the 30 truths (dev and test)
as every face in FACES, timed as the median of 5 warm runs (after one untimed run), into
runs/<run-id>/faces/<item>/. report counts Claude tokens with Anthropic's count_tokens
(claude-sonnet-5): a text as one text block, an image on the file as it was sent, with the
overhead of a one-token message taken off. The counts are cached in runs/<run-id>/tokens.json
by content hash, so a second report doesn't call the API. It counts:

    truths      every face of every truth, and a pipe table: the truth's cells as a model
                would write them, without GT's parts (no title, spanners or notes; the row
                groups as a first column)
    delivered   the face each trial of the final venue run delivered: the reply (terminal,
                text chat), the images sent and the reply (chat with images), table.html
                (email); report.docx in bytes only
    preference  each stimulus: the GT side's images and reply, the Markdown side's reply

and writes results/<run-id>/:

    faces.jsonl       per truth and face: tokens, bytes, render times, image size
    delivered.jsonl   per trial: each part's tokens and bytes, and the truth's face for its venue
    preference.jsonl  per item: each side's tokens
    summary.json      the ratios Q3 predicted (median and range over items), the delivered
                      faces per condition, arm and venue, and the trials' tokens and dollars
                      as chatlas recorded them
    summary.md        the same as tables
"""

import argparse
import base64
import hashlib
import io
import json
import os
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import load_dotenv
from PIL import Image

from harness import REPO, console, provenance
from harness.score.intent import Table
from harness.venue import conditions, corpus, preference, stimuli
from harness.venue import score as venue_score

MODEL = "claude-sonnet-5"
RUNS = 5
VENUE_RUN = REPO / "runs/venue-final-20261224"
PREFERENCE_RUN = REPO / "runs/preference-20261224"

# name: (file extension, the call, with `tbl` the truth and `path` the face's file)
FACES = {
    "markdown": ("md", "tbl.as_markdown()"),
    "text_box": ("txt", "tbl.as_text(width=100, color=False, box=True)"),
    "text_ascii": ("txt", "tbl.as_text(width=100, color=False, box=False)"),
    "html_full": ("html", "tbl.as_raw_html()"),
    "html_lean": ("html", "tbl.as_raw_html(css='lean')"),
    "html_inline": ("html", "tbl.as_raw_html(inline_css=True)"),
    "image_browser_z1": ("png", "tbl.as_image(engine='browser', zoom=1)"),
    "image_browser_z2": ("png", "tbl.as_image(engine='browser', zoom=2)"),
    "image_gridwell_z1": ("png", "tbl.as_image(engine='gridwell', zoom=1)"),
    "image_gridwell_z2": ("png", "tbl.as_image(engine='gridwell', zoom=2)"),
    "word": ("docx", "tbl.gtsave(path)"),
}
# Faces with no Claude token count: the API doesn't take Word files
BYTES_ONLY = ("docx",)

# Q3's predictions (§1): (face, the face it's a ratio to, the range predicted or None)
PREDICTIONS = [
    ("markdown", "pipe", (1.2, 1.6)),
    ("text_box", "pipe", (1.3, 2.1)),
    ("image_browser_z1", "markdown", None),
    ("image_gridwell_z1", "markdown", None),
]

# A delivered face's counterpart among the truth's faces: what GT gives for that venue by
# default (as_image() at zoom 2, from gridwell when there's no browser)
COUNTERPART = {
    "terminal": "text_box",
    "chat_text": "markdown",
    "chat_image": "image_browser_z2",
    "email": "html_inline",
    "word": "word",
}

# Run in the venue env, from the repo root: argv is truth.py, the output dir, the runs, FACES
_RENDER = """
import json, runpy, statistics, sys, time
from pathlib import Path
truth, out, runs, faces = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), json.loads(sys.argv[4])
tbl = runpy.run_path(truth)["gt_tbl"]
rec = {}
for name, (ext, call) in faces.items():
    path = out / f"{name}.{ext}"
    make = eval("lambda path: " + call, {"tbl": tbl})
    times = []
    try:
        for n in range(runs + 1):
            t0 = time.perf_counter()
            value = make(str(path))
            if n:
                times.append(time.perf_counter() - t0)
    except Exception as e:
        rec[name] = {"error": f"{type(e).__name__}: {e}"[:300]}
        continue
    size = None
    if isinstance(value, str):
        path.write_text(value, encoding="utf-8")
    elif hasattr(value, "data"):
        path.write_bytes(value.data)
        size = [value.width, value.height]
    rec[name] = {
        "file": path.name,
        "bytes": path.stat().st_size,
        "times_s": times,
        "median_s": statistics.median(times),
        "size": size,
    }
(out / "render.json").write_text(json.dumps(rec, indent=2))
"""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def items() -> list[corpus.Item]:
    return [corpus.load(i) for split in ("dev", "test") for i in corpus.ids(split)]


# ---- render ----


def render(run_dir: Path, runs: int = RUNS, only: list[str] | None = None) -> None:
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env.update(console.agent_env(conditions.VENUE))
    todo = [i for i in items() if not only or i.id in only]
    meta = {
        "runs": runs,
        "faces": FACES,
        "truths_sha256": {i.id: _sha256((i.dir / "truth.py").read_bytes()) for i in todo},
        "provenance": provenance.collect(conditions.VENUE),
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    for item in todo:
        out = run_dir / "faces" / item.id
        out.mkdir(parents=True, exist_ok=True)
        args = [str(item.dir / "truth.py"), str(out), str(runs), json.dumps(FACES)]
        proc = subprocess.run(
            [str(conditions.VENUE.python_bin), "-c", _RENDER, *args],
            cwd=REPO,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise SystemExit(f"{item.id}: rendering failed:\n{proc.stderr}")
        rec = json.loads((out / "render.json").read_text())
        times = [
            f"{f} " + ("FAILED" if "error" in r else f"{1000 * r['median_s']:.0f} ms")
            for f, r in rec.items()
        ]
        print(f"{item.id}: " + ", ".join(times))
    path = run_dir / "render.json"
    if only and path.is_file():
        old = json.loads(path.read_text())
        meta["truths_sha256"] = old["truths_sha256"] | meta["truths_sha256"]
    path.write_text(json.dumps(meta, indent=2) + "\n")


# ---- tokens ----


def media_type(data: bytes) -> str:
    return Image.MIME[Image.open(io.BytesIO(data)).format]


class Tokens:
    """Claude token counts by content hash, cached in a JSON file. want() each text or image,
    fetch() the ones not counted yet, then get() each, less the message's overhead."""

    def __init__(self, path: Path):
        self.path = path
        self.cache: dict[str, dict] = json.loads(path.read_text()) if path.is_file() else {}
        self.wanted: dict[str, tuple[str, bytes]] = {}

    @staticmethod
    def key(kind: str, data: bytes) -> str:
        return f"{MODEL}:{kind}:{_sha256(data)}"

    def want(self, kind: str, data: bytes) -> str:
        k = self.key(kind, data)
        self.wanted[k] = (kind, data)
        return k

    @staticmethod
    def _content(kind: str, data: bytes) -> list[dict]:
        if kind == "text":
            return [{"type": "text", "text": data.decode()}]
        source = {
            "type": "base64",
            "media_type": media_type(data),
            "data": base64.b64encode(data).decode(),
        }
        return [{"type": "image", "source": source}]

    def fetch(self, client, jobs: int = 4) -> None:
        # The overhead: a message of one one-token block, less that token
        self.wanted.setdefault(self.key("text", b"."), ("text", b"."))
        todo = {k: v for k, v in self.wanted.items() if k not in self.cache}

        def count(kv):
            k, (kind, data) = kv
            if kind == "text" and not data.strip():
                return k, {"tokens": None, "error": "empty"}
            try:
                n = client.messages.count_tokens(
                    model=MODEL, messages=[{"role": "user", "content": self._content(kind, data)}]
                ).input_tokens
                return k, {"tokens": n}
            except Exception as e:  # recorded, so the report lists it
                return k, {"tokens": None, "error": f"{type(e).__name__}: {e}"[:300]}

        with ThreadPoolExecutor(jobs) as pool:
            for n, (k, v) in enumerate(pool.map(count, todo.items()), 1):
                self.cache[k] = v
                if n % 50 == 0:
                    self.save()
        self.save()

    def save(self) -> None:
        self.path.write_text(json.dumps(self.cache, indent=1, sort_keys=True) + "\n")

    @property
    def overhead(self) -> int:
        return self.cache[self.key("text", b".")]["tokens"] - 1

    def get(self, key: str) -> int | None:
        n = self.cache.get(key, {}).get("tokens")
        return None if n is None else n - self.overhead

    def error(self, key: str) -> str | None:
        return self.cache.get(key, {}).get("error")


# ---- what's counted ----


def pipe_table(t: Table) -> str:
    """The truth's cells as a model would write them in a pipe table, without GT's parts: the
    stub first, then the visible columns, and the row groups as a first column."""
    cols = [c for c in t.columns if c.kind == "stub"] + [
        c for c in t.columns if c.kind == "default"
    ]
    header = [c.label for c in cols]
    rows = [[c.text[i] for c in cols] for i in range(t.n_rows)]
    if t.group_ids:
        group = next((c for c in t.columns if c.kind == "row_group"), None)
        header.insert(0, group.label if group else "")
        for row, gid in zip(rows, t.group_ids):
            row.insert(0, t.group_labels[gid])

    def line(cells):
        return "| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in cells) + " |"

    return "\n".join([line(header), "|" + "---|" * len(header), *map(line, rows)])


def delivered_parts(trial_dir: Path, trial: dict) -> list[dict]:
    """What a venue trial handed the person, as parts: {part, file, kind, data}. The kind is
    text, image or bytes (counted in bytes only). As the scorer reads it: the last turn that
    isn't the harness's (images_dropped's "didn't come through"), with the images sent by then;
    files as the trial left them."""
    venue, ws = trial["venue"], trial_dir / "workspace"
    shown = [r for r in trial.get("replies") or [] if r["kind"] != "condition"]
    text = shown[-1]["text"] if shown else trial.get("final_text")
    sent = shown[-1]["images_sent"] if shown else trial.get("images_sent")
    parts = []
    if venue == "chat_image":
        for name in sent or []:
            path = ws / "outbox" / name
            if path.is_file():
                parts.append({"part": "image", "file": name, "kind": "image"})
                parts[-1]["data"] = path.read_bytes()
    if venue in ("terminal", "chat_text", "chat_image") and text:
        parts.append({"part": "reply", "file": None, "kind": "text"})
        parts[-1]["data"] = text.encode()
    if venue in ("email", "word") and trial.get("delivered_exists"):
        path = ws / trial["delivered"]
        kind = "bytes" if path.suffix.lstrip(".") in BYTES_ONLY else "text"
        parts.append({"part": "file", "file": trial["delivered"], "kind": kind})
        parts[-1]["data"] = path.read_bytes()
    return parts


def trial_usage(trial: dict) -> dict:
    """A trial's API calls and tokens, from chatlas's get_tokens(): each user entry is a call
    whose input it counts (tokens_total; cache reads apart), each assistant entry its output."""
    users = [t for t in trial.get("tokens") or [] if t["role"] == "user"]
    out = [t for t in trial.get("tokens") or [] if t["role"] == "assistant"]
    return {
        "calls": len(users),
        "input": sum(t["tokens_total"] for t in users),
        "cache_reads": sum(t["tokens_cached"] for t in users),
        "output": sum(t["tokens_total"] for t in out),
        "cost_usd": trial.get("cost_usd"),
    }


def spread(values: list[float], predicted: tuple[float, float] | None = None) -> dict:
    """Median, quartiles and range over items, and how many fall in the predicted range."""
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return {"n": 0, "median": None}
    q = statistics.quantiles(vals, n=4, method="inclusive") if len(vals) > 1 else vals * 3
    out = {"n": len(vals), "median": statistics.median(vals), "q1": q[0], "q3": q[2]}
    out |= {"min": vals[0], "max": vals[-1]}
    if predicted:
        lo, hi = predicted
        out |= {"predicted": list(predicted), "within": sum(lo <= v <= hi for v in vals)}
    return out


def _ratio(a: float | None, b: float | None) -> float | None:
    return None if a is None or not b else a / b


# ---- report ----


def _trials(venue_run: Path) -> list[tuple[Path, dict]]:
    return [
        (p.parent, json.loads(p.read_text()))
        for p in sorted(venue_run.glob("venue/*/*/*/r*/trial.json"))
    ]


def _stimuli(preference_run: Path) -> dict[str, dict[str, Path]]:
    out: dict[str, dict[str, Path]] = {}
    for cond in stimuli.CONDITIONS:
        for item_dir in sorted((preference_run / "preference" / cond).glob("*/")):
            if a := stimuli.stimulus(item_dir):
                out.setdefault(item_dir.name, {})[cond] = a
    return out


def collect(run_dir: Path, venue_run: Path, preference_run: Path, client=None) -> dict:
    """Count every face (calling the API only for counts not cached) and gather the records."""
    tokens = Tokens(run_dir / "tokens.json")
    meta = json.loads((run_dir / "render.json").read_text())
    found, failures = [], []
    if meta["provenance"]["repo_dirty"]:
        found.append("the faces were rendered from a dirty tree")

    faces = []
    for item in items():
        rec = json.loads((run_dir / "faces" / item.id / "render.json").read_text())
        if meta["truths_sha256"].get(item.id) != _sha256((item.dir / "truth.py").read_bytes()):
            found.append(f"{item.id}: the truth changed after its faces were rendered")
        t = venue_score.truth(item)
        pipe = pipe_table(t).encode()
        base = {"item": item.id, "split": item.split, "venue": item.venue, "rows": t.n_rows}
        base["groups"] = bool(t.group_ids)
        faces.append(base | {"face": "pipe", "bytes": len(pipe), "key": tokens.want("text", pipe)})
        for name, r in rec.items():
            if "error" in r:
                failures.append({"item": item.id, "face": name, "error": r["error"]})
                faces.append(base | {"face": name, "bytes": None, "median_s": None, **r})
                faces[-1]["key"] = None
                continue
            ext = FACES[name][0]
            data = (run_dir / "faces" / item.id / r["file"]).read_bytes()
            key = None
            if ext not in BYTES_ONLY:
                key = tokens.want("image" if ext == "png" else "text", data)
            faces.append(base | {"face": name, **r, "key": key})

    delivered = []
    for trial_dir, trial in _trials(venue_run):
        label = str(trial_dir.relative_to(venue_run / "venue"))
        parts = delivered_parts(trial_dir, trial)
        for p in parts:
            p["bytes"] = len(p["data"])
            if p["kind"] == "image":
                p["size"] = list(Image.open(io.BytesIO(p["data"])).size)
            p["key"] = tokens.want(p["kind"], p["data"]) if p["kind"] != "bytes" else None
            del p["data"]
        delivered.append(
            {"trial": label, "condition": trial["condition"], "arm": trial["arm"]}
            | {"item": trial["prompt_id"], "venue": trial["venue"], "parts": parts}
            | {"usage": trial_usage(trial)}
        )

    pref = []
    strata = {i.id: i.stratum for i in preference.load_all()}
    for item_id, sides in sorted(_stimuli(preference_run).items()):
        row = {"item": item_id, "stratum": strata.get(item_id)}
        for cond, attempt in sorted(sides.items()):
            text, images = stimuli.reply(attempt)
            trial = json.loads((attempt / "trial.json").read_text())
            row[cond] = {
                "attempt": attempt.name,
                "reply_key": tokens.want("text", text.encode()) if text.strip() else None,
                "image_keys": [tokens.want("image", p.read_bytes()) for p in images],
                "usage": trial_usage(trial),
            }
        pref.append(row)

    missing = [k for k in tokens.wanted if k not in tokens.cache]
    if missing:
        if client is None:
            import anthropic

            load_dotenv(REPO / ".env")
            client = anthropic.Anthropic(max_retries=8)
        print(f"counting {len(missing)} texts and images ...")
        tokens.fetch(client)

    def resolve(key):
        if key is None:
            return None
        if (err := tokens.error(key)) and err != "empty":
            found.append(f"a count failed ({err})")
        return tokens.get(key)

    for f in faces:
        f["tokens"] = resolve(f.pop("key"))
    for d in delivered:
        for p in d["parts"]:
            p["tokens"] = resolve(p.pop("key"))
    for row in pref:
        for cond in stimuli.CONDITIONS:
            if side := row.get(cond):
                side["reply_tokens"] = resolve(side.pop("reply_key"))
                side["image_tokens"] = [resolve(k) for k in side.pop("image_keys")]
    return {
        "meta": meta,
        "overhead": tokens.overhead,
        "faces": faces,
        "delivered": delivered,
        "preference": pref,
        "failures": failures,
        "problems": sorted(set(found)),
    }


def _sum(values: list[int | None]) -> int | None:
    return None if any(v is None for v in values) else sum(values)


def summarize(data: dict) -> dict:
    by_item: dict[str, dict[str, dict]] = {}
    for f in data["faces"]:
        by_item.setdefault(f["item"], {})[f["face"]] = f

    def ratios(face: str, to: str, groups: bool | None = None) -> list[float | None]:
        return [
            _ratio(fs[face]["tokens"], fs[to]["tokens"])
            for fs in by_item.values()
            if groups is None or fs["pipe"].get("groups") == groups
        ]

    names = ["pipe", *FACES]
    truths = {}
    for name in names:
        rows = [fs[name] for fs in by_item.values()]
        truths[name] = {
            "tokens": spread([r["tokens"] for r in rows]),
            "bytes": spread([r["bytes"] for r in rows]),
            "median_s": spread([r.get("median_s") for r in rows]),
            "vs_pipe": spread(ratios(name, "pipe")),
        }
    predictions = []
    for face, to, rng in PREDICTIONS:
        p = {"face": face, "to": to, **spread(ratios(face, to), rng)}
        # Exploratory: the pipe table carries row groups as a column, which GT's faces don't
        p["by_groups"] = {
            k: spread(ratios(face, to, g), rng) for k, g in (("groups", True), ("none", False))
        }
        predictions.append(p)

    # Delivered faces: per condition, arm and venue, the face's tokens (images and reply apart
    # for chat with images), and the ratio to the truth's counterpart, trial by trial
    groups: dict[tuple, list[dict]] = {}
    for d in data["delivered"]:
        groups.setdefault((d["condition"], d["arm"], d["venue"]), []).append(d)
    delivered = []
    for (cond, arm, venue), ds in sorted(groups.items()):
        row = {"condition": cond, "arm": arm, "venue": venue, "trials": len(ds)}
        for part, counterpart in _venue_parts(venue, cond):
            unit = "bytes" if FACES[counterpart][0] in BYTES_ONLY else "tokens"
            vals, rel = [], []
            for d in ds:
                if ps := [p for p in d["parts"] if p["part"] == part]:
                    v = _sum([p[unit] for p in ps])
                    vals.append(v)
                    rel.append(_ratio(v, by_item[d["item"]][counterpart][unit]))
            row[part] = {"counterpart": counterpart, "unit": unit, "delivered": len(vals)}
            row[part] |= {"value": spread(vals), "vs_counterpart": spread(rel)}
        delivered.append(row)

    # Preference: each side's tokens per item, and GT / Markdown
    pref = {}
    for s in ("all", *preference.STRATA):
        rows = [r for r in data["preference"] if s == "all" or r["stratum"] == s]
        rows = [r for r in rows if "gt" in r and "markdown" in r]
        gt_images = [_sum(r["gt"]["image_tokens"]) for r in rows]
        gt_all = [_sum([*r["gt"]["image_tokens"], r["gt"]["reply_tokens"]]) for r in rows]
        md = [r["markdown"]["reply_tokens"] for r in rows]
        pref[s] = {
            "items": len(rows),
            "gt_images": spread(gt_images),
            "gt_reply": spread([r["gt"]["reply_tokens"] for r in rows]),
            "gt_total": spread(gt_all),
            "markdown": spread(md),
            "gt_total_vs_markdown": spread([_ratio(a, b) for a, b in zip(gt_all, md)]),
            "gt_images_vs_markdown": spread([_ratio(a, b) for a, b in zip(gt_images, md)]),
        }

    # The trials' usage, as chatlas recorded it
    usage: dict[str, dict] = {}
    for d in data["delivered"]:
        usage.setdefault(f"venue/{d['condition']}/{d['arm']}", []).append(d["usage"])
    for row in data["preference"]:
        for cond in stimuli.CONDITIONS:
            if side := row.get(cond):
                usage.setdefault(f"preference/{cond}", []).append(side["usage"])
    trials = {
        k: {"trials": len(us)}
        | {m: spread([u[m] for u in us]) for m in ("calls", "input", "cache_reads", "output")}
        | {"cost_usd": sum(u["cost_usd"] or 0 for u in us)}
        for k, us in usage.items()
    }
    return {
        "items": len(by_item),
        "truths": truths,
        "predictions": predictions,
        "delivered": delivered,
        "preference": pref,
        "trials": trials,
    }


def _venue_parts(venue: str, condition: str) -> list[tuple[str, str]]:
    if venue == "chat_image":
        image = "image_gridwell_z2" if condition == "no_browser" else COUNTERPART[venue]
        return [("image", image), ("reply", "markdown")]
    if venue in ("email", "word"):
        return [("file", COUNTERPART[venue])]
    return [("reply", COUNTERPART[venue])]


def _n(x: float | None, digits: int = 0) -> str:
    return "–" if x is None else f"{x:,.{digits}f}"


def _x(cell: dict | None) -> str:
    """A ratio's median, with its range."""
    if not cell or cell.get("median") is None:
        return "–"
    return f"{cell['median']:.2f}× ({cell['min']:.2f}–{cell['max']:.2f})"


def markdown(summary: dict, data: dict, run: str) -> str:
    meta = data["meta"]
    pkgs = meta["provenance"]["agent"]["packages"]
    lines = [
        f"# Face costs ({run})",
        "",
        f"Claude tokens from Anthropic's `count_tokens` ({MODEL}), less the "
        f"{data['overhead']}-token message overhead; images counted on the PNGs as sent. Render "
        f"times are the median of {meta['runs']} warm runs, in the venue env (great-tables "
        f"{pkgs.get('great-tables')}, gridwell {pkgs.get('gridwell')}, nokap {pkgs.get('nokap')}; "
        f"{meta['provenance']['agent'].get('chrome_version')}). Medians over the "
        f"{summary['items']} venue truths, with the range in parentheses.",
        "",
        "## Q3's predictions",
        "",
        "| Face | Ratio to | Predicted | Median (range) | Items in the range |",
        "|---|---|---|---|---|",
    ]
    for p in summary["predictions"]:
        rng = p.get("predicted")
        predicted = f"{rng[0]}–{rng[1]}×" if rng else "about 1×"
        within = f"{p['within']} of {p['n']}" if rng else "–"
        lines.append(f"| {p['face']} | {p['to']} | {predicted} | {_x(p)} | {within} |")
    lines += [
        "",
        "The pipe table is the truth's cells as a model would write them, without GT's parts: "
        "no title, spanners or notes, and the row groups as a first column (GT's faces give "
        "them as rows).",
        "",
        "Exploratory: the same ratios to the pipe table, by whether the truth has row groups.",
        "",
        "| Face | With row groups | Items in the range | Without | Items in the range |",
        "|---|---|---|---|---|",
    ]
    for p in summary["predictions"]:
        if p["to"] != "pipe":
            continue
        g, none = p["by_groups"]["groups"], p["by_groups"]["none"]
        lines.append(
            f"| {p['face']} | {_x(g)} | {g.get('within', '–')} of {g['n']} | {_x(none)} | "
            f"{none.get('within', '–')} of {none['n']} |"
        )
    lines += [
        "",
        "## Each truth as every face",
        "",
        "| Face | Tokens | Ratio to the pipe table | Bytes | Render time (ms) |",
        "|---|---|---|---|---|",
    ]
    for name, t in summary["truths"].items():
        ms = t["median_s"]
        time = "–" if ms["median"] is None else _n(1000 * ms["median"], 1)
        lines.append(
            f"| {name} | {_n(t['tokens']['median'])} | {_x(t['vs_pipe'])} | "
            f"{_n(t['bytes']['median'])} | {time} |"
        )
    lines += [
        "",
        "Word files have no token count; the HTML faces are `as_raw_html()` with GT's full "
        "stylesheet, the lean one, and inline CSS (the email face).",
    ]
    if data["failures"]:
        lines += [
            "",
            "The pinned GT couldn't draw these faces, so they're left out of the medians above:",
            "",
        ]
        lines += [f"- {f['item']}: {f['face']} ({f['error']})" for f in data["failures"]]
    columns = [
        ("terminal", "reply"),
        ("chat_text", "reply"),
        ("chat_image", "image"),
        ("chat_image", "reply"),
        ("email", "file"),
        ("word", "file"),
    ]
    lines += [
        "",
        "## Delivered faces (final venue run)",
        "",
        "Per trial, the tokens of what the person got (bytes for Word), and in parentheses its "
        "ratio to the truth's face for that venue: GT's default, `as_text()`, `as_markdown()`, "
        "`as_image()` at zoom 2 (from the browser, or from gridwell with no browser), "
        "inline-CSS HTML and `gtsave()` to Word. Medians over the trials that delivered that "
        "part; summary.json has the ranges and counts. As the scorer reads a trial, the reply "
        "and images are those of the last turn before any images_dropped \"didn't come "
        'through", and the files are as the trial left them.',
        "",
        "| Condition | Arm | Terminal | Text chat | Chat image | Chat image reply | Email "
        "| Word (bytes) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    cells: dict[tuple[str, str], dict] = {}
    for row in summary["delivered"]:
        for part, _ in _venue_parts(row["venue"], row["condition"]):
            cells.setdefault((row["condition"], row["arm"]), {})[(row["venue"], part)] = row[part]
    order = sorted(cells, key=lambda k: (k[0] != "standard", k[0], k[1]))
    for cond, arm in order:
        out = []
        for col in columns:
            cell = cells[(cond, arm)].get(col)
            if not cell or cell["value"]["median"] is None:
                out.append("–")
                continue
            r = cell["vs_counterpart"]["median"]
            out.append(f"{_n(cell['value']['median'])}" + ("" if r is None else f" ({r:.2f}×)"))
        lines.append(f"| {cond} | {arm} | " + " | ".join(out) + " |")
    lines += [
        "",
        "## Preference stimuli",
        "",
        "Tokens per item: the GT side's images and reply, and the Markdown side's reply.",
        "",
        "| Items | n | GT images | GT reply | GT total | Markdown | GT total / Markdown "
        "| GT images / Markdown |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s, p in summary["preference"].items():
        lines.append(
            f"| {s} | {p['items']} | {_n(p['gt_images']['median'])} | "
            f"{_n(p['gt_reply']['median'])} | {_n(p['gt_total']['median'])} | "
            f"{_n(p['markdown']['median'])} | {_x(p['gt_total_vs_markdown'])} | "
            f"{_x(p['gt_images_vs_markdown'])} |"
        )
    lines += [
        "",
        "## Trials",
        "",
        "As chatlas recorded them: medians per trial (input is uncached input; cache reads "
        "apart), and the total cost. The preference rows are the stimuli only.",
        "",
        "| Trials | n | API calls | Input | Cache reads | Output | Cost |",
        "|---|---|---|---|---|---|---|",
    ]
    for k, t in summary["trials"].items():
        lines.append(
            f"| {k} | {t['trials']} | {_n(t['calls']['median'])} | {_n(t['input']['median'])} | "
            f"{_n(t['cache_reads']['median'])} | {_n(t['output']['median'])} | "
            f"${t['cost_usd']:.2f} |"
        )
    lines += ["", "## Problems", ""] + ([f"- {p}" for p in data["problems"]] or ["None."])
    return "\n".join(lines) + "\n"


def report(run_dir: Path, venue_run: Path, preference_run: Path, client=None, out=None) -> str:
    data = collect(run_dir, venue_run, preference_run, client)
    summary = summarize(data)
    out = out or REPO / "results" / run_dir.name
    out.mkdir(parents=True, exist_ok=True)
    for name in ("faces", "delivered", "preference"):
        with (out / f"{name}.jsonl").open("w") as f:
            for rec in data[name]:
                f.write(json.dumps(rec) + "\n")
    meta = {k: v for k, v in data["meta"].items() if k != "faces"}
    rel = {"venue_run": venue_run.name, "preference_run": preference_run.name}
    (out / "summary.json").write_text(
        json.dumps(
            {"summary": summary, "render": meta, "overhead": data["overhead"]}
            | rel
            | {"failures": data["failures"], "problems": data["problems"]},
            indent=2,
        )
        + "\n"
    )
    md = markdown(summary, data, run_dir.name)
    (out / "summary.md").write_text(md)
    return md


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=("render", "report"))
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--item", nargs="+", help="render these items only")
    ap.add_argument("--runs", type=int, default=RUNS, help="timed runs per face")
    ap.add_argument("--venue-run", type=Path, default=VENUE_RUN)
    ap.add_argument("--preference-run", type=Path, default=PREFERENCE_RUN)
    a = ap.parse_args()
    run_dir = a.run_dir.resolve()
    if a.command == "render":
        render(run_dir, a.runs, a.item)
    else:
        print(report(run_dir, a.venue_run.resolve(), a.preference_run.resolve()))


if __name__ == "__main__":
    main()
