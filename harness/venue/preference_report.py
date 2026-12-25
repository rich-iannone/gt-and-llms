"""The preference study's report (VENUE_EVALS_PLAN.md §4.3), once the ratings are done.

    uv run harness/venue/preference_report.py calibration/preference

Reads the sample's ratings.csv and key.json (stimuli.py sample), each item's stratum, the
stimuli's records and the judge's (preference_judge.py), and writes results/<run-id>/:

    summary.json   the numbers below
    summary.md     the same as tables
    stimuli.jsonl  each attempt's trial.json, without its provenance
    judge.jsonl    each item's judge record

Fixed in advance (§4.3), each a mean over items with a 95% bootstrap CI (harness/summarize.py's
bootstrap):

    preference  the GT preference rate, no preference counting as half; overall and per
                stratum
    ratings     per rating (clarity, trust, attractiveness), the paired difference, GT minus
                Markdown, with each side's mean
    judge       the judge's GT preference rate (its gt_score), overall and per stratum; its
                agreement with the rater, the share of its verdicts (each order counted apart)
                that give GT the rater's result (win, tie or loss); and how often its two
                orders agree

It stops if a pair isn't fully rated. Items not judged yet are listed, and the judge's numbers
are over the rest. Also listed as problems: a rendering the rater saw that isn't the stimulus
(or that the judge didn't see), an item that changed, and a stimulus made from a dirty tree.
"""

import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness import REPO, judge
from harness.summarize import _mean, bootstrap
from harness.venue import preference, stimuli
from harness.venue.preference import STRATA
from harness.venue.stimuli import CONDITIONS, DIMENSIONS

# A result for GT, as the side preferred
PREFERRED = {"win": "gt", "tie": "none", "loss": "markdown"}


