"""The preference study's secondary judge (VENUE_EVALS_PLAN.md §4.3): Opus 5 compares each
item's two stimuli, in both orders, as the rater did.

    uv run harness/venue/preference_judge.py runs/<run-id> [--item ID ...] [--force]

The judge sees the request as both conditions got it (preference.Item.message(): the question
and its data), then the two stimuli (stimulus.png, from stimuli.py render) labeled Reply A and
Reply B. Its instructions are judge/preference.md, and it answers A, B or tie (no preference)
with a rationale, as the first study's pairwise judge does (harness/judge.py). A stimulus too
big for one image is shrunk, or sent in parts, as there
(runs/<run-id>/preference/judge/parts/<condition>/<item>/).

Each item is judged twice: GT as A, then GT as B. Its record is
runs/<run-id>/preference/judge/<item>.json: both orders' rationales and verdicts, the GT
side's result in each (win, tie or loss), and `gt_score`, its mean over the two (1 for a win,
0.5 for a tie, 0 for a loss). Re-running skips the items judged with these instructions.
"""

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import load_dotenv

from harness import REPO, judge
from harness.venue import preference
from harness.venue.stimuli import CONDITIONS

INSTRUCTIONS = REPO / "judge/preference.md"


def instructions() -> str:
    return INSTRUCTIONS.read_text()


def record_path(run_dir: Path, item_id: str) -> Path:
    return run_dir / "preference/judge" / f"{item_id}.json"


def judged(run_dir: Path, item_id: str) -> bool:
    """Whether the item has a record made with the current instructions."""
    path = record_path(run_dir, item_id)
    if not path.is_file():
        return False
    return json.loads(path.read_text())["instructions_sha256"] == judge.sha256(instructions())


async def _order(item: preference.Item, parts: dict[str, list[Path]], a: str, b: str) -> dict:
    content = [f"<request>\n{item.message()}\n</request>"]
    for label, cond in (("A", a), ("B", b)):
        content += [f"Reply {label}:", *judge._render_content(parts[cond])]
    verdict, usage = await judge._ask(instructions(), content, judge.Verdict)
    return {"a": a, "b": b} | verdict | usage


async def judge_item(run_dir: Path, item: preference.Item) -> dict:
    base = run_dir / "preference"
    pngs = {c: base / c / item.id / "stimulus.png" for c in CONDITIONS}
    parts = {c: judge.split_render(pngs[c], base / "judge/parts" / c / item.id) for c in CONDITIONS}
    orders = [
        await _order(item, parts, "gt", "markdown"),
        await _order(item, parts, "markdown", "gt"),
    ]
    results = [judge.result(orders[0]["verdict"], "A"), judge.result(orders[1]["verdict"], "B")]
    record = {
        "item": item.id,
        "model": judge.MODEL,
        "instructions_sha256": judge.sha256(instructions()),
        "prompt_sha256": item.hash,
        "stimuli": {
            c: {"sha256": judge.sha256(pngs[c].read_bytes()), "parts": len(parts[c])}
            for c in CONDITIONS
        },
        "orders": orders,
        "results": results,
        "consistent": results[0] == results[1],
        "gt_score": sum(judge._SCORE[r] for r in results) / len(results),
        "cost_usd": sum(o["cost_usd"] or 0 for o in orders),
        "judged_at": datetime.now(UTC).isoformat(),
    }
    out = record_path(run_dir, item.id)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, default=str))
    return record


async def _run(run_dir: Path, items: list[preference.Item], force: bool, jobs: int) -> None:
    todo = [i for i in items if force or not judged(run_dir, i.id)]
    print(f"{len(todo)} of {len(items)} items to judge")

    async def one(item: preference.Item) -> None:
        try:
            rec = await judge_item(run_dir, item)
        except Exception as e:  # noqa: BLE001 - reported; the item is judged on the next run
            print(f"{item.id}: ERROR {type(e).__name__}: {e}")
            return
        print(f"{item.id}: GT {'/'.join(rec['results'])} (${rec['cost_usd']:.3f})")

    await judge._gather(jobs, [one(i) for i in todo])


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--item", nargs="+", help="item ids (default: all 48)")
    parser.add_argument("--force", action="store_true", help="judge again")
    parser.add_argument("--jobs", type=int, default=4, help="items judged at once")
    args = parser.parse_args()
    load_dotenv(REPO / ".env")
    items = [preference.load(i) for i in args.item] if args.item else preference.load_all()
    if found := preference.problems(preference.load_all()):
        raise SystemExit("the items don't pass their checks:\n" + "\n".join(found))
    asyncio.run(_run(args.run_dir.resolve(), items, args.force, args.jobs))


if __name__ == "__main__":
    main()
