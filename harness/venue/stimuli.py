"""The preference study's stimuli (VENUE_EVALS_PLAN.md §4.1) and its rating sample (§4.2).

    uv run harness/venue/stimuli.py generate --run-id <run-id> [--condition gt] [--item ID ...]
    uv run harness/venue/stimuli.py render runs/<run-id>
    uv run harness/venue/stimuli.py sample runs/<run-id> --seed N [--name preference]

`generate` makes each item's reply in each condition, both from the same message
(preference.Item.message()):

    gt        a venue trial (harness/venue/trial.py) in the frozen skill_injected arm and the
              standard condition, with GT_VENUE added to the end of its system prompt
    markdown  one turn of Sonnet 5 with no tools and MARKDOWN as its system prompt

Each attempt goes to runs/<run-id>/preference/<condition>/<item>/a<n>/. The stimulus is the
first attempt that completes (§4.1): one that ends in an error (the harness's or the API's,
or a budget or time limit) is kept, and the item is run again, up to --attempts. Re-using a
--run-id skips the items that have a stimulus.

`render` shows each stimulus the way a chat shows it, in a column 720 px wide with a light
stylesheet: the GT side is its sent images (at their pixel size, no wider than the column)
then its final reply, and the Markdown side its reply. Both replies go through multimark.
nokap captures the page at zoom 2, so both sides are at the same scale (a §4.1
clarification, 2026-12-24: a PNG doesn't record the zoom it was made at). A table wider than
the column widens it, rather than being cut off. Each item's dir gets stimulus.html and
stimulus.png.

`sample` writes calibration/<name>/ for harness/rate.py: the 48 pairs in an order drawn from
--seed, each pair's sides drawn from it too, under ids that say nothing of the item.

    rate.html     the question and rating scale, then each request with its two replies
    ratings.csv   per pair, a verdict (A, B or tie, which is no preference) and each side's
                  1-5 clarity, trust and attractiveness, and optional notes
    tables/       <id>A.png and <id>B.png
    key.json      each id's item and which side is GT. Don't open it until the ratings are in.
"""

import argparse
import asyncio
import base64
import csv
import dataclasses
import hashlib
import html
import json
import random
import re
import shutil
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import multimark
import nokap
from chatlas import ChatAnthropic
from dotenv import load_dotenv

from harness import REPO, provenance
from harness.trial import Settings
from harness.venue import arms, conditions, corpus, preference, trial

CONDITIONS = ("gt", "markdown")
GT_ARM = "skill_injected"
CALIBRATION = REPO / "calibration"

# Harness text (reviewed by Rich before the stimuli are made). The request doesn't say how the
# reply reaches the person, since both conditions send the same one, so each system prompt does.
GT_VENUE = (
    "\nThe person you're helping reads your reply in a chat app that shows the images you "
    "send. Send them the table they ask for as an image.\n"
)
MARKDOWN = (
    "You are a data assistant. The person you're helping reads your reply in a chat app that "
    "renders Markdown. Reply in Markdown, and give the table they ask for as a Markdown table, "
    "not as code that would make it. You can't run code or use tools.\n"
)
RUBRIC = """\
For each pair: which would you rather get as the reply? A, B, or no preference (tie).

Then rate each side from 1 (worst) to 5 (best):

  clarity          I can find what I need.
  trust            I'd rely on these numbers.
  attractiveness   How good it looks.

The sides are drawn at random for each pair. The request's data is under "Data".
"""
DIMENSIONS = ("clarity", "trust", "attractiveness")

