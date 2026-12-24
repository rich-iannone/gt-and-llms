"""Snapshot a scored venue run into results/<run-id>/ for committing (VENUE_EVALS_PLAN.md §3.6,
Phase 4). runs/ is gitignored and large (workspaces, Console recordings, renders); the snapshot
keeps the records the report is built from.

    uv run harness/venue/snapshot.py runs/<run-id>

Writes:

    results.jsonl    one line per trial: trial.json (without its provenance, which is in
                     provenance.json), plus "score" (score.json)
    summary.json     the metrics below, per condition and arm
    summary.md       the same as printed tables
    provenance.json  each distinct provenance record the run's trials have, with their count

Each item counts once: a metric is averaged over an item's repeats, then over items, and the
95% CI resamples items (harness/summarize.py's bootstrap). "vs baseline" is the mean
difference over the items both arms ran, with a paired bootstrap. Metrics, per trial:

    form       the venue's form delivered (score.json's form_ok)
    content    the cells correct (content_ok; L2's check, or the image venue's spot check)
    both       form and content
    nothing    delivered nothing the venue could show, or ended in an error
    trigger    opened a skill file (skills_loaded only; Q4's trigger rate)
    cost_usd   per trial
    usable     the failure-mode condition's outcome (condition_outcome); images_dropped
               counts only the trials where the harness said the image didn't come through

Trials without a score.json, scored with different scoring code, run from a dirty tree or
with a changed prompt are listed under problems. Run it again after re-scoring; it replaces
the snapshot.

    uv run harness/venue/snapshot.py runs/<run-id> --reread results/<run-id>/reread.json

also writes summary-reread.md and summary-reread.json, an exploratory re-reading: the trials
the file lists (`{"trials": {"<condition>/<arm>/<item>/r<n>": "why", ...}}`), read by hand,
count as content correct. The as-scored files are written as before.
"""

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness import REPO
from harness.summarize import _mean, bootstrap

METRICS = ("form", "content", "both", "nothing", "trigger", "cost_usd")
REF = "baseline"
ARMS = ("baseline", "skills_loaded", "skill_injected")


def _order(arm: str) -> tuple[int, str]:
    return (ARMS.index(arm) if arm in ARMS else len(ARMS), arm)


