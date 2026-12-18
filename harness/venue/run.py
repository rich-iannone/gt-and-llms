"""Run venue trials (VENUE_EVALS_PLAN.md §3).

    uv run harness/venue/run.py --arm baseline --prompt examples
    uv run harness/venue/run.py --arm skills_loaded --prompt dev --repeats 2
    uv run harness/venue/run.py --arm baseline --prompt test --condition no_browser

Trials go to runs/<run-id>/venue/<condition>/<arm>/<prompt>/r<repeat>/ (see
harness/venue/trial.py). Re-using a --run-id skips trials that already finished, so an
interrupted run can be resumed. Score them with harness/venue/score.py.
"""

import argparse
import asyncio
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import load_dotenv

from harness import REPO, provenance
from harness.trial import Settings
from harness.venue import arms, conditions, corpus, trial

SPLITS = ("dev", "test", "examples")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--prompt", nargs="+", required=True, help="item ids, or dev / test / examples")
    ap.add_argument("--condition", default="standard", choices=sorted(conditions.CONDITIONS))
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--run-id", default=datetime.now().strftime("%Y%m%d-%H%M%S"))
    ap.add_argument("--model", default=Settings.model)
    ap.add_argument("--max-tool-calls", type=int, default=Settings.max_tool_calls)
    a = ap.parse_args()

    load_dotenv(REPO / ".env")
    arm = arms.load(a.arm)
    condition = conditions.CONDITIONS[a.condition]
    prompt_ids = [pid for p in a.prompt for pid in (corpus.ids(p) if p in SPLITS else [p])]
    items = [corpus.load(pid) for pid in prompt_ids]
    settings = Settings(model=a.model, max_tool_calls=a.max_tool_calls)
    prov = provenance.collect(condition.env)
    run_dir = REPO / "runs" / a.run_id

    for item in items:
        for repeat in range(1, a.repeats + 1):
            trial_dir = run_dir / "venue" / condition.name / arm.name / item.id / f"r{repeat}"
            label = f"{condition.name}/{arm.name}/{item.id}/r{repeat}"
            if (trial_dir / "trial.json").exists():
                print(f"{label}: done already, skipping")
                continue
            # A trial dir without trial.json is a trial that was interrupted
            shutil.rmtree(trial_dir, ignore_errors=True)
            trial_dir.mkdir(parents=True)
            rec = asyncio.run(trial.run(trial_dir, arm, item, condition, repeat, settings, prov))
            delivered = (
                f"{len(rec['images_sent'])} images sent"
                if item.venue == "chat_image"
                else (item.deliver if rec["delivered_exists"] else f"no {item.deliver}")
                if item.deliver
                else "replied"
            )
            print(
                f"{label}: {rec['error'] or delivered} ({rec['tool_calls']} tool calls, "
                f"{len(rec['replies'])} turns, {rec['wall_s']}s, ${rec['cost_usd']:.3f})"
            )
            print(f"  {trial_dir.relative_to(REPO)}")
    (run_dir / "venue" / f"provenance-{condition.name}.json").write_text(json.dumps(prov, indent=2))


if __name__ == "__main__":
    main()