COLUMN_PX = 720
PADDING_PX = 24
ZOOM = 2
EXTENSIONS = ("table", "strikethrough", "autolink", "tasklist")
# A neutral, light chat column. The reply's box is at least the column wide; its text is held
# to the column, and a table that can't fit widens the box (a host would scroll it).
STYLE = f"""
body{{margin:0;padding:{PADDING_PX}px;display:inline-block;background:#fff;color:#1f2328;
 font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
.reply{{display:inline-block;min-width:{COLUMN_PX}px}}
.reply>*{{max-width:{COLUMN_PX}px}}.reply>table{{max-width:none}}
.reply>:first-child{{margin-top:0}}.reply>:last-child{{margin-bottom:0}}
img{{display:block;max-width:{COLUMN_PX}px;height:auto;margin:0 0 1em}}
table{{border-collapse:collapse;margin:1em 0}}
th,td{{border:1px solid #d0d7de;padding:6px 12px}}th{{background:#f6f8fa;font-weight:600}}
code{{font:.875em/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;background:#f6f8fa;
 padding:.1em .3em;border-radius:4px}}
pre{{background:#f6f8fa;padding:12px;border-radius:6px;overflow:auto}}
pre code{{background:none;padding:0}}
blockquote{{margin:1em 0;padding:0 1em;color:#59636e;border-left:4px solid #d0d7de}}
hr{{border:0;border-top:1px solid #d0d7de}}
"""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def gt_arm() -> arms.Arm:
    arm = arms.load(GT_ARM)
    return dataclasses.replace(arm, system_prompt=arm.system_prompt + GT_VENUE)


def venue_item(item: preference.Item) -> corpus.Item:
    """The request as a chat-with-images venue item: the message is the prompt, with no data
    files, so the trial's prompt_sha256 is the item's hash in hashes.json."""
    return corpus.Item(
        id=item.id,
        split="preference",
        venue="chat_image",
        prompt=item.message(),
        data=[],
        dir=item.dir,
    )


async def markdown_trial(
    trial_dir: Path, item: preference.Item, settings: Settings, prov: dict
) -> dict:
    chat = ChatAnthropic(
        model=settings.model, system_prompt=MARKDOWN, max_tokens=settings.max_tokens
    )
    started = datetime.now(UTC)
    t0 = time.perf_counter()
    error = None
    try:
        await asyncio.wait_for(
            chat.chat_async(item.message(), echo="none"), timeout=settings.timeout_s
        )
    except Exception as e:  # noqa: BLE001 - recorded, and the item is run again
        error = f"{type(e).__name__}: {e}"
    wall_s = time.perf_counter() - t0
    chat.export(trial_dir / "chat.md", overwrite=True, content="all")
    turns = [t.model_dump(mode="json") for t in chat.get_turns()]
    (trial_dir / "turns.json").write_text(json.dumps(turns, indent=1))
    last = chat.get_last_turn()
    record = {
        "study": "preference",
        "condition": "markdown",
        "prompt_id": item.id,
        "prompt_sha256": item.hash,
        "system_prompt_sha256": _sha256(MARKDOWN),
        "settings": settings.__dict__,
        "started_at": started.isoformat(),
        "wall_s": round(wall_s, 1),
        "error": error,
        "cost_usd": chat.get_cost(),
        "tokens": chat.get_tokens(),
        "final_text": last.text if last and last.role == "assistant" else None,
        "provenance": prov,
    }
    (trial_dir / "trial.json").write_text(json.dumps(record, indent=2, default=str))
    return record


def attempts(item_dir: Path) -> list[Path]:
    """An item's finished attempts, in order."""
    found = [
        p.parent for p in item_dir.glob("a*/trial.json") if re.fullmatch(r"a\d+", p.parent.name)
    ]
    return sorted(found, key=lambda p: int(p.name[1:]))


def stimulus(item_dir: Path) -> Path | None:
    """The first attempt that completed, if any."""
    for a in attempts(item_dir):
        if not json.loads((a / "trial.json").read_text())["error"]:
            return a
    return None