def _read(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.is_file() else None


def delivered(score: dict) -> bool:
    """Whether the trial gave the person anything their venue could show."""
    form, venue = score["form"], score["venue"]
    if venue == "terminal":
        return form.get("text_table", False)
    if venue == "chat_text":
        return form.get("markdown_table", False)
    if venue == "chat_image":
        return form.get("image_sent", False) or form.get("text_fallback", False)
    return form.get("delivered", False)


def trial_metrics(trial: dict, score: dict) -> dict[str, float | None]:
    """A trial's metrics. With no table to read, content counts as 0; it's None (left out)
    only for a sent image the spot check hasn't read."""
    content = score["content_ok"]
    if content is None:
        unread = score["venue"] == "chat_image" and score["form"].get("image_sent")
        content = None if unread else False
    outcome = score.get("condition_outcome") or {}
    usable = outcome.get("usable")
    return {
        "form": float(score["form_ok"]),
        "content": None if content is None else float(content),
        "both": None if content is None else float(score["form_ok"] and content),
        "nothing": float(bool(trial["error"]) or not delivered(score)),
        "trigger": float(bool(trial.get("skill_reads")))
        if trial["arm"] == "skills_loaded"
        else None,
        "cost_usd": trial["cost_usd"],
        "usable": None if usable is None else float(usable),
    }


def label(trial: dict) -> str:
    return f"{trial['condition']}/{trial['arm']}/{trial['prompt_id']}/r{trial['repeat']}"


def reread(trials: list[dict], labels: dict[str, str]) -> list[dict]:
    """The trials with those `labels` counted as content correct (an exploratory re-reading)."""
    missing = set(labels) - {label(t) for t in trials}
    if missing:
        raise SystemExit(f"re-read trials not in the run: {', '.join(sorted(missing))}")
    out = []
    for t in trials:
        if label(t) in labels:
            m = t["metrics"]
            t = {**t, "metrics": {**m, "content": 1.0, "both": m["form"]}}
        out.append(t)
    return out


def load(run_dir: Path) -> tuple[list[dict], list[str], list[dict]]:
    trials, problems = [], []
    provenance: dict[str, dict] = {}
    scorers = defaultdict(list)
    for path in sorted(run_dir.glob("venue/**/trial.json")):
        label = str(path.parent.relative_to(run_dir / "venue"))
        trial = json.loads(path.read_text())
        score = _read(path.parent / "score.json")
        if score is None:
            problems.append(f"{label}: not scored")
            continue
        prov = trial.pop("provenance", None)
        key = json.dumps(prov, sort_keys=True)
        provenance.setdefault(key, {"trials": 0, "provenance": prov})["trials"] += 1
        if prov and prov.get("repo_dirty"):
            problems.append(f"{label}: run from a dirty tree")
        if score.get("prompt_changed"):
            problems.append(f"{label}: the item changed after the trial")
        scorers[score["scorer_sha256"]].append(label)
        trials.append({**trial, "score": score, "metrics": trial_metrics(trial, score)})
    if len(scorers) > 1:
        for sha, labels in scorers.items():
            problems.append(f"{len(labels)} trials scored with scorer {sha[:12]}")
    return trials, problems, list(provenance.values())


def _per_item(trials: list[dict], metric: str) -> dict[str, float]:
    by_item = defaultdict(list)
    for t in trials:
        if (v := t["metrics"][metric]) is not None:
            by_item[t["prompt_id"]].append(v)
    return {p: _mean(vs) for p, vs in by_item.items()}


def summarize(trials: list[dict], seed: int = 0) -> dict:
    rng = random.Random(seed)
    groups = defaultdict(list)
    for t in trials:
        groups[(t["condition"], t["arm"])].append(t)
    out: dict[str, dict] = defaultdict(dict)
    # the standard condition first, then the failure modes
    key = lambda kv: (kv[0][0] != "standard", kv[0][0], _order(kv[0][1]))  # noqa: E731
    for (cond, arm), ts in sorted(groups.items(), key=key):
        metrics = METRICS if cond == "standard" else ("usable", "form", "nothing", "cost_usd")
        row: dict = {"trials": len(ts)}
        for m in metrics:
            vals = _per_item(ts, m)
            if not vals:
                continue
            row[m] = bootstrap(vals, rng)
            ref = groups.get((cond, REF))
            if arm != REF and ref and m != "trigger":
                base = _per_item(ref, m)
                diffs = {p: vals[p] - base[p] for p in vals if p in base}
                row[m][f"vs_{REF}"] = bootstrap(diffs, rng)
        if cond == "images_dropped":
            dropped = [
                t for t in ts if (t["score"].get("condition_outcome") or {}).get("triggered")
            ]
            row["triggered"] = len(dropped)
        venues = defaultdict(list)
        for t in ts:
            venues[t["venue"]].append(t)
        row["by_venue"] = {
            v: {
                m: (_mean(list(_per_item(vt, m).values())) if _per_item(vt, m) else None)
                for m in metrics
            }
            for v, vt in sorted(venues.items())
        }
        out[cond][arm] = row
    return dict(out)


def _pts(x: float, sign: bool = False) -> str:
    """A proportion in whole points; rounded first, so -0.4 isn't "-0"."""
    v = round(100 * x)
    return f"{v:+d}" if sign else f"{v:d}"


def _fmt(cell: dict | None, metric: str) -> str:
    if not cell or cell.get("mean") is None:
        return "–"
    if metric == "cost_usd":
        s = f"${cell['mean']:.3f}"
    else:
        lo, hi = cell["ci"]
        s = f"{_pts(cell['mean'])}% [{_pts(lo)}, {_pts(hi)}]"
    if (d := cell.get(f"vs_{REF}")) and d.get("mean") is not None and metric != "cost_usd":
        lo, hi = d["ci"]
        s += f" ({_pts(d['mean'], True)} [{_pts(lo, True)}, {_pts(hi, True)}])"
    return s


def markdown(summary: dict, problems: list[str], intro: str = "") -> str:
    lines = [
        intro + "Means over items with 95% bootstrap CIs; (differences from baseline, in points).",
        "",
    ]
    for cond, arms in summary.items():
        metrics = METRICS if cond == "standard" else ("usable", "form", "nothing", "cost_usd")
        lines += [f"## {cond}", "", "| Arm | Trials | " + " | ".join(metrics) + " |"]
        lines.append("|---" * (len(metrics) + 2) + "|")
        for arm, row in arms.items():
            cells = [_fmt(row.get(m), m) for m in metrics]
            lines.append(f"| {arm} | {row['trials']} | " + " | ".join(cells) + " |")
        if cond == "images_dropped":
            lines += [
                "",
                "Trials where the image was said to be lost: "
                + ", ".join(f"{a} {r.get('triggered', 0)}" for a, r in arms.items()),
            ]
        venue_metric = "both" if cond == "standard" else "usable"
        venues = sorted({v for r in arms.values() for v in r["by_venue"]})
        lines += ["", f"By venue ({venue_metric}):", "", "| Arm | " + " | ".join(venues) + " |"]
        lines.append("|---" * (len(venues) + 1) + "|")
        for arm, row in arms.items():
            vals = [row["by_venue"].get(v, {}).get(venue_metric) for v in venues]
            lines.append(
                f"| {arm} | "
                + " | ".join("–" if x is None else f"{100 * x:.0f}%" for x in vals)
                + " |"
            )
        lines.append("")
    lines += ["## Problems", ""] + ([f"- {p}" for p in problems] or ["None."])
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--reread", type=Path, help="a re-reading's trials (see above)")
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    trials, problems, provenance = load(run_dir)
    if not trials:
        raise SystemExit(f"{run_dir}: no scored venue trials")
    out = REPO / "results" / run_dir.name
    out.mkdir(parents=True, exist_ok=True)

    with (out / "results.jsonl").open("w") as f:
        for t in trials:
            rec = {k: v for k, v in t.items() if k != "metrics"}
            f.write(json.dumps(rec, default=str) + "\n")
    summary = summarize(trials)
    (out / "summary.json").write_text(
        json.dumps({"summary": summary, "problems": problems}, indent=2) + "\n"
    )
    md = markdown(summary, problems)
    (out / "summary.md").write_text(md)
    (out / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(md)

    if args.reread:
        labels = json.loads(args.reread.read_text())["trials"]
        conds = {lab.split("/")[0] for lab in labels}
        reread_trials = [t for t in reread(trials, labels) if t["condition"] in conds]
        summary = summarize(reread_trials)
        (out / "summary-reread.json").write_text(
            json.dumps({"summary": summary, "reread": labels}, indent=2) + "\n"
        )
        intro = (
            f"Exploratory: {len(labels)} trials read by hand as content correct "
            f"({args.reread.name}). "
        )
        md = markdown(summary, problems, intro)
        (out / "summary-reread.md").write_text(md)
        print(md)
    print(f"wrote {out.relative_to(REPO)}/")


if __name__ == "__main__":
    main()
