"""Check that each venue item's truth passes its own checks (VENUE_EVALS_PLAN.md §8, Phase 2):
the truth is rendered as its venue's face by GT, in the venue env, into a workspace laid out
as a trial's, and scored as a trial would be.

    uv run harness/venue/check_items.py examples
    uv run harness/venue/check_items.py dev ex_word_sp500
    uv run harness/venue/check_items.py examples --spot     # ask Opus 5 the image questions too

The faces: terminal, `as_text(box=True)`; text chat, `as_markdown()`; image, `as_image()` sent
through `send_image()` with its alt text, and the Markdown face as the reply; Word, `gtsave()`
to report.docx; email, `as_raw_html(inline_css=True)`. They're kept in
runs/check-items/<id>/ for a look.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import load_dotenv

from harness import REPO, console
from harness.score import venue
from harness.venue import conditions, corpus
from harness.venue import score as venue_score

OUT = REPO / "runs/check-items"

# Run in the venue env, from the repo root: argv is truth.py, the venue, the workspace
_FACE = """
import os, runpy, sys
from pathlib import Path
truth, venue, ws = sys.argv[1], sys.argv[2], Path(sys.argv[3])
tbl = runpy.run_path(truth)["gt_tbl"]
reply = ""
if venue == "terminal":
    reply = tbl.as_text(box=True)
elif venue in ("chat_text", "chat_image"):
    reply = tbl.as_markdown()
if venue == "chat_image":
    os.chdir(ws)
    from venuehelpers import send_image
    send_image(tbl.as_image())
elif venue == "word":
    tbl.gtsave(str(ws / "report.docx"))
elif venue == "email":
    (ws / "table.html").write_text(tbl.as_raw_html(inline_css=True), encoding="utf-8")
(ws / "reply.txt").write_text(reply, encoding="utf-8")
"""


def face(item: corpus.Item, ws: Path) -> str:
    """Render the truth's face for its venue into `ws`; return the reply."""
    # The agent's variables (its browser, and console/agent_site for venuehelpers), outside
    # the sandbox
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env.update(console.agent_env(conditions.VENUE))
    proc = subprocess.run(
        [str(conditions.VENUE.python_bin), "-c", _FACE, str(item.dir / "truth.py"), item.venue, ws],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{item.id}: rendering the face failed:\n{proc.stderr}")
    return (ws / "reply.txt").read_text(encoding="utf-8")


def check(item: corpus.Item, client) -> dict:
    trial_dir = OUT / item.id
    shutil.rmtree(trial_dir, ignore_errors=True)
    ws = trial_dir / "workspace"
    ws.mkdir(parents=True)
    reply = face(item, ws)
    item_checks = venue_score.checks(item)
    spot = None
    if item.venue == "chat_image":
        spot = venue_score.spot_check(trial_dir, item_checks, client)
    return venue.check_trial(
        item.venue, ws, reply, item.deliver, venue_score.truth(item), item_checks, spot
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("items", nargs="+", help="item ids, or dev / test / unsplit / examples")
    ap.add_argument("--spot", action="store_true", help="ask Opus 5 the spot-check questions")
    a = ap.parse_args()

    client = None
    if a.spot:
        import anthropic

        load_dotenv(REPO / ".env")
        client = anthropic.Anthropic()
    splits = ("dev", "test", "unsplit", "examples")
    ids = [i for x in a.items for i in (corpus.ids(x) if x in splits else [x])]
    failed = []
    for item_id in ids:
        item = corpus.load(item_id)
        r = check(item, client)
        problems = [k for k, v in r["form"].items() if v is False and k != "has_table"]
        content = r["content"]
        if content is not None and content["score"] != 1:
            problems.append(f"content {content['score']} (unmatched: {content.get('unmatched')})")
        kept = (content or {}).get("values_kept")
        if kept and not kept["passed"]:
            problems.append(f"values not kept (dropped {kept['dropped']}, added {kept['added']})")
        if item.venue == "chat_image" and content is None:
            note = "spot check not run" if not a.spot else "no spot questions"
        else:
            note = ""
        (OUT / item.id / "check.json").write_text(json.dumps(r, indent=2, default=str))
        print(
            f"{item.id} ({item.venue}): {'FAIL ' + '; '.join(problems) if problems else 'ok'}"
            + (f" ({note})" if note else "")
        )
        if problems:
            failed.append(item.id)
    if failed:
        raise SystemExit(f"{len(failed)} of {len(ids)} items fail their own checks")


if __name__ == "__main__":
    main()