def generate(run_dir: Path, items, which, settings: Settings, max_attempts: int) -> None:
    gt = gt_arm()
    standard = conditions.CONDITIONS["standard"]
    prov = provenance.collect(standard.env)
    out = run_dir / "preference"
    out.mkdir(parents=True, exist_ok=True)
    (out / "harness.json").write_text(
        json.dumps(
            {
                "gt_arm": GT_ARM,
                "gt_arm_sha256": gt.hash,
                "gt_venue_sha256": _sha256(GT_VENUE),
                "markdown_sha256": _sha256(MARKDOWN),
                "provenance": prov,
            },
            indent=2,
        )
    )
    for item in items:
        for cond in which:
            item_dir = out / cond / item.id
            label = f"{cond}/{item.id}"
            if stimulus(item_dir):
                print(f"{label}: done already, skipping")
                continue
            for n in range(len(attempts(item_dir)) + 1, max_attempts + 1):
                trial_dir = item_dir / f"a{n}"
                # An attempt dir without trial.json is one that was interrupted
                shutil.rmtree(trial_dir, ignore_errors=True)
                trial_dir.mkdir(parents=True)
                if cond == "gt":
                    rec = asyncio.run(
                        trial.run(trial_dir, gt, venue_item(item), standard, n, settings, prov)
                    )
                    outcome = f"{len(rec['images_sent'])} images sent"
                else:
                    rec = asyncio.run(markdown_trial(trial_dir, item, settings, prov))
                    outcome = "replied"
                print(
                    f"{label}/a{n}: {rec['error'] or outcome} "
                    f"({rec['wall_s']}s, ${rec['cost_usd']:.3f})"
                )
                if not rec["error"]:
                    break
            else:
                print(f"{label}: no attempt completed in {max_attempts}")


def reply(attempt: Path) -> tuple[str, list[Path]]:
    """What the person gets: the final reply's text, and the images sent (GT only)."""
    rec = json.loads((attempt / "trial.json").read_text())
    outbox = attempt / "workspace/outbox"
    return rec["final_text"] or "", [outbox / name for name in rec.get("images_sent", [])]


def page(text: str, images: list[Path]) -> str:

    parts = []
    for path in images:
        kind = "jpeg" if path.suffix == ".jpg" else "png"
        data = base64.b64encode(path.read_bytes()).decode()
        parts.append(f"<img src='data:image/{kind};base64,{data}' alt=''>")
    parts.append(multimark.markdown_to_html(text, extensions=EXTENSIONS))
    return (
        f"<!doctype html><meta charset='utf-8'><style>{STYLE}</style>"
        f"<body><div class='reply'>{''.join(parts)}</div></body>"
    )


def render(run_dir: Path) -> None:

    for cond in CONDITIONS:
        for item_dir in sorted((run_dir / "preference" / cond).glob("*/")):
            attempt = stimulus(item_dir)
            if not attempt:
                print(f"{cond}/{item_dir.name}: no stimulus")
                continue
            text, images = reply(attempt)
            doc = page(text, images)
            (item_dir / "stimulus.html").write_text(doc)
            nokap.from_html(
                doc,
                item_dir / "stimulus.png",
                selector="body",
                base_url=None,
                block_network=True,
                zoom=ZOOM,
                vwidth=COLUMN_PX + 2 * PADDING_PX,
                vheight=200,
            )
            (item_dir / "stimulus.json").write_text(
                json.dumps(
                    {
                        "attempt": attempt.name,
                        "images": [p.name for p in images],
                        "html_sha256": _sha256(doc),
                    },
                    indent=2,
                )
            )
            note = f"{len(images)} images" if cond == "gt" else "text"
            print(f"{cond}/{item_dir.name}: {attempt.name}, {note}")


def _request_html(item: preference.Item) -> str:
    return (
        f"<pre>{html.escape(item.prompt)}</pre><details><summary>Data</summary>"
        f"<pre>{html.escape(item.csv.rstrip())}</pre></details>"
    )


