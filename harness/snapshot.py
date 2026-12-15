"""Snapshot a scored, judged run into results/<run-id>/ for committing (plan §5.1, Phase 8).
runs/ is gitignored and large (workspaces, Console recordings, renders); the snapshot keeps the
records the report is built from.

    uv run harness/snapshot.py runs/<run-id> --split test

Writes:

    results.jsonl    one line per trial: trial.json (without its provenance, which is in
                     provenance.json), plus "score" (score.json) and "judge" (judge/absolute.json)
    pairwise.jsonl   one line per pairwise verdict, with "comparison" (<arm>-vs-<other>)
    summary.json     harness/summarize.py's output, recomputed here
    summary.md       the same as printed tables; then by difficulty and by style; then, for
                     each ablation arm (render: false), the differences from its render arm
                     (--vs); and harness/api_errors.py's report
    provenance.json  the run's provenance (runs/<run-id>/provenance.json)

Run it again after re-scoring or re-judging; it replaces the snapshot.
"""

import argparse
import contextlib
import io
import json
import shutil
import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harness import REPO, api_errors, arms, summarize


def _read(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.is_file() else None


def _printed(main, argv: list[str]) -> str:
    out = io.StringIO()
    old, sys.argv = sys.argv, argv
    try:
        with contextlib.redirect_stdout(out):
            main()
    finally:
        sys.argv = old
    return out.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--split", choices=["dev", "test", "unsplit"])
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    out = REPO / "results" / run_dir.name
    out.mkdir(parents=True, exist_ok=True)

    trials = []
    for path in sorted(run_dir.glob("*/*/r*/trial.json")):
        rec = json.loads(path.read_text())
        rec.pop("provenance", None)
        rec["score"] = _read(path.parent / "score.json")
        rec["judge"] = _read(path.parent / "judge/absolute.json")
        trials.append(rec)
    with (out / "results.jsonl").open("w") as f:
        f.writelines(json.dumps(t, default=str) + "\n" for t in trials)

    pairs = []
    for path in sorted((run_dir / "pairwise").glob("*/*/*.json")):
        pairs.append({"comparison": path.parent.parent.name} | json.loads(path.read_text()))
    with (out / "pairwise.jsonl").open("w") as f:
        f.writelines(json.dumps(p, default=str) + "\n" for p in pairs)

    split = ["--split", args.split] if args.split else []
    tables = _printed(summarize.main, ["summarize", str(run_dir), *split])
    shutil.copy(run_dir / "summary.json", out / "summary.json")
    sections = [f"# {run_dir.name}", tables]
    for field in ("difficulty", "style"):
        by = _printed(summarize.main, ["summarize", str(run_dir), *split, "--by", field])
        sections.append(f"# By {field}\n\n{by.replace('## ', '### ')}")
    # An ablation arm is <arm>_norender; it's compared with <arm>
    for name in sorted({t["arm"] for t in trials}):
        if not arms.load(name).render and (ref := name.removesuffix("_norender")) != name:
            vs = _printed(summarize.main, ["summarize", str(run_dir), *split, "--vs", ref])
            sections.append(f"# {name} vs {ref}\n\n{vs}")
    errors = _printed(api_errors.main, ["api_errors", str(run_dir), *split])
    sections.append(f"# GT API errors\n\n{errors}")
    (out / "summary.md").write_text("\n\n".join(x.strip() for x in sections) + "\n")
    shutil.copy(run_dir / "provenance.json", out / "provenance.json")
    print(f"{len(trials)} trials, {len(pairs)} pairwise verdicts -> {out.relative_to(REPO)}")


if __name__ == "__main__":
    main()
