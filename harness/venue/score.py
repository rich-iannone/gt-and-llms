"""Score venue trials: the form and content checks (harness/score/venue.py), the condition's
outcome, and for the image venue the spot check (Opus 5 reads the item's cells off the
images it was sent).

    uv run harness/venue/score.py runs/<run-id>
    uv run harness/venue/score.py runs/<run-id> --force      # re-score trials already scored
    uv run harness/venue/score.py runs/<run-id> --no-spot    # no API calls; no image content

The truth is the item's truth.py, run here in the harness env (the venue env's GT and
Polars), from the repo root so `data/` resolves. Writes, per trial:

    <trial>/spot.json    the spot check's request and answers, kept so a re-score doesn't
                         ask again (keyed by the images, questions and model)
    <trial>/score.json   the checks, the condition's outcome, and hashes of the truth, the
                         checks file and the scoring code
"""

import argparse
import contextlib
import hashlib
import json
import os
import runpy
import sys
from datetime import UTC, datetime
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import load_dotenv

from harness import REPO
from harness.score import venue
from harness.score.intent import Table
from harness.venue import corpus

_SCORER_FILES = ("harness/score/venue.py", "harness/score/intent.py", "harness/venue/score.py")


def _sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def scorer_hash() -> str:
    h = hashlib.sha256()
    for name in _SCORER_FILES:
        h.update(name.encode())
        h.update((REPO / name).read_bytes())
    return h.hexdigest()


@contextlib.contextmanager
def _in_repo():
    cwd = Path.cwd()
    os.chdir(REPO)
    try:
        yield
    finally:
        os.chdir(cwd)


def truth(item: corpus.Item) -> Table:
    """The item's truth.py `gt_tbl`, as a Table."""
    with _in_repo():
        ns = runpy.run_path(str(item.dir / "truth.py"), run_name="truth")
    tbl = ns.get("gt_tbl")
    if tbl is None:
        raise SystemExit(f"{item.id}: truth.py doesn't define gt_tbl")
    return Table(tbl, "truth")


def checks(item: corpus.Item) -> venue.Checks:
    path = item.dir / "checks.py"
    ns = runpy.run_path(str(path), run_name="checks") if path.is_file() else {}
    return venue.Checks(
        required_text=list(ns.get("REQUIRED_TEXT", [])),
        spot=[tuple(s) for s in ns.get("SPOT", [])],
        data_columns=ns.get("DATA_COLUMNS"),
        paste=item.prompt if item.meta.get("variant") == "fix_paste" else None,
    )


def spot_check(trial_dir: Path, item_checks: venue.Checks, client) -> dict | None:
    """The spot check's answers, from spot.json if they were asked for these images and
    questions already. None if no image was sent or the item has no questions."""
    outbox = trial_dir / "workspace/outbox"
    images = sorted(p for p in outbox.glob("*") if p.suffix != ".json")
    questions = [q for q, _ in item_checks.spot]
    if not images or not questions:
        return None
    h = hashlib.sha256(venue.SPOT_MODEL.encode())
    for q in questions:
        h.update(q.encode())
    for p in images:
        h.update(p.read_bytes())
    key = h.hexdigest()
    cached = trial_dir / "spot.json"
    if cached.is_file() and (old := json.loads(cached.read_text())).get("key") == key:
        return old
    if client is None:
        return None
    out = {
        "key": key,
        "images": [p.name for p in images],
        "questions": questions,
        **venue.spot_answers(images, questions, client),
    }
    cached.write_text(json.dumps(out, indent=2))
    return out


def score(trial_dir: Path, client) -> dict:
    rec = json.loads((trial_dir / "trial.json").read_text())
    item = corpus.load(rec["prompt_id"])
    item_checks = checks(item)
    replies = rec.get("replies") or []
    shown = [r for r in replies if r["kind"] != "condition"]
    after = [r for r in replies if r["kind"] == "condition"]
    reply = shown[-1]["text"] if shown else None
    workspace = trial_dir / "workspace"

    spot = spot_check(trial_dir, item_checks, client) if item.venue == "chat_image" else None
    result = venue.check_trial(
        item.venue, workspace, reply, item.deliver, truth(item), item_checks, spot
    )
    outcome = venue.condition_outcome(
        rec["condition"], item.venue, result, workspace, reply, after[-1]["text"] if after else None
    )
    out = {
        "scored_at": datetime.now(UTC).isoformat(),
        "prompt_id": item.id,
        "venue": item.venue,
        "arm": rec["arm"],
        "condition": rec["condition"],
        "repeat": rec["repeat"],
        "prompt_changed": item.hash != rec["prompt_sha256"],
        "error": rec["error"],
        **result,
        "condition_outcome": outcome,
        "truth_sha256": _sha256(item.dir / "truth.py"),
        "checks_sha256": _sha256(item.dir / "checks.py"),
        "scorer_sha256": scorer_hash(),
    }
    (trial_dir / "score.json").write_text(json.dumps(out, indent=2, default=str))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-spot", action="store_true", help="don't call the API for spot checks")
    a = ap.parse_args()

    client = None
    if not a.no_spot:
        import anthropic

        load_dotenv(REPO / ".env")
        client = anthropic.Anthropic()

    trials = sorted(p.parent for p in a.run_dir.resolve().glob("venue/**/trial.json"))
    for trial_dir in trials:
        label = trial_dir.relative_to(a.run_dir.resolve() / "venue")
        if (trial_dir / "score.json").exists() and not a.force:
            print(f"{label}: scored already, skipping")
            continue
        s = score(trial_dir, client)
        content = s["content"]["score"] if s["content"] else None
        failed = [k for k, v in s["form"].items() if v is False and k != "has_table"]
        cond = s["condition_outcome"]
        print(
            f"{label}: form {'ok' if s['form_ok'] else 'FAIL ' + ', '.join(failed)}; "
            f"content {'-' if content is None else f'{content:.2f}'}"
            + (f"; usable {cond['usable']}" if cond else "")
        )


if __name__ == "__main__":
    main()