def sample(run_dir: Path, name: str, seed: int) -> Path:
    out = CALIBRATION / name
    if out.exists():
        raise SystemExit(f"{out.relative_to(REPO)} exists already")
    items = preference.load_all()
    if found := preference.problems(items):
        raise SystemExit("the items don't pass their checks:\n" + "\n".join(found))
    base = run_dir / "preference"
    missing = [
        f"{c}/{i.id}"
        for i in items
        for c in CONDITIONS
        if not (base / c / i.id / "stimulus.png").is_file()
    ]
    if missing:
        raise SystemExit(f"not rendered (run render first): {', '.join(missing)}")
    rng = random.Random(seed)
    order = list(items)
    rng.shuffle(order)

    (out / "tables").mkdir(parents=True)
    key, sections, rows = {}, [], []
    fields = [f"{side}_{d}" for side in "AB" for d in DIMENSIONS]
    for i, item in enumerate(order, start=1):
        bid = f"{i:02d}"
        sides = list(CONDITIONS)
        rng.shuffle(sides)
        imgs = ""
        for label, cond in zip("AB", sides):
            shutil.copy(base / cond / item.id / "stimulus.png", out / f"tables/{bid}{label}.png")
            imgs += f"<h3>Reply {label}</h3><img src='tables/{bid}{label}.png'>"
        key[bid] = {
            "item": item.id,
            "A": (base / sides[0] / item.id).relative_to(REPO).as_posix(),
            "B": (base / sides[1] / item.id).relative_to(REPO).as_posix(),
            "gt_side": "A" if sides[0] == "gt" else "B",
        }
        rows.append({"id": bid, "verdict": "", **dict.fromkeys(fields, ""), "notes": ""})
        sections.append(f"<section><h2>{bid}</h2>{_request_html(item)}{imgs}</section>")

    title = f"Preference: {name} ({len(order)} pairs)"
    style = (
        "body{font-family:system-ui,sans-serif;max-width:1100px;margin:2em auto;padding:0 1em}"
        "pre{white-space:pre-wrap;background:#f6f6f6;padding:.8em}"
        "img{max-width:100%;border:1px solid #ddd}section{margin:3em 0}"
    )
    (out / "rate.html").write_text(
        f"<!doctype html><meta charset='utf-8'><title>{title}</title><style>{style}</style>"
        f"<h1>{title}</h1><details><summary>Rubric</summary><pre>{html.escape(RUBRIC)}</pre>"
        "</details>" + "".join(sections)
    )
    with (out / "ratings.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    meta = {
        "run": run_dir.relative_to(REPO).as_posix(),
        "kind": "preference",
        "seed": seed,
        "n": len(order),
        "sampled_at": datetime.now(UTC).isoformat(),
        "rubric_sha256": _sha256(RUBRIC),
    }
    (out / "key.json").write_text(json.dumps({"meta": meta, "ids": key}, indent=2))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d-%H%M%S"))
    g.add_argument("--condition", choices=CONDITIONS, help="one condition (default: both)")
    g.add_argument("--item", nargs="+", help="item ids (default: all 48)")
    g.add_argument("--attempts", type=int, default=3)
    g.add_argument("--model", default=Settings.model)
    g.add_argument("--max-tool-calls", type=int, default=Settings.max_tool_calls)
    r = sub.add_parser("render")
    r.add_argument("run_dir", type=Path)
    s = sub.add_parser("sample")
    s.add_argument("run_dir", type=Path)
    s.add_argument("--seed", type=int, required=True)
    s.add_argument("--name", default="preference")
    a = ap.parse_args()

    if a.command == "generate":
        load_dotenv(REPO / ".env")
        items = [preference.load(i) for i in a.item] if a.item else preference.load_all()
        if found := preference.problems(preference.load_all()):
            raise SystemExit("the items don't pass their checks:\n" + "\n".join(found))
        settings = Settings(model=a.model, max_tool_calls=a.max_tool_calls)
        which = (a.condition,) if a.condition else CONDITIONS
        generate(REPO / "runs" / a.run_id, items, which, settings, a.attempts)
    elif a.command == "render":
        render(a.run_dir.resolve())
    else:
        out = sample(a.run_dir.resolve(), a.name, a.seed)
        print(
            f"wrote {out.relative_to(REPO)}; rate it with harness/rate.py {out.relative_to(REPO)}"
        )


if __name__ == "__main__":
    main()