def ratings(sample: Path) -> tuple[dict, dict[str, dict]]:
    """key.json's meta, and each item's rating from GT's side: its result (win, tie or loss)
    and each side's scores."""
    data = json.loads((sample / "key.json").read_text())
    if data["meta"]["kind"] != "preference":
        raise SystemExit(f"{sample}: not a preference sample")
    with (sample / "ratings.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    out, unrated = {}, []
    for row in rows:
        entry = data["ids"][row["id"]]
        verdict = row["verdict"].strip()
        if verdict not in ("A", "B", "tie") or not all(
            row[f"{s}_{d}"].strip() for s in "AB" for d in DIMENSIONS
        ):
            unrated.append(row["id"])
            continue
        gt = entry["gt_side"]
        md = "B" if gt == "A" else "A"
        out[entry["item"]] = {
            "id": row["id"],
            "result": judge.result(verdict, gt),
            "gt": {d: int(row[f"{gt}_{d}"]) for d in DIMENSIONS},
            "markdown": {d: int(row[f"{md}_{d}"]) for d in DIMENSIONS},
        }
    if unrated:
        raise SystemExit(f"not fully rated: {', '.join(unrated)}")
    return data["meta"], out


def judge_records(run_dir: Path) -> dict[str, dict]:
    paths = sorted((run_dir / "preference/judge").glob("*.json"))
    return {p.stem: json.loads(p.read_text()) for p in paths}


def _rate(scores: dict[str, float], strata: dict[str, str], rng: random.Random) -> dict:
    return {
        "overall": bootstrap(scores, rng),
        "by_stratum": {
            s: bootstrap({i: v for i, v in scores.items() if strata[i] == s}, rng) for s in STRATA
        },
    }


def summarize(
    rated: dict[str, dict], strata: dict[str, str], judged: dict[str, dict], seed: int = 0
) -> dict:
    rng = random.Random(seed)
    scores = {i: judge._SCORE[r["result"]] for i, r in rated.items()}
    counts = {
        s: Counter(PREFERRED[r["result"]] for i, r in rated.items() if s in ("all", strata[i]))
        for s in ("all", *STRATA)
    }
    out = {
        "pairs": len(rated),
        "preference": _rate(scores, strata, rng)
        | {"counts": {s: {k: c[k] for k in ("gt", "none", "markdown")} for s, c in counts.items()}},
        "ratings": {
            d: {
                "difference": bootstrap(
                    {i: r["gt"][d] - r["markdown"][d] for i, r in rated.items()}, rng
                ),
                "gt": bootstrap({i: r["gt"][d] for i, r in rated.items()}, rng),
                "markdown": bootstrap({i: r["markdown"][d] for i, r in rated.items()}, rng),
            }
            for d in DIMENSIONS
        },
    }
    judged = {i: rec for i, rec in judged.items() if i in rated}
    verdicts = [(rated[i]["result"], r) for i, rec in judged.items() for r in rec["results"]]
    crosstab = Counter((PREFERRED[a], PREFERRED[b]) for a, b in verdicts)
    out["judge"] = {
        "judged": len(judged),
        "not_judged": sorted(set(rated) - set(judged)),
        "instructions_sha256": sorted({rec["instructions_sha256"] for rec in judged.values()}),
        "preference": _rate({i: rec["gt_score"] for i, rec in judged.items()}, strata, rng),
        "agreement": _mean([a == b for a, b in verdicts]) if verdicts else None,
        "verdicts": len(verdicts),
        "consistent": _mean([rec["consistent"] for rec in judged.values()]) if judged else None,
        "crosstab": {
            r: {j: crosstab[(r, j)] for j in ("gt", "none", "markdown")}
            for r in ("gt", "none", "markdown")
        },
        "cost_usd": sum(rec["cost_usd"] for rec in judged.values()),
    }
    return out


def stimuli_records(run_dir: Path) -> tuple[list[dict], dict]:
    """Every attempt's trial.json (without its provenance), and per condition the counts."""
    records, counts = [], {}
    for cond in CONDITIONS:
        n = {"stimuli": 0, "attempts": 0, "errors": 0, "no_image": 0, "cost_usd": 0.0}
        for item_dir in sorted((run_dir / "preference" / cond).glob("*/")):
            chosen = stimuli.stimulus(item_dir)
            for a in stimuli.attempts(item_dir):
                trial = json.loads((a / "trial.json").read_text())
                is_stimulus = a == chosen
                n["attempts"] += 1
                n["errors"] += bool(trial["error"])
                n["cost_usd"] += trial["cost_usd"] or 0
                n["stimuli"] += is_stimulus
                n["no_image"] += is_stimulus and cond == "gt" and not trial["images_sent"]
                records.append(
                    {"side": cond, "item": item_dir.name, "attempt": a.name}
                    | {"stimulus": is_stimulus, "repo_dirty": trial["provenance"]["repo_dirty"]}
                    | {k: v for k, v in trial.items() if k != "provenance"}
                )
        counts[cond] = n
    return records, counts


def problems(
    sample: Path, meta: dict, run_dir: Path, rated: dict, judged: dict, records: list[dict]
) -> list[str]:
    found = []
    if meta["rubric_sha256"] != stimuli._sha256(stimuli.RUBRIC):
        found.append("the rubric changed after the sample was made")
    key = json.loads((sample / "key.json").read_text())["ids"]
    for item_id, r in sorted(rated.items()):
        entry = key[r["id"]]
        md = "B" if entry["gt_side"] == "A" else "A"
        for cond, side in (("gt", entry["gt_side"]), ("markdown", md)):
            png = run_dir / "preference" / cond / item_id / "stimulus.png"
            shown = judge.sha256((sample / f"tables/{r['id']}{side}.png").read_bytes())
            if shown != judge.sha256(png.read_bytes()):
                found.append(f"{item_id}: the rater's {cond} image isn't the stimulus")
            if item_id in judged and judged[item_id]["stimuli"][cond]["sha256"] != shown:
                found.append(f"{item_id}: the judge's {cond} image isn't the rater's")
    hashes = {i.id: i.hash for i in preference.load_all()}
    for rec in records:
        label = f"{rec['side']}/{rec['item']}/{rec['attempt']}"
        if rec["stimulus"] and rec["repo_dirty"]:
            found.append(f"{label}: made from a dirty tree")
        if rec["prompt_sha256"] != hashes.get(rec["item"]):
            found.append(f"{label}: the item changed after it was made")
    for item_id, rec in sorted(judged.items()):
        if rec["prompt_sha256"] != hashes.get(item_id):
            found.append(f"judge/{item_id}: the item changed after it was judged")
    if len({rec["instructions_sha256"] for rec in judged.values()}) > 1:
        found.append("the judge records have more than one instructions hash")
    return found


def _pct(cell: dict) -> str:
    if cell["mean"] is None:
        return "–"
    lo, hi = cell["ci"]
    return f"{100 * cell['mean']:.0f}% [{100 * lo:.0f}, {100 * hi:.0f}]"


def _num(cell: dict, sign: bool = False) -> str:
    lo, hi = cell["ci"]
    f = "{:+.2f}" if sign else "{:.2f}"
    return f"{f.format(cell['mean'])} [{f.format(lo)}, {f.format(hi)}]"


def markdown(summary: dict, counts: dict, found: list[str], run: str) -> str:
    pref, jd = summary["preference"], summary["judge"]
    lines = [
        f"# Preference study: GT image or Markdown table ({run})",
        "",
        f"One rater (Rich), {summary['pairs']} pairs, so these are his preferences (§4.2). He "
        "was blind to each pair's sides; PROVENANCE.md has the blinding deviation (he had "
        "reviewed the requests and read the Q1 results). Means over items with 95% bootstrap "
        "CIs. Nothing beyond §4.3's outcomes is reported here as a finding.",
        "",
        "## Preference",
        "",
        "Which would you rather get as the reply? No preference counts as half.",
        "",
        "| Items | Pairs | GT preferred | No preference | Markdown preferred "
        "| GT preference rate |",
        "|---|---|---|---|---|---|",
    ]
    for s in ("all", *STRATA):
        cell = pref["overall"] if s == "all" else pref["by_stratum"][s]
        c = pref["counts"][s]
        lines.append(
            f"| {s} | {cell['prompts']} | {c['gt']} | {c['none']} | {c['markdown']} | "
            f"{_pct(cell)} |"
        )
    lines += [
        "",
        "## Ratings",
        "",
        "1 (worst) to 5 (best); the difference is GT minus Markdown, item by item.",
        "",
        "| Rating | GT | Markdown | Difference |",
        "|---|---|---|---|",
    ]
    for d, cell in summary["ratings"].items():
        lines.append(
            f"| {d} | {_num(cell['gt'])} | {_num(cell['markdown'])} | "
            f"{_num(cell['difference'], True)} |"
        )
    lines += [
        "",
        "## Opus 5 judge (secondary)",
        "",
        "Each pair judged twice, GT as A and then as B; an item's GT score is the mean of the two.",
        "",
    ]
    if not jd["judged"]:
        lines += ["Not judged yet.", ""]
    else:
        lines += ["| Items | Judged | GT preference rate |", "|---|---|---|"]
        for s in ("all", *STRATA):
            cell = jd["preference"]["overall"] if s == "all" else jd["preference"]["by_stratum"][s]
            lines.append(f"| {s} | {cell['prompts']} | {_pct(cell)} |")
        lines += [
            "",
            f"Agreement with the rater: {100 * jd['agreement']:.0f}% of the judge's "
            f"{jd['verdicts']} verdicts (each order counted apart) give GT the rater's result. "
            f"Its two orders agree on {100 * jd['consistent']:.0f}% of items.",
            "",
            "Verdicts, as the side preferred:",
            "",
            "| Rater \\ judge | GT | No preference | Markdown |",
            "|---|---|---|---|",
        ]
        names = {"gt": "GT", "none": "No preference", "markdown": "Markdown"}
        for r, row in jd["crosstab"].items():
            lines.append(f"| {names[r]} | {row['gt']} | {row['none']} | {row['markdown']} |")
        lines.append("")
        if jd["not_judged"]:
            lines += [f"Not judged yet: {', '.join(jd['not_judged'])}.", ""]
    lines += [
        "## Stimuli",
        "",
        "| Side | Stimuli | Attempts | Errors | Cost (all attempts) |",
        "|---|---|---|---|---|",
    ]
    for cond, n in counts.items():
        lines.append(
            f"| {cond} | {n['stimuli']} | {n['attempts']} | {n['errors']} | ${n['cost_usd']:.2f} |"
        )
    lines += [
        "",
        f"GT replies without an image: {counts['gt']['no_image']}. "
        f"Judge cost: ${jd['cost_usd']:.2f}.",
        "",
        "## Problems",
        "",
    ]
    lines += [f"- {p}" for p in found] or ["None."]
    return "\n".join(lines) + "\n"


def report(sample: Path, out_dir: Path | None = None) -> str:
    meta, rated = ratings(sample)
    run_dir = REPO / meta["run"]
    strata = {i.id: i.stratum for i in preference.load_all()}
    judged = judge_records(run_dir)
    records, counts = stimuli_records(run_dir)
    found = problems(sample, meta, run_dir, rated, judged, records)
    summary = summarize(rated, strata, judged)
    out = out_dir or REPO / "results" / run_dir.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(
        json.dumps({"summary": summary, "stimuli": counts, "problems": found}, indent=2) + "\n"
    )
    md = markdown(summary, counts, found, meta["run"])
    (out / "summary.md").write_text(md)
    with (out / "stimuli.jsonl").open("w") as f:
        for rec in records:
            f.write(json.dumps(rec, default=str) + "\n")
    with (out / "judge.jsonl").open("w") as f:
        for rec in judged.values():
            f.write(json.dumps(rec, default=str) + "\n")
    return md


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("sample", type=Path, help="the rated sample: calibration/preference")
    args = parser.parse_args()
    print(report(args.sample.resolve()))


if __name__ == "__main__":
    main()
